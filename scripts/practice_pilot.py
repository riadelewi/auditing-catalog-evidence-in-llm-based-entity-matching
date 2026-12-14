"""Check, plan, run, resume, and export the two-pass practice pilot."""

import argparse
from collections import Counter
import csv
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
from pathlib import Path
from platform import platform
import sqlite3
from subprocess import check_output

from scripts.compare_practice_models import CALL_TIMEOUT_SECONDS, MODELS, api, call_once, now, save, score
from scripts.prepare_benchmark import DATA, read_rows
from scripts.preview_prompts import practice_variants


ROOT = DATA.parent
SELECTION = ROOT / "results/model-comparison/run_manifest.json"
PASSES = (1, 2)
REQUIRED = {
    ("records_only", "visible"), ("records_only", "hidden"),
    ("verified_catalog", "visible"), ("verified_catalog", "hidden"),
    ("catalog_number_hidden", "hidden"),
}
DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS manifest (id INTEGER PRIMARY KEY CHECK (id = 1), value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS questions (
    pass INTEGER NOT NULL, number INTEGER NOT NULL, pair_id TEXT NOT NULL, known_answer TEXT NOT NULL,
    condition TEXT NOT NULL, field_state TEXT NOT NULL, question TEXT,
    status TEXT NOT NULL, verdict TEXT, source_ids TEXT, citation_status TEXT,
    PRIMARY KEY (pass, number), UNIQUE (pass, pair_id, condition, field_state)
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY, pass INTEGER NOT NULL, number INTEGER NOT NULL, started_at TEXT NOT NULL,
    status TEXT NOT NULL, seconds REAL, reply TEXT, error TEXT,
    FOREIGN KEY (pass, number) REFERENCES questions (pass, number)
);
CREATE TABLE IF NOT EXISTS resumes (pass INTEGER NOT NULL, started_at TEXT NOT NULL, retained INTEGER NOT NULL);
"""


def load_plan():
    reference = json.loads(SELECTION.read_text(encoding="utf-8"))["4b"]
    for path, expected in reference["input_sha256"].items():
        if sha256((DATA / path).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Input checksum differs from the model comparison for {path}.")
    pairs = read_rows(DATA / "practice/pairs.csv", {"pair_id", "label", "edited_available"})
    labels = {row["pair_id"]: {"1": "Match", "0": "Non-match"}[row["label"]] for row in pairs}
    variants = list(practice_variants())
    scheduled = [
        (q["pair_id"], labels[q["pair_id"]], q["catalog_condition"], q["listing_field_state"], q, "pending")
        for q in variants
    ]
    skipped = [
        (row["pair_id"], labels[row["pair_id"]], "edited_catalog", state, None, "unavailable")
        for row in pairs if row["edited_available"] == "false" for state in ("visible", "hidden")
    ]
    if len(pairs) != 8 or len(scheduled) != 58 or len(skipped) != 6:
        raise ValueError("Expected 58 scheduled questions and six unavailable edits per pass.")
    return reference, scheduled + skipped


def initialize(db, reference, plan, port):
    tag = MODELS["4b"]
    models = api(port, "tags")["models"]
    loaded = next((model for model in models if model["name"] == tag), None)
    if loaded is None or loaded["digest"] != reference["model"]["digest"]:
        raise ValueError("The selected 4B checkpoint digest differs from the model comparison.")
    version = api(port, "version")["version"]
    if version != reference["ollama_version"]:
        raise ValueError("The Ollama version differs from the model comparison.")
    manifest = {
        "model": loaded,
        "ollama_version": version,
        "hardware_model": check_output(["sysctl", "-n", "hw.model"], text=True).strip(),
        "memory_bytes": int(check_output(["sysctl", "-n", "hw.memsize"], text=True)),
        "platform": platform(),
        "settings": reference["settings"],
        "input_sha256": reference["input_sha256"],
        "plan_sha256": sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest(),
        "request_timeout_seconds": CALL_TIMEOUT_SECONDS,
        "passes": list(PASSES),
        "planned_questions_per_pass": sum(entry[-1] == "pending" for entry in plan),
        "unavailable_questions_per_pass": sum(entry[-1] == "unavailable" for entry in plan),
    }
    db.executescript(DB_SCHEMA)
    with db:
        existing = db.execute("SELECT value FROM manifest WHERE id = 1").fetchone()
        if existing:
            saved = json.loads(existing[0])
            saved.pop("started_at")
            if saved != manifest:
                raise ValueError("Saved run inputs or settings differ from the current plan.")
            return
        db.execute("INSERT INTO manifest VALUES (1, ?)", (json.dumps({**manifest, "started_at": now()}),))
        db.executemany(
            """INSERT INTO questions (pass, number, pair_id, known_answer, condition, field_state, question, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [(pass_no, number, pair, label, condition, state, json.dumps(q) if q else None, status)
             for pass_no in PASSES
             for number, (pair, label, condition, state, q, status) in enumerate(plan, 1)],
        )


def run_question(db, port, row, settings, *, payload_builder=None):
    question = json.loads(row["question"])
    payload = (payload_builder(row, settings) if payload_builder else {**settings, "messages": question["messages"]})
    identity = (row["pass"], row["number"])
    with db:
        db.execute(
            "UPDATE attempts SET status='interrupted' WHERE pass=? AND number=? AND status='started'",
            identity,
        )
        retries = db.execute(
            "SELECT count(*) FROM attempts WHERE pass=? AND number=? AND status='retryable'", identity,
        ).fetchone()[0]
    while True:
        with db:
            attempt_id = db.execute(
                "INSERT INTO attempts (pass, number, started_at, status) VALUES (?, ?, ?, 'started')",
                (*identity, now()),
            ).lastrowid
        attempt, retryable = call_once(port, payload)
        reply = attempt.get("reply")
        retry = retryable and retries == 0
        status = "reply" if "reply" in attempt else ("retryable" if retry else "error")
        verdict, source_ids, citation_status = score(reply, question["visible_source_ids"])
        if status == "error":
            citation_status = "request_failed"
        with db:
            db.execute(
                "UPDATE attempts SET status=?, seconds=?, reply=?, error=? WHERE id=?",
                (status, attempt["seconds"], json.dumps(reply) if "reply" in attempt else None,
                 attempt.get("error"), attempt_id),
            )
            if not retry:
                db.execute(
                    """UPDATE questions SET status=?, verdict=?, source_ids=?, citation_status=?
                       WHERE pass=? AND number=?""",
                    ("complete" if verdict else "failed", verdict, json.dumps(source_ids), citation_status, *identity),
                )
        if not retry:
            return verdict
        retries += 1


def run_pass(db, port, pass_no, settings, *, payload_builder=None):
    with db:
        retained = db.execute(
            "SELECT count(*) FROM questions WHERE pass=? AND status IN ('complete', 'failed')", (pass_no,),
        ).fetchone()[0]
        if retained:
            db.execute("INSERT INTO resumes VALUES (?, ?, ?)", (pass_no, now(), retained))
    pending = db.execute(
        "SELECT * FROM questions WHERE pass=? AND status='pending' ORDER BY number", (pass_no,),
    ).fetchall()
    total = db.execute(
        "SELECT count(*) FROM questions WHERE pass=? AND status != 'unavailable'", (pass_no,),
    ).fetchone()[0]
    for row in pending:
        verdict = run_question(db, port, row, settings, payload_builder=payload_builder)
        print(f"Pass {pass_no} {row['number']}/{total}  {verdict or 'no usable verdict'}", flush=True)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def export(db, output):
    output.mkdir(parents=True, exist_ok=True)
    attempts = []
    for entry in db.execute("SELECT * FROM attempts ORDER BY id"):
        attempt = dict(entry)
        attempt["reply"] = json.loads(attempt["reply"]) if attempt["reply"] is not None else None
        attempts.append(attempt)
    predictions = []
    for entry in db.execute("SELECT * FROM questions ORDER BY pass, number"):
        row = dict(entry)
        question = row.pop("question")
        content = json.loads(question)["messages"][0]["content"] if question else None
        row["prompt_sha256"] = sha256(content.encode()).hexdigest() if content else ""
        predictions.append(row)
    write_csv(output / "predictions.csv", predictions)
    with (output / "attempts.jsonl").open("w", encoding="utf-8") as handle:
        handle.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in attempts)
    manifest = json.loads(db.execute("SELECT value FROM manifest WHERE id = 1").fetchone()[0])
    manifest["database_schema_version"] = 1
    save(output / "run_manifest.json", manifest)
    save(output / "summary.json", summarize(predictions, attempts, db))


def summarize(rows, attempts, db):
    summary = {}
    paired = {}
    pair_labels = {}
    for pass_no in PASSES:
        group = [row for row in rows if row["pass"] == pass_no]
        calls = [row for row in attempts if row["pass"] == pass_no]
        usable = [row for row in group if row["verdict"]]
        summary[str(pass_no)] = {
            "planned": sum(r["status"] != "unavailable" for r in group),
            "unavailable_edits": sum(r["status"] == "unavailable" for r in group),
            "usable": len(usable),
            "missing_verdicts": sum(r["status"] not in ("unavailable", "complete") for r in group),
            "correct": sum(r["verdict"] == r["known_answer"] for r in usable),
            "citation_status": dict(Counter(r["citation_status"] for r in group if r["citation_status"])),
            "actual_calls": len(calls),
            "question_api_seconds": round(sum(r["seconds"] or 0 for r in calls), 3),
            "resume_events": [dict(r) for r in db.execute("SELECT * FROM resumes WHERE pass=?", (pass_no,))],
        }
        for row in group:
            key = (row["pair_id"], row["condition"], row["field_state"])
            paired.setdefault(key, {})[pass_no] = row["verdict"]
            pair_labels[row["pair_id"]] = row["known_answer"]
    both = [v for v in paired.values() if all(v.values())]
    complete = [
        pair for pair in pair_labels if all(all(paired[(pair,) + condition].values()) for condition in REQUIRED)
    ]
    return {
        "passes": summary,
        "repeat_agreement": {"agree": sum(v[1] == v[2] for v in both), "comparable": len(both)},
        "complete_pairs_for_main_comparisons": len(complete),
        "complete_by_class": dict(Counter(pair_labels[pair] for pair in complete)),
        "incomplete_pairs": [pair for pair in pair_labels if pair not in complete],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "plan", "run", "export"))
    parser.add_argument("--database", type=Path, default=ROOT / "runs/practice-pilot/pilot.sqlite3")
    parser.add_argument("--output", type=Path, default=ROOT / "results/practice-pilot")
    parser.add_argument("--pass-number", type=int, choices=PASSES)
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    try:
        if args.action == "export":
            with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True) as db:
                db.row_factory = sqlite3.Row
                export(db, args.output)
            return
        reference, plan = load_plan()
        if args.action == "check":
            print("Inputs verified. Each pass has 58 questions and six unavailable edits.")
            return
        if args.action == "plan":
            for number, (pair, _, condition, state, _, status) in enumerate(plan, 1):
                print(f"{number:02} {pair} {condition} {state} {status}")
            return
        args.database.parent.mkdir(parents=True, exist_ok=True)
        with args.database.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX | LOCK_NB)
            with sqlite3.connect(args.database) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys = ON")
                initialize(db, reference, plan, args.port)
                for pass_no in (args.pass_number,) if args.pass_number else PASSES:
                    run_pass(db, args.port, pass_no, reference["settings"])
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Practice pilot failed: {exc}\n")


if __name__ == "__main__":
    main()
