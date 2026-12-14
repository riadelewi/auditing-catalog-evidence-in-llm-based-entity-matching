"""Build the follow-up condition and repeatability tables from verified exports."""

import argparse
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path

from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_schedule import PLAN_MANIFEST, require
from scripts.verify_followup_run import DEFAULT_OUTPUT, verify


PROMPT_NAMES = {"approved": "Original", "part_number_first": "Part numbers first"}
EVIDENCE_NAMES = {"listings_only": "Listings only", "catalog_brief": "Brief catalog", "catalog_fuller": "Fuller catalog"}
CITATION_COLUMNS = ("valid", "valid_empty", "missing", "invalid", "unreadable", "request_failed")


def csv_text(rows):
    target = StringIO(newline="")
    csv_writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
    csv_writer.writeheader()
    csv_writer.writerows(rows)
    return target.getvalue()


def summarize(directory):
    verification = verify(directory)
    saved_verification = json.loads((directory / "run_validation.json").read_text(encoding="utf-8"))
    require(verification == saved_verification, "The result exports differ from the saved verification")
    plan = json.loads(PLAN_MANIFEST.read_text(encoding="utf-8"))
    predictions = read_rows(directory / "predictions.csv", {
        "pass", "pair_id", "prompt_variant", "condition", "known_answer", "verdict", "citation_status", "prompt_sha256",
    })
    condition_rows, repeat_rows = [], []
    for prompt in plan["prompt_variants"]:
        for condition in plan["evidence_conditions"]:
            pass_rows = {}
            for pass_no in plan["passes"]:
                selected = [row for row in predictions if row["prompt_variant"] == prompt
                            and row["condition"] == condition and int(row["pass"]) == pass_no]
                require(len(selected) == plan["pairs"], f"Incorrect coverage for {prompt} / {condition} / {pass_no}")
                citations = Counter(row["citation_status"] for row in selected)
                require(set(citations).issubset(CITATION_COLUMNS), "Unexpected citation status")
                usable = sum(row["verdict"] in ("Match", "Non-match") for row in selected)
                correct = sum(row["verdict"] == row["known_answer"] for row in selected)
                condition_rows.append({
                    "pass": pass_no, "prompt_variant": prompt, "condition": condition,
                    "scheduled": len(selected), "usable": usable, "correct": correct,
                    "accuracy_pct": round(100 * correct / usable, 4) if usable else "",
                    "missing_verdicts": len(selected) - usable,
                    **{f"citations_{name}": citations[name] for name in CITATION_COLUMNS},
                })
                pass_rows[pass_no] = {
                    (row["pair_id"], row["prompt_sha256"]): row["verdict"] for row in selected
                }
            first, second = pass_rows[1], pass_rows[2]
            require(first.keys() == second.keys(), f"Passes differ in {prompt} / {condition}")
            comparable = sum(bool(value and second[key]) for key, value in first.items())
            agreement = sum(bool(value and value == second[key]) for key, value in first.items())
            repeat_rows.append({
                "prompt_variant": prompt, "condition": condition, "scheduled_counterparts": len(first),
                "usable_in_both": comparable, "agree": agreement, "disagree": comparable - agreement,
                "missing_in_one_or_both": len(first) - comparable,
            })
    require(all(sum(row[key] for row in repeat_rows) == verification["repeatability"][key]
                for key in ("scheduled_counterparts", "usable_in_both", "agree", "disagree", "missing_in_one_or_both")),
            "Condition repeatability does not reconcile to the verified run")
    for pass_no in plan["passes"]:
        rows = [row for row in condition_rows if row["pass"] == pass_no]
        aggregate = verification["passes"][str(pass_no)]
        require(sum(r["scheduled"] for r in rows) == aggregate["scheduled"] and
                sum(r["usable"] for r in rows) == aggregate["usable_verdicts"] and
                sum(r["missing_verdicts"] for r in rows) == aggregate["missing_verdicts"],
                f"Coverage does not reconcile for pass {pass_no}")
        for key in CITATION_COLUMNS:
            require(sum(r[f"citations_{key}"] for r in rows) == aggregate["citation_status"].get(key, 0),
                    f"Citation counts do not reconcile for pass {pass_no}")
    return condition_rows, repeat_rows


def markdown(condition_rows, repeat_rows):
    results = {(row["prompt_variant"], row["condition"], row["pass"]): row for row in condition_rows}
    def accuracy(row):
        return f"{row['correct']}/{row['usable']} ({row['accuracy_pct']:.1f}%)" if row["usable"] else "Unavailable"

    lines = [
        "# Follow-up condition results", "",
        "Pass 1 reports accuracy on the 20 fresh pairs. Pass 2 repeats the same prompts to check agreement.",
        "The denominators in the accuracy columns count usable verdicts. The agreement denominator counts counterparts usable in both passes.",
        "", "| Prompt | Evidence | Scheduled per pass | Pass 1 correct / usable | Pass 2 correct / usable | Verdicts repeated |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for repeat in repeat_rows:
        p, c = repeat["prompt_variant"], repeat["condition"]
        first, second = results[p, c, 1], results[p, c, 2]
        lines.append(f"| {PROMPT_NAMES[p]} | {EVIDENCE_NAMES[c]} | {first['scheduled']} | "
                     f"{accuracy(first)} | {accuracy(second)} | {repeat['agree']}/{repeat['usable_in_both']} |")
    missing = sum(row["missing_verdicts"] for row in condition_rows)
    valid = sum(row["citations_valid"] for row in condition_rows)
    total = sum(row["scheduled"] for row in condition_rows)
    matches = sum(row["agree"] for row in repeat_rows)
    comparable = sum(row["usable_in_both"] for row in repeat_rows)
    lines.extend([
        "",
        f"The run had {missing} missing verdicts. {valid} of {total} responses had nonempty, valid source-ID lists. "
        f"Verdicts agreed for {matches} of {comparable} comparable questions across the two passes.",
        "",
        "The [condition summary CSV](condition_summary.csv) separates scheduled, usable, correct, and missing verdicts "
        "and gives each citation status for both passes. [Repeatability by condition](condition_repeatability.csv) "
        "reports comparable, agreeing, disagreeing, and incomplete counterparts.",
        "",
        "Rebuild these tables with `python3 -m scripts.summarize_followup_conditions`. "
        "Use `--check` to compare the current exports to the saved tables.",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Verify that the saved tables rebuild exactly")
    args = parser.parse_args()
    try:
        summaries, repeats = summarize(args.directory)
        outputs = {
            "condition_summary.csv": csv_text(summaries),
            "condition_repeatability.csv": csv_text(repeats),
            "condition_summary.md": markdown(summaries, repeats),
        }
        for filename, content in outputs.items():
            path = args.directory / filename
            if args.check:
                require(path.read_bytes() == content.encode("utf-8"), f"{filename} differs from the rebuilt table")
            else:
                path.write_bytes(content.encode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up condition summary failed: {exc}\n")
    print(f"Verified {len(repeats)} conditions in two passes and {sum(r['agree'] for r in repeats)} repeat agreements.")


if __name__ == "__main__":
    main()
