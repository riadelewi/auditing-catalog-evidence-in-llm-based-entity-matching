"""Export follow-up errors by benchmark class and exact messages for reviewed cases."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from scripts.count_followup_outcomes import USABLE
from scripts.followup_runner import RUN_ID, check_storage, load_storage_plan
from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_schedule import require
from scripts.summarize_followup_conditions import EVIDENCE_NAMES, PROMPT_NAMES, csv_text
from scripts.verify_followup_run import DEFAULT_OUTPUT, verify


REVIEWED = ("F-M0014", "F-M0016", "F-M0019", "F-M0024", "F-M0025", "F-N0021")


def review(directory, database):
    verification = verify(directory)
    require(verification == json.loads((directory / "run_validation.json").read_text(encoding="utf-8")),
            "The result exports differ from the saved verification")
    manifest, requests = load_storage_plan(RUN_ID)
    if database is not None:
        with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            check_storage(db, manifest, requests)
    by_id = {row["request_id"]: row for row in requests}
    predictions = read_rows(directory / "predictions.csv", {
        "pass", "request_id", "screening_id", "pair_id", "prompt_variant", "condition",
        "known_answer", "verdict", "source_ids", "citation_status", "prompt_sha256", "visible_source_ids",
    })
    first_pass = [row for row in predictions if row["pass"] == "1"]
    class_errors = []
    for prompt in PROMPT_NAMES:
        for condition in EVIDENCE_NAMES:
            group = [row for row in first_pass if row["prompt_variant"] == prompt and row["condition"] == condition]
            for label, error in (("Match", "false_non_match"), ("Non-match", "false_match")):
                scheduled = [row for row in group if row["known_answer"] == label]
                usable = [row for row in scheduled if row["verdict"] in USABLE]
                wrong = [row for row in usable if row["verdict"] != label]
                class_errors.append({
                    "pass": 1,
                    "prompt_variant": prompt,
                    "condition": condition,
                    "benchmark_class": label,
                    "error_type": error,
                    "scheduled": len(scheduled),
                    "usable": len(usable),
                    "errors": len(wrong),
                    "error_rate_pct": round(100 * len(wrong) / len(usable), 4) if usable else "",
                    "missing": len(scheduled) - len(usable),
                    "error_screening_ids": "|".join(sorted(row["screening_id"] for row in wrong)),
                })

    cases = []
    for row in first_pass:
        if row["screening_id"] not in REVIEWED:
            continue
        question = json.loads(by_id[row["request_id"]]["question"])
        messages = question["messages"]
        require(len(messages) == 1 and messages[0]["role"] == "user"
                and sha256(messages[0]["content"].encode("utf-8")).hexdigest() == row["prompt_sha256"],
                f"{row['request_id']} has a mismatched saved message")
        require(question["visible_source_ids"] == row["visible_source_ids"].split("|"),
                f"{row['request_id']} has a mismatched visible source list")
        cases.append({
            "pass": 1,
            **{key: row[key] for key in (
                "request_id", "screening_id", "pair_id", "prompt_variant", "condition", "known_answer",
                "verdict", "prompt_sha256", "citation_status",
            )},
            "reported_citations": json.loads(row["source_ids"]),
            **question,
        })
    expected = {(pair, prompt, condition) for pair in REVIEWED for prompt in PROMPT_NAMES for condition in EVIDENCE_NAMES}
    require(len(cases) == len(expected) and
            {(row["screening_id"], row["prompt_variant"], row["condition"]) for row in cases} == expected,
            "Reviewed case messages do not cover the expected conditions")
    return class_errors, cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--database", type=Path, help="Also check all messages against the local saved run database")
    parser.add_argument("--check", action="store_true", help="Verify the saved artifacts byte for byte")
    args = parser.parse_args()
    try:
        class_errors, cases = review(args.directory, args.database)
        outputs = {
            "class_errors.csv": csv_text(class_errors),
            "error_review_cases.jsonl": "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in cases),
        }
        for name, content in outputs.items():
            path = args.directory / name
            if args.check:
                require(path.read_bytes() == content.encode("utf-8"), f"{name} differs from the rebuilt review")
            else:
                path.write_bytes(content.encode("utf-8"))
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Follow-up error review failed: {exc}\n")
    print(f"Verified {len(class_errors)} class counts and {len(cases)} case messages. No model calls.")


if __name__ == "__main__":
    main()
