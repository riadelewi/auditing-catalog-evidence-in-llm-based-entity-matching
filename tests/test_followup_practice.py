"""Offline checks for the follow-up execution and recovery on practice inputs."""

from contextlib import closing, redirect_stdout
import csv
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import followup_runner, practice_pilot
from scripts.run_followup_practice import prepare


def reply(content):
    if isinstance(content, dict):
        content = json.dumps(content)
    return {"seconds": 0.01, "reply": {"message": {"content": content}}}, False


GOOD_REPLY = reply({"verdict": "Match", "source_ids": ["A"]})


class PracticeExecutionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.requests, _ = prepare()

    def open_database(self, path):
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        followup_runner.initialize_storage(db, self.manifest, self.requests)
        return db

    def metadata(self, _port, endpoint):
        model = self.manifest["model"]
        if endpoint == "version":
            return {"version": model["ollama_version"]}
        if endpoint == "tags":
            return {"models": [{"name": model["tag"], "digest": model["digest"]}]}
        self.fail(f"Unexpected endpoint: {endpoint}")

    def test_faults_and_resume_preserve_traceable_exports(self):
        retryable = {"seconds": 0.01, "error": "Temporary connection failure"}, True
        cases = [
            retryable, GOOD_REPLY,
            reply({"verdict": "Non-match", "source_ids": ["C"]}),
            reply({"verdict": "Match"}),
            reply({"verdict": "Match", "source_ids": []}),
            reply("not JSON"),
            ({"seconds": 0.01, "error": "HTTP 400"}, False),
            retryable, retryable,
            KeyboardInterrupt(),
        ]
        with TemporaryDirectory() as working:
            folder = Path(working)
            database = folder / "practice.sqlite3"
            with closing(self.open_database(database)) as db, \
                    patch.object(followup_runner, "api", side_effect=self.metadata), \
                    patch.object(practice_pilot, "call_once", side_effect=cases) as call, \
                    redirect_stdout(StringIO()):
                with self.assertRaises(KeyboardInterrupt):
                    followup_runner.execute_passes(db, 11434, self.manifest, self.requests, passes=[1])
                self.assertEqual(call.call_count, 10)
                self.assertEqual(db.execute("SELECT count(*) FROM attempts WHERE status='started'").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT count(*) FROM questions WHERE status!='pending'").fetchone()[0], 7)

            with closing(self.open_database(database)) as db, \
                    patch.object(followup_runner, "api", side_effect=self.metadata), \
                    patch.object(practice_pilot, "call_once", return_value=GOOD_REPLY) as call, \
                    redirect_stdout(StringIO()):
                followup_runner.execute_passes(db, 11434, self.manifest, self.requests)
                remaining = self.requests[7:]
                self.assertEqual(call.call_count, len(remaining))
                self.assertEqual(
                    [invocation.args[1] for invocation in call.call_args_list],
                    [followup_runner.build_request_payload(row, self.manifest["settings"]) for row in remaining],
                )
                self.assertEqual(
                    db.execute("SELECT retained FROM resumes WHERE pass=1").fetchone()[0], 7,
                )
                statuses = {
                    row["number"]: (row["status"], row["verdict"], row["citation_status"])
                    for row in db.execute("SELECT * FROM questions WHERE pass=1 ORDER BY number LIMIT 8")
                }
                self.assertEqual(statuses, {
                    1: ("complete", "Match", "valid"),
                    2: ("complete", "Non-match", "invalid"),
                    3: ("complete", "Match", "missing"),
                    4: ("complete", "Match", "valid_empty"),
                    5: ("failed", None, "unreadable"),
                    6: ("failed", None, "request_failed"),
                    7: ("failed", None, "request_failed"),
                    8: ("complete", "Match", "valid"),
                })
                followup_runner.export(db, folder / "export", self.manifest, self.requests)

            with (folder / "export/predictions.csv").open(newline="") as handle:
                predictions = list(csv.DictReader(handle))
            self.assertEqual(len(predictions), len(self.requests))
            attempts = [
                json.loads(line) for line in (folder / "export/attempts.jsonl").read_text().splitlines()
            ]
            self.assertEqual(len(attempts), 51)
            by_request = {row["request_id"]: row for row in predictions}
            for attempt in attempts:
                expected = by_request[attempt["request_id"]]
                self.assertEqual(attempt["prompt_variant"], expected["prompt_variant"])
                self.assertEqual(attempt["condition"], expected["condition"])
            interrupted = [attempt for attempt in attempts if attempt["status"] == "interrupted"]
            self.assertEqual([attempt["request_id"] for attempt in interrupted], [self.requests[7]["request_id"]])

    def test_wrong_checkpoint_stops_before_generation(self):
        def wrong_checkpoint(_port, endpoint):
            value = self.metadata(_port, endpoint)
            if endpoint == "tags":
                value["models"][0]["digest"] = "0" * 64
            return value

        with closing(self.open_database(":memory:")) as db, \
                patch.object(followup_runner, "api", side_effect=wrong_checkpoint), \
                patch.object(practice_pilot, "call_once") as call:
            with self.assertRaisesRegex(ValueError, "checkpoint differs"):
                followup_runner.execute_passes(db, 11434, self.manifest, self.requests)
            call.assert_not_called()
            self.assertEqual(db.execute("SELECT count(*) FROM attempts").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
