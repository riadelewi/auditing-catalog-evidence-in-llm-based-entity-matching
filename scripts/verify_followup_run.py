"""Verify the completed follow-up exports against their frozen schedule and raw replies."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from scripts.compare_practice_models import score, save
from scripts.followup_runner import ROOT, RUN_ID, load_storage_plan
from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_schedule import require


DEFAULT_OUTPUT = ROOT / "results/followup"
REQUEST_FIELDS = (
    "run_id", "schedule_id", "pass", "number", "request_id", "pair_id",
    "screening_id", "prompt_variant", "condition", "visible_source_ids", "prompt_sha256", "known_answer",
)
ATTEMPT_FIELDS = ("run_id", "schedule_id", "request_id", "pair_id", "prompt_variant", "condition", "pass", "number")


def verify(directory):
    manifest, plan = load_storage_plan(RUN_ID)
    export_manifest = json.loads((directory / "run_manifest.json").read_text(encoding="utf-8"))
    require({key: value for key, value in export_manifest.items() if key != "storage_created_at"} == manifest,
            "Exported run manifest differs from the frozen run plan")
    predictions = read_rows(directory / "predictions.csv", {
        *REQUEST_FIELDS, "status", "verdict", "source_ids", "citation_status",
    })
    require(len(predictions) == len(plan), "Exported prediction count differs from the frozen plan")
    for row, expected in zip(predictions, plan, strict=True):
        require(all(row[key] == str(expected[key]) for key in REQUEST_FIELDS),
                f"{row['request_id']} differs from the frozen schedule")
        require(row["status"] in ("complete", "failed"), f"{row['request_id']} did not reach a terminal status")

    by_id = {row["request_id"]: row for row in predictions}
    with (directory / "attempts.jsonl").open(encoding="utf-8") as handle:
        attempts = [json.loads(line) for line in handle]
    require(len({attempt["id"] for attempt in attempts}) == len(attempts), "Duplicate attempt IDs")
    export_summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    require(export_summary == {
        "run_id": RUN_ID, "planned_requests": len(predictions),
        "request_statuses": dict(Counter(row["status"] for row in predictions)),
        "logged_attempts": len(attempts),
    }, "Exported summary disagrees with the prediction and attempt logs")
    histories = defaultdict(list)
    for attempt in sorted(attempts, key=lambda item: item["id"]):
        request_id = attempt["request_id"]
        require(request_id in by_id, f"Unknown request ID in the attempt log: {request_id}")
        require(all(str(attempt[key]) == by_id[request_id][key] for key in ATTEMPT_FIELDS),
                f"{request_id} has an inconsistent attempt record")
        require(attempt["status"] in ("reply", "error", "retryable", "interrupted"),
                f"{request_id} has an unfinished or unknown attempt status")
        if attempt["status"] == "reply":
            require(attempt["reply"]["model"] == manifest["model"]["tag"],
                    f"{request_id} returned a different model tag")
        histories[request_id].append(attempt)

    for row in predictions:
        request_id = row["request_id"]
        history = histories[request_id]
        require(history and history[-1]["status"] in ("reply", "error"),
                f"{request_id} is missing a terminal attempt")
        require(all(item["status"] in ("retryable", "interrupted") for item in history[:-1]),
                f"{request_id} has more than one terminal attempt")
        verdict, sources, citation_status = score(history[-1]["reply"], row["visible_source_ids"].split("|"))
        if history[-1]["status"] == "error":
            citation_status = "request_failed"
        require(row["verdict"] == (verdict or "") and json.loads(row["source_ids"]) == sources and
                row["citation_status"] == citation_status and row["status"] == ("complete" if verdict else "failed"),
                f"{request_id} scoring disagrees with the logged reply")

    per_pass = {}
    paired = {}
    for number in manifest["passes"]:
        group = [row for row in predictions if row["pass"] == str(number)]
        calls = [call for call in attempts if call["pass"] == number]
        calls_by_status = Counter(call["status"] for call in calls)
        per_pass[str(number)] = {
            "scheduled": len(group),
            "usable_verdicts": sum(bool(row["verdict"]) for row in group),
            "missing_verdicts": sum(not row["verdict"] for row in group),
            "citation_status": dict(Counter(row["citation_status"] for row in group)),
            "logged_attempts": len(calls),
            "retryable_failures": calls_by_status["retryable"],
            "interrupted_attempts": calls_by_status["interrupted"],
            "attempt_status": dict(calls_by_status),
            "api_seconds": round(sum(call["seconds"] or 0 for call in calls), 3),
        }
        paired[number] = {
            (row["pair_id"], row["prompt_variant"], row["condition"], row["prompt_sha256"]): row["verdict"]
            for row in group
        }
    first, second = (paired[number] for number in manifest["passes"])
    require(first.keys() == second.keys(), "The two passes have different question sets or hashes")
    comparable = sum(bool(value and second[key]) for key, value in first.items())
    agree = sum(bool(value and value == second[key]) for key, value in first.items())
    return {
        "run_id": RUN_ID, "schedule_sha256": manifest["schedule_sha256"],
        "planned_requests": len(plan), "prediction_rows_verified": len(predictions), "passes": per_pass,
        "repeatability": {
            "scheduled_counterparts": len(first), "usable_in_both": comparable,
            "agree": agree, "disagree": comparable - agree, "missing_in_one_or_both": len(first) - comparable,
        },
        "export_sha256": {
            name: sha256((directory / name).read_bytes()).hexdigest()
            for name in ("predictions.csv", "attempts.jsonl", "run_manifest.json", "summary.json")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--write-report", action="store_true", help="Save the verified summary next to the exports")
    args = parser.parse_args()
    try:
        report = verify(args.directory)
        if args.write_report:
            save(args.directory / "run_validation.json", report)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up export verification failed: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
