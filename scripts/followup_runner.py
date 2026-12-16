"""Prepare, preflight, run, and export the frozen follow-up evaluation."""

import argparse
from collections import Counter
from contextlib import closing
from fcntl import LOCK_EX, LOCK_NB, flock
import json
from pathlib import Path
import sqlite3

from scripts.compare_practice_models import CALL_TIMEOUT_SECONDS, api, now, save
from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_schedule import (
    COLUMNS, FOLLOWUP, ROOT, SCHEDULE, SETTINGS, check_saved_schedule, require,
)
from scripts.practice_pilot import run_pass, write_csv


RUN_ID = "followup-evaluation-01"
DATABASE = ROOT / "runs/followup/evaluation.sqlite3"
EXPORTS = ROOT / "runs/followup/exports"
DB_SCHEMA = """
CREATE TABLE run_manifest (run_id TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE questions (
    run_id TEXT NOT NULL REFERENCES run_manifest(run_id),
    schedule_id TEXT NOT NULL, pass INTEGER NOT NULL, number INTEGER NOT NULL,
    request_id TEXT NOT NULL UNIQUE, pair_id TEXT NOT NULL, screening_id TEXT NOT NULL,
    prompt_variant TEXT NOT NULL, condition TEXT NOT NULL, visible_source_ids TEXT NOT NULL,
    prompt_sha256 TEXT NOT NULL, known_answer TEXT NOT NULL, question TEXT NOT NULL,
    status TEXT NOT NULL, verdict TEXT, source_ids TEXT, citation_status TEXT,
    PRIMARY KEY (pass, number), UNIQUE (pass, pair_id, prompt_variant, condition)
);
CREATE TABLE attempts (
    id INTEGER PRIMARY KEY, pass INTEGER NOT NULL, number INTEGER NOT NULL, started_at TEXT NOT NULL,
    status TEXT NOT NULL, seconds REAL, reply TEXT, error TEXT,
    FOREIGN KEY (pass, number) REFERENCES questions (pass, number)
);
CREATE TABLE resumes (pass INTEGER NOT NULL, started_at TEXT NOT NULL, retained INTEGER NOT NULL);
"""
TABLES = {"run_manifest", "questions", "attempts", "resumes"}
PLAN_COLUMNS = (
    "run_id", "schedule_id", "pass", "number", "request_id", "pair_id", "screening_id",
    "prompt_variant", "condition", "visible_source_ids", "prompt_sha256", "known_answer", "question",
)


def load_storage_plan(run_id):
    plan = check_saved_schedule()
    config = json.loads(SETTINGS.read_text(encoding="utf-8"))
    roster = read_rows(FOLLOWUP / "pairs.csv", {"pair_id", "label"})
    labels = {row["pair_id"]: {"1": "Match", "0": "Non-match"}[row["label"]] for row in roster}
    with (FOLLOWUP / "prompt_preview.jsonl").open(encoding="utf-8") as handle:
        previews = {
            (row["pair_id"], row["prompt_variant"], row["condition"]): row
            for row in map(json.loads, handle)
        }
    requests = []
    for scheduled in read_rows(SCHEDULE, set(COLUMNS)):
        row = {**scheduled, "run_id": run_id, "pass": int(scheduled["pass"]), "number": int(scheduled["number"])}
        preview = previews[row["pair_id"], row["prompt_variant"], row["condition"]]
        visible = preview["visible_source_ids"]
        require(row.pop("source_ids") == "|".join(visible) and row["prompt_sha256"] == preview["prompt_sha256"],
                f"{row['request_id']} differs from its frozen preview")
        row["visible_source_ids"] = "|".join(visible)
        row["known_answer"] = labels[row["pair_id"]]
        row["question"] = json.dumps({
            "messages": preview["messages"], "visible_source_ids": visible,
        }, ensure_ascii=False)
        requests.append(row)
    manifest = {
        "database_schema_version": 1, "run_id": run_id,
        "schedule_id": plan["schedule_id"], "schedule_sha256": plan["schedule_sha256"],
        "input_sha256": plan["input_sha256"], "model": config["model"], "settings": config["request_settings"],
        "request_timeout_seconds": config["request_timeout_seconds"],
        "passes": plan["passes"], "planned_requests_per_pass": plan["planned_requests_per_pass"],
        "planned_requests": plan["total_planned_requests_before_retries"],
    }
    require(len(requests) == manifest["planned_requests"], "The saved request rows do not cover the schedule")
    return manifest, requests


def build_request_payload(row, settings):
    """Construct the API body using only the pinned settings and model message."""
    question = json.loads(row["question"])
    return {**settings, "messages": question["messages"]}


def table_names(db):
    return {row["name"] for row in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}


def check_storage(db, manifest, requests):
    require(table_names(db) == TABLES, "Database does not have the follow-up schema")
    stored = db.execute("SELECT run_id, value FROM run_manifest").fetchall()
    require(len(stored) == 1 and stored[0]["run_id"] == manifest["run_id"],
            "Database belongs to a different follow-up run")
    actual = json.loads(stored[0]["value"])
    metadata = {key: value for key, value in actual.items() if key != "storage_created_at"}
    require(metadata == manifest, "Database manifest differs from the saved schedule or settings")
    actual_rows = [dict(row) for row in db.execute(
        f"SELECT {', '.join(PLAN_COLUMNS)} FROM questions ORDER BY pass, number"
    )]
    require(actual_rows == requests, "Persisted question IDs or inputs differ from the saved schedule")
    return actual


def initialize_storage(db, manifest, requests):
    existing = table_names(db)
    if not existing:
        with db:
            db.executescript("BEGIN IMMEDIATE;\n" + DB_SCHEMA)
            saved = {**manifest, "storage_created_at": now()}
            db.execute("INSERT INTO run_manifest VALUES (?, ?)", (manifest["run_id"], json.dumps(saved)))
            db.executemany(
                f"INSERT INTO questions ({', '.join(PLAN_COLUMNS)}, status) "
                f"VALUES ({', '.join(':' + name for name in PLAN_COLUMNS)}, 'pending')",
                requests,
            )
            check_storage(db, manifest, requests)
    else:
        check_storage(db, manifest, requests)


def verify_runtime(port, manifest):
    """Check the local Ollama metadata before sending any model requests."""
    model = manifest["model"]
    version = api(port, "version")["version"]
    models = api(port, "tags")["models"]
    require(model["ollama_version"] == version and any(
        entry["name"] == model["tag"] and entry["digest"] == model["digest"] for entry in models
    ), "Local Ollama version or checkpoint differs from the confirmed follow-up settings")
    require(manifest["settings"]["model"] == model["tag"] and
            manifest["request_timeout_seconds"] == CALL_TIMEOUT_SECONDS,
            "The request settings differ from the configured runner")


def execute_passes(db, port, manifest, requests, passes=None):
    """Send pending questions through the shared request and retry logic."""
    check_storage(db, manifest, requests)
    verify_runtime(port, manifest)
    selected_passes = manifest["passes"] if passes is None else passes
    require(all(number in manifest["passes"] for number in selected_passes), "Unexpected follow-up pass number")
    for number in selected_passes:
        run_pass(db, port, number, manifest["settings"], payload_builder=build_request_payload)


def export(db, output, manifest, requests):
    actual = check_storage(db, manifest, requests)
    output.mkdir(parents=True, exist_ok=True)
    predictions = []
    for entry in db.execute("SELECT * FROM questions ORDER BY pass, number"):
        row = dict(entry)
        row.pop("question")
        predictions.append(row)
    write_csv(output / "predictions.csv", predictions)
    attempts = []
    for entry in db.execute("""
        SELECT q.run_id, q.schedule_id, q.request_id, q.pair_id, q.prompt_variant, q.condition, a.*
        FROM attempts AS a JOIN questions AS q USING (pass, number) ORDER BY a.id
    """):
        row = dict(entry)
        if row["reply"] is not None:
            row["reply"] = json.loads(row["reply"])
        attempts.append(row)
    (output / "attempts.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in attempts), encoding="utf-8"
    )
    save(output / "run_manifest.json", actual)
    counts = Counter(row["status"] for row in predictions)
    save(output / "summary.json", {
        "run_id": manifest["run_id"], "planned_requests": len(predictions),
        "request_statuses": dict(counts), "logged_attempts": len(attempts),
    })


def main(*, plan_loader=load_storage_plan, database=DATABASE, run_id=RUN_ID, exports=EXPORTS):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "check", "preflight", "run", "export"))
    parser.add_argument("--database", type=Path, default=database)
    parser.add_argument("--run-id", default=run_id)
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--pass-number", type=int, choices=(1, 2), help="Run only the given pass")
    args = parser.parse_args()
    if args.pass_number is not None and args.action != "run":
        parser.error("--pass-number applies to run")
    try:
        require(args.run_id == Path(args.run_id).name and args.run_id not in ("", ".", ".."),
                "Run ID is not a valid directory name")
        manifest, requests = plan_loader(args.run_id)
        if args.action == "init":
            args.database.parent.mkdir(parents=True, exist_ok=True)
        with args.database.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX | LOCK_NB)
            mode = {"init": "rwc", "run": "rw"}.get(args.action, "ro")
            with closing(sqlite3.connect(args.database.resolve().as_uri() + f"?mode={mode}", uri=True)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys = ON")
                if args.action == "init":
                    initialize_storage(db, manifest, requests)
                elif args.action == "preflight":
                    check_storage(db, manifest, requests)
                    verify_runtime(args.port, manifest)
                elif args.action == "run":
                    passes = None if args.pass_number is None else (args.pass_number,)
                    execute_passes(db, args.port, manifest, requests, passes)
                elif args.action == "export":
                    # Keep separate exports for a separately identified run.
                    export(db, exports / args.run_id, manifest, requests)
                else:
                    check_storage(db, manifest, requests)
                attempts = db.execute("SELECT count(*) FROM attempts").fetchone()[0]
        if args.action == "run":
            print(f"Run {args.run_id} has {attempts} logged attempts across its {len(requests)} scheduled requests.")
        elif args.action == "preflight":
            print(f"Verified {len(requests)} requests, the installed checkpoint, and Ollama version. "
                  f"Existing attempts: {attempts}. No model calls.")
        else:
            print(f"Verified {len(requests)} requests for {args.run_id}. Existing attempts: {attempts}. No model calls.")
    except KeyboardInterrupt:
        parser.exit(130, "Follow-up interrupted. Repeat the run command to resume pending requests.\n")
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Follow-up runner {args.action} failed: {exc}\n")


if __name__ == "__main__":
    main()
