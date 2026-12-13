"""Build paired results from the held-out prediction and attempt exports."""

from collections import Counter, defaultdict
import csv
import json

from scripts.heldout_runner import CONDITIONS, DATA, OUTPUT
from scripts.practice_pilot import PASSES, save, write_csv

STATES = ("visible", "hidden")
COMPARISONS = (
    ("add_verified_passage", "records_only", "verified_catalog"),
    ("show_catalog_number", "catalog_number_hidden", "verified_catalog"),
    ("substitute_sibling_number", "verified_catalog", "edited_catalog"),
)
JOINT_KEYS = (
    ("verified_catalog", "visible"), ("verified_catalog", "hidden"),
    ("records_only", "visible"), ("records_only", "hidden"),
)


def paired_outcome(before, after, label):
    if "unavailable" in (before["status"], after["status"]):
        return "unavailable"
    if not before["verdict"] or not after["verdict"]:
        return "missing"
    if before["verdict"] == label:
        return "stayed_right" if after["verdict"] == label else "harmed"
    return "fixed" if after["verdict"] == label else "stayed_wrong"


def analyze():
    with (OUTPUT / "predictions.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    with (OUTPUT / "attempts.jsonl").open(encoding="utf-8") as handle:
        attempts = [json.loads(line) for line in handle]
    with (DATA / "heldout/pairs.csv").open(encoding="utf-8", newline="") as handle:
        roster = {row["pair_id"]: row for row in csv.DictReader(handle)}
    by_pair = defaultdict(dict)
    groups = defaultdict(list)
    for row in rows:
        key = int(row["pass"]), row["condition"], row["field_state"]
        by_pair[row["pair_id"]][key] = row
        groups[key].append(row)
    if len(by_pair) != 20 or len(rows) != 320 or any(len(pair) != 16 for pair in by_pair.values()):
        raise ValueError("Expected 320 unique schedule rows across 20 pairs")
    if any(row["status"] not in ("complete", "failed", "unavailable") for row in rows):
        raise ValueError("Finish both passes before analyzing")

    pair_metrics, counts, cohort = [], defaultdict(Counter), []
    for pair_id, pair in by_pair.items():
        labels = {row["known_answer"] for row in pair.values()}
        label, = labels
        joint = [tuple(pair[(number, *key)]["verdict"] for key in JOINT_KEYS) for number in PASSES]
        if not all(all(verdicts) for verdicts in joint):
            repeat = "incomplete"
        elif joint[0] != joint[1]:
            repeat = "unstable"
        else:
            base, field_removed, passage_removed, both_removed = joint[0]
            repeat = "joint_only" if base == field_removed == passage_removed != both_removed else "repeatable_other"
        for number in PASSES:
            record = {
                "pair_id": pair_id, "pass": number, "known_answer": label, "joint_result": repeat,
                "visible_identifier_copies": roster[pair_id]["visible_copies_after_both_removals"],
            }
            for (pass_no, condition, state), row in pair.items():
                if pass_no == number:
                    record[f"{condition}_{state}_verdict"] = row["verdict"]
                    record[f"{condition}_{state}_status"] = row["status"]
                    record[f"{condition}_{state}_source_ids"] = row["source_ids"]
                    record[f"{condition}_{state}_citation_status"] = row["citation_status"]
            for comparison, before, after in COMPARISONS:
                for state in STATES:
                    outcome = paired_outcome(pair[number, before, state], pair[number, after, state], label)
                    record[f"{comparison}_{state}"] = outcome
                    counts[number, comparison, state][outcome] += 1
            pair_metrics.append(record)

    for (number, comparison, state), count in counts.items():
        eligible = 20 - count["missing"] - count["unavailable"]
        cohort.append({
            "pass": number, "comparison": comparison, "listing_field_state": state,
            "total_pairs": 20, "eligible": eligible,
            **{outcome: count[outcome] for outcome in
               ("fixed", "harmed", "stayed_right", "stayed_wrong", "missing", "unavailable")},
            "net_correct": count["fixed"] - count["harmed"],
        })
    accuracy = [
        {"pass": number, "condition": condition, "listing_field_state": state,
         "correct": sum(row["verdict"] == row["known_answer"] for row in group),
         "usable": sum(bool(row["verdict"]) for row in group)}
        for (number, condition, state), group in groups.items()
    ]
    joint_counts = Counter(row["joint_result"] for row in pair_metrics if row["pass"] == 1)
    repeatable = joint_counts["joint_only"] + joint_counts["repeatable_other"]
    comparable = [(pair[1, condition, state]["verdict"], pair[2, condition, state]["verdict"])
                  for pair in by_pair.values() for condition in CONDITIONS for state in STATES]
    costs = {}
    for number in PASSES:
        group = [row for row in attempts if row["pass"] == number]
        costs[str(number)] = {
            "calls": len(group),
            "retryable_failures": sum(row["status"] == "retryable" for row in group),
            "interrupted_attempts": sum(row["status"] == "interrupted" for row in group),
            "api_seconds": round(sum(row["seconds"] or 0 for row in group), 3),
        }
    write_csv(OUTPUT / "pair_metrics.csv", pair_metrics)
    write_csv(OUTPUT / "cohort_summary.csv", cohort)
    save(OUTPUT / "analysis.json", {
        "accuracy": accuracy,
        "repeat_agreement": {"agree": sum(bool(a) and a == b for a, b in comparable),
                             "comparable": sum(bool(a and b) for a, b in comparable)},
        "joint_removal": {"total_pairs": 20, "repeatable": repeatable,
                          "joint_only": joint_counts["joint_only"],
                          "incomplete": joint_counts["incomplete"], "unstable": joint_counts["unstable"]},
        "citation_status": dict(Counter(row["citation_status"] for row in rows if row["citation_status"])),
        "reported_catalog_citations": [
            {"pass": number, "condition": condition, "listing_field_state": state,
             "listed_c": sum(row["citation_status"] == "valid" and "C" in json.loads(row["source_ids"])
                             for row in group), "usable": sum(bool(row["verdict"]) for row in group)}
            for (number, condition, state), group in groups.items() if condition != "records_only"
        ],
        "cost": costs,
    })


if __name__ == "__main__":
    analyze()
