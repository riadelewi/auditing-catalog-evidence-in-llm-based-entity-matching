"""Measure the standalone prompt effect and compare gains on shared fresh pairs."""

import argparse
from collections import Counter
import json
from pathlib import Path

from scripts.analyze_heldout import paired_outcome
from scripts.count_followup_outcomes import OUTCOMES, USABLE, count_outcomes
from scripts.prepare_followup_schedule import require
from scripts.summarize_followup_conditions import PROMPT_NAMES, csv_text
from scripts.verify_followup_run import DEFAULT_OUTPUT


PROMPTS = ("approved", "part_number_first")


def summarize(outcomes):
    counts = Counter(outcomes)
    eligible = len(outcomes) - counts["missing"]
    net = counts["fixed"] - counts["harmed"]
    return {
        "scheduled_pairs": len(outcomes),
        "eligible_pairs": eligible,
        **{name: counts[name] for name in OUTCOMES},
        "before_correct": counts["stayed_correct"] + counts["harmed"],
        "after_correct": counts["stayed_correct"] + counts["fixed"],
        "net_correct": net,
        "accuracy_change_pp": round(100 * net / eligible, 4) if eligible else None,
    }


def compare(directory):
    outcomes, _ = count_outcomes(directory)
    index = {(row["pair_id"], row["prompt_variant"], row["before_condition"], row["after_condition"]): row
             for row in outcomes}
    cases = []
    for pair_id in dict.fromkeys(row["pair_id"] for row in outcomes):
        original, revised = [index[pair_id, prompt, "listings_only", "catalog_brief"] for prompt in PROMPTS]
        brief_to_fuller = [index[pair_id, prompt, "catalog_brief", "catalog_fuller"] for prompt in PROMPTS]
        label = original["benchmark_label"]
        require(all(row["benchmark_label"] == label for row in [revised, *brief_to_fuller]),
                f"{pair_id} has conflicting benchmark labels")
        listings_outcome = "missing"
        if original["before_verdict"] in USABLE and revised["before_verdict"] in USABLE:
            before = {"status": "ok", "verdict": original["before_verdict"]}
            after = {"status": "ok", "verdict": revised["before_verdict"]}
            listings_outcome = paired_outcome(before, after, label)
            if listings_outcome == "stayed_right":
                listings_outcome = "stayed_correct"
        shared = all(row["outcome"] != "missing" for row in brief_to_fuller)
        case = {
            "pair_id": pair_id, "screening_id": original["screening_id"],
            "anchor_product": original["anchor_product"], "benchmark_label": label,
            "listings_only_outcome": listings_outcome, "brief_to_fuller_shared_eligible": shared,
        }
        for prompt, listings, evidence in zip(PROMPTS, [original, revised], brief_to_fuller):
            case.update({
                f"{prompt}_listings_request_id": listings["before_request_id"],
                f"{prompt}_listings_verdict": listings["before_verdict"],
                f"{prompt}_brief_request_id": evidence["before_request_id"],
                f"{prompt}_brief_verdict": evidence["before_verdict"],
                f"{prompt}_fuller_request_id": evidence["after_request_id"],
                f"{prompt}_fuller_verdict": evidence["after_verdict"],
                f"{prompt}_brief_to_fuller_outcome": evidence["outcome"] if shared else "missing",
            })
        cases.append(case)
    listings = summarize([row["listings_only_outcome"] for row in cases])
    gains = {prompt: summarize([row[f"{prompt}_brief_to_fuller_outcome"] for row in cases]) for prompt in PROMPTS}
    original, revised = (gains[prompt] for prompt in PROMPTS)
    shared_count = original["eligible_pairs"]
    difference = revised["net_correct"] - original["net_correct"]
    return cases, {
        "primary_pass": 1,
        "listings_only": listings,
        "brief_to_fuller": gains,
        "shared_eligible_pairs": shared_count,
        "gain_difference_pp": round(100 * difference / shared_count, 4) if shared_count else None,
        "supports_directional_hypothesis": (revised["net_correct"] > 0 and difference > 0) if shared_count else None,
    }


def markdown(cases, summary):
    listings = summary["listings_only"]
    lines = [
        "# What the prompt added",
        "",
        "Pass 1 is the primary analysis. The [frozen scoring plan](../../docs/followup-run/analysis_plan.md) "
        "defines the comparisons. The [condition tables](condition_summary.md) show repeatability in pass 2.",
        "",
        "| Comparison | Eligible | Before correct | After correct | Fixed | Harmed | Stayed correct | Stayed wrong | Accuracy change |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    comparisons = [("Listings only, original to part numbers first", listings)]
    comparisons.extend((f"Brief to fuller, {PROMPT_NAMES[prompt].lower()}", row)
                       for prompt, row in summary["brief_to_fuller"].items())
    for name, row in comparisons:
        delta = row["accuracy_change_pp"]
        change = f"{delta:+.1f} pp" if delta is not None else "Unavailable"
        lines.append(f"| {name} | {row['eligible_pairs']}/{row['scheduled_pairs']} | {row['before_correct']} | "
                     f"{row['after_correct']} | {row['fixed']} | {row['harmed']} | {row['stayed_correct']} | "
                     f"{row['stayed_wrong']} | {change} |")
    lines += ["", "Both brief-to-fuller rows use pairs with a usable verdict in all four prompt and evidence combinations."]
    difference = summary["gain_difference_pp"]
    if difference is not None:
        lines.append(f"The part-number-first gain minus the original-prompt gain was **{difference:+.1f} percentage points**.")
    if summary["supports_directional_hypothesis"]:
        lines.append("The fuller excerpt improved accuracy with part numbers first, and its gain was larger than "
                     "the original prompt's gain. This supports the directional hypothesis on these pairs.")
    if summary["shared_eligible_pairs"]:
        shared = summary["shared_eligible_pairs"]
        original, revised = (summary["brief_to_fuller"][prompt]["after_correct"] for prompt in PROMPTS)
        lines.append(f"With the fuller excerpt, the original prompt got {original}/{shared} correct and "
                     f"the part-number-first prompt got {revised}/{shared} correct.")
    lines += ["", "## Listings-only changes", ""]
    for case in cases:
        if case["listings_only_outcome"] in {"fixed", "harmed"}:
            outcome = case["listings_only_outcome"].capitalize()
            lines.append(f"- {outcome} {case['screening_id']} ({case['anchor_product']}). "
                         f"Verdict changed from {case['approved_listings_verdict']} to "
                         f"{case['part_number_first_listings_verdict']}. "
                         f"The benchmark label is {case['benchmark_label']}.")
    lines += [
        "",
        "The [pair-level comparison](prompt_effect_cases.csv) gives the six request IDs and verdicts for each pair. "
        "The [summary data](prompt_effect.json) records counts and percentage-point changes.",
        "",
        "Rebuild with `python3 -m scripts.compare_followup_prompts` or verify with "
        "`python3 -m scripts.compare_followup_prompts --check`.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Verify the saved comparison against the rebuilt results")
    args = parser.parse_args()
    try:
        cases, summary = compare(args.directory)
        outputs = {
            "prompt_effect.json": json.dumps(summary, indent=2) + "\n",
            "prompt_effect_cases.csv": csv_text(cases),
            "prompt_effect.md": markdown(cases, summary),
        }
        for name, content in outputs.items():
            path = args.directory / name
            if args.check:
                require(path.read_bytes() == content.encode("utf-8"), f"{name} differs from the rebuilt comparison")
            else:
                path.write_bytes(content.encode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up prompt comparison failed: {exc}\n")
    print(f"Verified the prompt comparison for {len(cases)} pairs. No model calls.")


if __name__ == "__main__":
    main()
