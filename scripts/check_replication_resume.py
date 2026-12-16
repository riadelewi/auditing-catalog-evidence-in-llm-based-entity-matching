"""Crash and resume the live replication CLI against a local test server."""

from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from queue import Queue
import sqlite3
from subprocess import DEVNULL, Popen, run
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread

from scripts.prepare_followup_schedule import require
from scripts.prepare_replication_schedule import HANDOFF
from scripts.replication_runner import load_storage_plan, SCHEDULE_ID


def verify():
    manifest, requests = load_storage_plan(SCHEDULE_ID)
    model = manifest["model"]
    received = Queue()
    blocked = Event()
    received_count = 0

    class TestOllama(BaseHTTPRequestHandler):
        def reply(self, body):
            raw = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if self.path == "/api/version":
                self.reply({"version": model["ollama_version"]})
            elif self.path == "/api/tags":
                self.reply({"models": [{"name": model["tag"], "digest": model["digest"]}]})
            else:
                self.send_error(404)

        def do_POST(self):
            nonlocal received_count
            if self.path != "/api/chat":
                self.send_error(404)
                return
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            received_count += 1
            should_block = received_count in {2, 4}
            received.put(payload)
            if should_block:
                blocked.wait(timeout=20)
            self.reply({"message": {"content": '{"verdict":"Match","source_ids":["A"]}'}})

        def log_message(self, *args):
            pass

    with TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), TestOllama) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        database = Path(directory) / "resume.sqlite3"
        cli = [sys.executable, "-m", "scripts.replication_runner"]
        options = ["--database", str(database), "--port", str(server.server_port)]
        run(cli + ["init", *options], check=True)
        run(cli + ["preflight", *options], check=True)

        def interrupt_after(first, second):
            with Popen(cli + ["run", *options], stdout=DEVNULL) as process:
                try:
                    for index in (first, second):
                        actual = received.get(timeout=12)
                        expected = {**manifest["settings"], "messages": json.loads(requests[index]["question"])["messages"]}
                        require(actual == expected, f"Unexpected network payload at schedule position {index + 1}")
                finally:
                    process.kill()
                    process.wait(timeout=5)

        def snapshot():
            with closing(sqlite3.connect(database)) as db:
                attempts = db.execute("SELECT id, pass, number, status, reply FROM attempts ORDER BY id").fetchall()
                statuses = db.execute("SELECT status, count(*) FROM questions GROUP BY status").fetchall()
                resumes = db.execute("SELECT pass, retained FROM resumes").fetchall()
            return attempts, dict(statuses), resumes

        try:
            interrupt_after(0, 1)
            first, before, _ = snapshot()
            require(before == {"complete": 1, "pending": 2519} and
                    [row[1:4] for row in first] == [(1, 1, "reply"), (1, 2, "started")],
                    "First result or in-flight attempt did not survive the crash")
            interrupt_after(1, 2)
            final, after, resumes = snapshot()
            require(after == {"complete": 2, "pending": 2518}, "Resume changed unexpected rows")
            require(final[0] == first[0] and [row[1:4] for row in final] ==
                    [(1, 1, "reply"), (1, 2, "interrupted"), (1, 2, "reply"), (1, 3, "started")],
                    "Resume duplicated or lost a stored result")
            require(resumes == [(1, 1)], "Resume did not report the retained result")
            run(cli + ["check", *options], check=True)
        finally:
            blocked.set()
            server.shutdown()
            thread.join()
    return {
        "schedule_sha256": manifest["schedule_sha256"],
        "scheduled_requests": len(requests),
        "test_transport": "local HTTP server with scripted Ollama-compatible responses",
        "real_model_calls": 0,
        "forced_process_stops": 2,
        "after_first_stop": before,
        "after_resume_and_second_stop": after,
        "test_server_request_order": [1, 2, 2, 3],
        "completed_results_preserved": 1,
        "interrupted_attempts_recovered": 1,
        "pass_2_requests_sent": 0,
        "status": "passed",
    }


if __name__ == "__main__":
    report = verify()
    (HANDOFF / "resume_validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Crash and resume validation passed.")
