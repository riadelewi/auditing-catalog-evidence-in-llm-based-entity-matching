"""Score the completed uniform-mask replication from its saved verdicts."""

import argparse
from collections import Counter
import csv
from itertools import product
import json
from pathlib import Path
from statistics import NormalDist, mean, stdev
from math import sqrt

from scripts.compare_practice_models import score
from scripts.prepare_followup_schedule import require
from scripts.prepare_replication_schedule import CONDITIONS
from scripts.replication_runner import SCHEDULE_ID, load_storage_plan


PROMPTS = ("approved", "part_number_first")
VERDICTS = {"Match", "Non-match"}


def paired_effect(differences):
    n = len(differences)
    effect = 100 * mean(differences) if n else None
    margin = 100 * NormalDist().inv_cdf(0.975) * stdev(differences) / sqrt(n) if n > 1 else None
    return {"usable_pairs": n, "gain_pp": effect,
            "ci95_pp": [effect - margin, effect + margin] if margin is not None else None,
            "difference_counts": dict(sorted(Counter(differences).items()))}


def analyze(directory):
    manifest, requests = load_storage_plan(SCHEDULE_ID)
    saved = json.loads((directory / "run_manifest.json").read_text(encoding="utf-8"))
    recorded = {k: v for k, v in saved.items() if k != "storage_created_at"}
    # The original audit included an expired access query in one source URL.
    # Accept that exact earlier audit hash after the documented URL-only correction.
    audit_path = "data/replication/audit.json"
    old_audit = "918f913ee6a6f9cd1c4b227473d06ca2d6d2e4caedeb5224651a03d1805c2931"
    corrected_audit = "eb11b1f06ff18bd57fc45d57c6023bf2d9c45de426dc4410184cf9f17cac056b"
    if (recorded["input_sha256"].get(audit_path) == old_audit
            and manifest["input_sha256"].get(audit_path) == corrected_audit):
        recorded["input_sha256"] = dict(recorded["input_sha256"], **{audit_path: corrected_audit})
    require(recorded == manifest,
            "Export manifest does not match the frozen plan")
    with (directory / "predictions.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    require(len(rows) == len(requests), "Export has missing rows")
    attempts_by_request = {}
    attempt_statuses = Counter()
    with (directory / "attempts.jsonl").open(encoding="utf-8") as file:
        for attempt in map(json.loads, file):
            attempts_by_request.setdefault(attempt["request_id"], []).append(attempt)
            attempt_statuses[attempt["status"]] += 1
    require(attempts_by_request.keys() == {row["request_id"] for row in rows},
            "Attempt log and predictions cover different requests")
    outcomes, labels = {}, {}
    cells = Counter()
    for row, request in zip(rows, requests, strict=True):
        for field in ("request_id", "pair_id", "pass", "number", "prompt_variant", "condition",
                      "prompt_sha256", "known_answer"):
            require(row[field] == str(request[field]), f"Unexpected {field} for {request['request_id']}")
        require(row["status"] in {"complete", "failed"}, f"Request still pending: {row['request_id']}")
        usable = row["verdict"] in VERDICTS
        require(usable == (row["status"] == "complete"), f"Inconsistent verdict: {row['request_id']}")
        attempts = attempts_by_request[row["request_id"]]
        require(all(a["pair_id"] == row["pair_id"] and a["pass"] == request["pass"] and
                    a["number"] == request["number"] and a["condition"] == row["condition"] and
                    a["prompt_variant"] == row["prompt_variant"] for a in attempts),
                f"Attempt metadata differs for {row['request_id']}")
        final_attempt = attempts[-1]
        require(final_attempt["status"] in {"reply", "error"}, f"No final attempt for {row['request_id']}")
        verdict, source_ids, citation_status = score(final_attempt["reply"], row["visible_source_ids"].split("|"))
        if final_attempt["status"] == "error":
            citation_status = "request_failed"
        require((verdict or "", source_ids, citation_status) ==
                (row["verdict"], json.loads(row["source_ids"]), row["citation_status"]),
                f"Saved verdict or citations differ from the original reply: {row['request_id']}")
        pass_number = int(row["pass"])
        pair = row["pair_id"]
        label = row["known_answer"]
        key = pass_number, pair, row["prompt_variant"], row["condition"]
        outcomes[key] = row["verdict"] if usable else None
        labels[pair] = label
        cells[pass_number, row["prompt_variant"], row["condition"], label, "scheduled"] += 1
        cells[pass_number, row["prompt_variant"], row["condition"], label, "usable"] += usable
        cells[pass_number, row["prompt_variant"], row["condition"], label, "correct"] += row["verdict"] == label

    def delta(pass_number, pair, prompt, before, after):
        left = outcomes[pass_number, pair, prompt, before]
        right = outcomes[pass_number, pair, prompt, after]
        if left is None or right is None:
            return None
        return int(right == labels[pair]) - int(left == labels[pair])

    analyses = {}
    accuracy = []
    for pass_number in (1, 2):
        pass_results = {}
        for group in ("all", "Match", "Non-match"):
            pairs = [pair for pair, label in labels.items() if group in ("all", label)]
            gains = {}
            for prompt in PROMPTS:
                brief = {pair: delta(pass_number, pair, prompt, "catalog_brief", "catalog_fuller")
                         for pair in pairs}
                listing = [delta(pass_number, pair, prompt, "listings_only", "catalog_fuller")
                           for pair in pairs]
                gains[prompt] = {
                    "fuller_vs_brief": paired_effect([value for value in brief.values() if value is not None]),
                    "fuller_vs_listings": paired_effect([value for value in listing if value is not None]),
                }
            interactions = []
            for pair in pairs:
                original, first = (delta(pass_number, pair, prompt, "catalog_brief", "catalog_fuller")
                                   for prompt in PROMPTS)
                if original is not None and first is not None:
                    interactions.append(first - original)
            pass_results[group] = {"prompt_results": gains, "interaction": paired_effect(interactions)}
        analyses[str(pass_number)] = pass_results

        for prompt, condition, group in product(PROMPTS, CONDITIONS, ("all", "Match", "Non-match")):
            counts = {metric: sum(cells[pass_number, prompt, condition, label, metric]
                                  for label in VERDICTS if group in ("all", label))
                      for metric in ("scheduled", "usable", "correct")}
            counts["accuracy_pct"] = 100 * counts["correct"] / counts["usable"] if counts["usable"] else None
            accuracy.append({"pass": pass_number, "prompt": prompt, "condition": condition,
                             "class": group, **counts})

    repeat = Counter()
    for pair, prompt, condition in product(labels, PROMPTS, CONDITIONS):
        first, second = (outcomes[n, pair, prompt, condition] for n in (1, 2))
        if first is None or second is None:
            repeat["missing_in_one_or_both"] += 1
        else:
            repeat["agree" if first == second else "disagree"] += 1
    return {"schedule_sha256": manifest["schedule_sha256"], "requests": len(rows),
            "statuses": dict(Counter(r["status"] for r in rows)),
            "attempt_statuses": dict(attempt_statuses),
            "citation_statuses": dict(Counter(r["citation_status"] for r in rows)),
            "primary": analyses["1"]["all"]["interaction"], "effects_by_pass_and_class": analyses,
            "accuracy": accuracy, "repeatability": dict(repeat)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    directory = parser.parse_args().results
    (directory / "analysis.json").write_text(json.dumps(analyze(directory), indent=2) + "\n", encoding="utf-8")
