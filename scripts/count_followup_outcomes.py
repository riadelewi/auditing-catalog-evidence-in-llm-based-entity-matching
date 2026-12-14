"""Trace within-prompt outcome changes on the same fresh product pairs."""

import argparse
from collections import Counter
import json
from pathlib import Path

from scripts.analyze_heldout import paired_outcome
from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_evidence import load_index
from scripts.prepare_followup_schedule import FOLLOWUP, PLAN_MANIFEST, require
from scripts.summarize_followup_conditions import EVIDENCE_NAMES, PROMPT_NAMES, csv_text
from scripts.verify_followup_run import DEFAULT_OUTPUT, verify


COMPARISONS = (
    ("listings_only", "catalog_brief"),
    ("listings_only", "catalog_fuller"),
    ("catalog_brief", "catalog_fuller"),
)
OUTCOMES = ("fixed", "harmed", "stayed_correct", "stayed_wrong", "missing")
USABLE = {"Match", "Non-match"}


def count_outcomes(directory):
    run = verify(directory)
    require(run == json.loads((directory / "run_validation.json").read_text(encoding="utf-8")),
            "The result exports differ from the saved verification")
    plan = json.loads(PLAN_MANIFEST.read_text(encoding="utf-8"))
    sources = load_index(FOLLOWUP / "source_verification.jsonl", "pair_id")
    predictions = read_rows(directory / "predictions.csv", {
        "pass", "pair_id", "prompt_variant", "condition", "request_id", "screening_id",
        "known_answer", "verdict", "status",
    })
    pass_one = [row for row in predictions if row["pass"] == "1"]
    index = {(row["pair_id"], row["prompt_variant"], row["condition"]): row for row in pass_one}
    require(len(index) == len(pass_one), "Duplicate pass 1 variant")
    pair_ids = list(dict.fromkeys(row["pair_id"] for row in pass_one))
    require(len(pair_ids) == plan["pairs"] and set(pair_ids) == sources.keys(),
            "Fresh pair coverage does not match the frozen roster")

    details, summaries = [], []
    for prompt in plan["prompt_variants"]:
        for before, after in COMPARISONS:
            counts = Counter()
            for pair_id in pair_ids:
                baseline = index[pair_id, prompt, before]
                alternative = index[pair_id, prompt, after]
                label = baseline["known_answer"]
                require(label == alternative["known_answer"], f"{pair_id} has conflicting benchmark labels")
                if baseline["verdict"] in USABLE and alternative["verdict"] in USABLE:
                    outcome = paired_outcome(baseline, alternative, label)
                    if outcome == "stayed_right":
                        outcome = "stayed_correct"
                else:
                    outcome = "missing"
                require(outcome in OUTCOMES, f"{pair_id} has an unexpected outcome {outcome}")
                counts[outcome] += 1
                details.append({
                    "pass": 1, "prompt_variant": prompt, "before_condition": before, "after_condition": after,
                    "pair_id": pair_id, "screening_id": baseline["screening_id"],
                    "anchor_product": sources[pair_id]["product_identity"], "benchmark_label": label,
                    "before_request_id": baseline["request_id"], "after_request_id": alternative["request_id"],
                    "before_verdict": baseline["verdict"], "after_verdict": alternative["verdict"],
                    "outcome": outcome,
                })
            eligible = len(pair_ids) - counts["missing"]
            net = counts["fixed"] - counts["harmed"]
            summaries.append({
                "pass": 1, "prompt_variant": prompt, "before_condition": before, "after_condition": after,
                "scheduled_pairs": len(pair_ids), "eligible_pairs": eligible,
                **{name: counts[name] for name in OUTCOMES},
                "before_correct": counts["stayed_correct"] + counts["harmed"],
                "after_correct": counts["stayed_correct"] + counts["fixed"],
                "net_correct": net,
                "accuracy_change_pp": round(100 * net / eligible, 4) if eligible else "",
            })
    return details, summaries


def markdown(details, summaries):
    lines = [
        "# Follow-up paired outcomes",
        "",
        "Pass 1 compares the same fresh pairs before and after each evidence change under a fixed prompt. "
        "Each row uses pairs with usable verdicts in both conditions. The eligible column gives coverage.",
        "",
        "| Prompt | Evidence change | Eligible | Fixed | Harmed | Stayed correct | Stayed wrong | Accuracy change |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summaries:
        delta = f"{row['accuracy_change_pp']:+.1f} pp" if row["eligible_pairs"] else "Unavailable"
        evidence = EVIDENCE_NAMES[row["before_condition"]] + " to " + EVIDENCE_NAMES[row["after_condition"]].lower()
        lines.append(
            f"| {PROMPT_NAMES[row['prompt_variant']]} | {evidence} | {row['eligible_pairs']}/{row['scheduled_pairs']} | "
            f"{row['fixed']} | {row['harmed']} | {row['stayed_correct']} | {row['stayed_wrong']} | {delta} |"
        )
    lines += [
        "", "## Changed pairs",
        "",
        "The product names identify the source-verified listing in each pair. The detailed CSV gives both request IDs, "
        "the benchmark label, and the before and after verdicts.",
        "",
        "| Prompt | Evidence change | Fixed pairs | Harmed pairs |",
        "| --- | --- | --- | --- |",
    ]
    for row in summaries:
        group = [item for item in details if all(item[key] == row[key] for key in
                 ("prompt_variant", "before_condition", "after_condition"))]
        changed = {
            name: ", ".join(f"{item['screening_id']} ({item['anchor_product']})"
                            for item in group if item["outcome"] == name) or "None"
            for name in ("fixed", "harmed")
        }
        evidence = EVIDENCE_NAMES[row["before_condition"]] + " to " + EVIDENCE_NAMES[row["after_condition"]].lower()
        lines.append(f"| {PROMPT_NAMES[row['prompt_variant']]} | {evidence} | {changed['fixed']} | {changed['harmed']} |")
    lines += [
        "",
        "Use the [comparison counts](paired_summary.csv) for the report and the [pair-level outcome log](paired_outcomes.csv) "
        "to trace examples. Rebuild or verify these tables with `python3 -m scripts.count_followup_outcomes` or "
        "`python3 -m scripts.count_followup_outcomes --check`.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Verify that the saved tables rebuild exactly")
    args = parser.parse_args()
    try:
        details, summaries = count_outcomes(args.directory)
        outputs = {
            "paired_outcomes.csv": csv_text(details),
            "paired_summary.csv": csv_text(summaries),
            "paired_outcomes.md": markdown(details, summaries),
        }
        for filename, content in outputs.items():
            path = args.directory / filename
            if args.check:
                require(path.read_bytes() == content.encode("utf-8"), f"{filename} differs from the rebuilt table")
            else:
                path.write_bytes(content.encode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up outcome summary failed: {exc}\n")
    print(f"Verified {len(summaries)} comparisons covering {len(details)} paired outcome rows. No model calls.")


if __name__ == "__main__":
    main()
