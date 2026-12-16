"""Initialize, preflight, run, resume, and export the frozen replication."""

import csv
import json

from scripts import followup_runner
from scripts.prepare_benchmark import DATA
from scripts.prepare_followup_schedule import require
from scripts.prepare_replication_schedule import (
    SCHEDULE, SCHEDULE_ID, VALIDATION, build_schedule, dry_run, render_payloads,
)

ROOT = DATA.parent / "runs" / "replication"


def load_storage_plan(run_id):
    roster, settings, variants = render_payloads()
    schedule = SCHEDULE.read_text(encoding="utf-8")
    require(schedule == build_schedule(variants, roster), "Replication schedule differs from frozen inputs")
    validation = dry_run(schedule, roster, settings, variants)
    # JSON represents pass-number keys as strings.
    require(json.loads(json.dumps(validation)) == json.loads(VALIDATION.read_text(encoding="utf-8")),
            "Replication differs from the saved dry-run validation")
    requests = []
    for row in csv.DictReader(schedule.splitlines()):
        key = (row["pair_id"], row["condition"], row["prompt_variant"])
        payload, visible = variants[key]
        row.update(
            run_id=run_id,
            known_answer={"0": "Non-match", "1": "Match"}[roster[row["pair_id"]]["label"]],
            number=int(row["number"]),
            question=json.dumps({"messages": payload["messages"], "visible_source_ids": visible},
                                ensure_ascii=False),
            visible_source_ids=row.pop("source_ids"),
        )
        row["pass"] = int(row["pass"])
        require(followup_runner.build_request_payload(row, settings["request_settings"]) == payload,
                f"Stored request body differs from the dry run: {row['request_id']}")
        requests.append(row)
    manifest = {
        "database_schema_version": 1,
        "run_id": run_id,
        "schedule_id": SCHEDULE_ID,
        "schedule_sha256": validation["schedule_sha256"],
        "input_sha256": validation["input_sha256"],
        "payload_hashes_sha256": validation["ordered_request_payload_hashes_sha256"],
        "model": settings["model"],
        "settings": settings["request_settings"],
        "request_timeout_seconds": settings["request_timeout_seconds"],
        "passes": [1, 2],
        "planned_requests_per_pass": 1260,
        "planned_requests": validation["requests"],
    }
    return manifest, requests


if __name__ == "__main__":
    followup_runner.main(plan_loader=load_storage_plan, database=ROOT / "evaluation.sqlite3",
                         run_id=SCHEDULE_ID, exports=ROOT / "exports")
