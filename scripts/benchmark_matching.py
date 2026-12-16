"""Reproduce the offline matching baseline and post-hoc follow-up diagnostics."""

from collections import Counter, defaultdict
import json
from math import ceil, comb, floor
import re

from scripts.prepare_benchmark import DATA, FILES, build_manifest, read_rows
from scripts.prepare_followup_evidence import load_index
from scripts.preview_prompts import index_rows

ROOT = DATA.parent
OUTPUT = ROOT / "results/matching_diagnostics.json"


def tokens(title):
    return frozenset(re.findall(r"[a-z0-9]+", title.lower()))


def similarity(left, right):
    shared = len(left & right)
    return shared / (len(left) + len(right) - shared) if shared else 0.0


def metrics(observations, threshold):
    counts = Counter((label, score >= threshold) for label, score in observations)
    tp, fp = counts[True, True], counts[False, True]
    fn, tn = counts[True, False], counts[False, False]

    def ratio(numerator, denominator):
        return round(numerator / denominator, 6) if denominator else None

    return dict(pairs=len(observations), tp=tp, fp=fp, fn=fn, tn=tn,
                precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn),
                f1=ratio(2 * tp, 2 * tp + fp + fn), accuracy=ratio(tp + tn, len(observations)))


def choose_threshold(validation):
    # Evaluate ties together. Descending order keeps the stricter cutoff on equal F1.
    if not validation:
        raise ValueError("No validation observations")
    positives = sum(label for label, _ in validation)
    groups = defaultdict(list)
    for label, score in validation:
        groups[score].append(label)
    predicted = correct = 0
    best_f1 = -1
    for score in sorted(groups, reverse=True):
        predicted += len(groups[score])
        correct += sum(groups[score])
        f1 = 2 * correct / (positives + predicted)
        if f1 > best_f1:
            best_f1, cutoff = f1, score
    return cutoff


def candidate_scores(left, right, threshold):
    """Yield candidate IDs and exact scores, preserving every match at the cutoff."""
    if not 0 < threshold <= 1:
        raise ValueError("Index requires a threshold in (0, 1]")
    # Index the smaller catalog and discard each query's counts before the next one.
    postings = defaultdict(list)
    for key, words in left.items():
        for word in words:
            postings[word, len(words)].append(key)
    for right_id, words in right.items():
        # Jaccard cannot exceed the shorter title size divided by the longer.
        # Round outwards at the boundaries so floating-point ties survive.
        minimum = floor(len(words) * threshold)
        maximum = ceil(len(words) / threshold)
        overlaps = Counter(
            key for word in words for size in range(minimum, maximum + 1)
            for key in postings.get((word, size), ())
        )
        for key, common in overlaps.items():
            union = len(left[key]) + len(words) - common
            yield key, right_id, common / union


def candidate_counts(left, right, threshold):
    candidates = accepted = 0
    for _, _, score in candidate_scores(left, right, threshold):
        candidates += 1
        accepted += score >= threshold
    return dict(possible=len(left) * len(right), candidate_pairs=candidates, above_or_at_cutoff=accepted)


def paired_change(deltas):
    fixed = deltas.count(1)
    harmed = deltas.count(-1)
    changed = fixed + harmed
    tail = sum(comb(changed, i) for i in range(min(fixed, harmed) + 1))
    return dict(fixed=fixed, harmed=harmed, unchanged=len(deltas) - changed,
                exact_two_sided_p=min(1, 2 * tail / 2 ** changed))


def followup(cutoff):
    folder = DATA / "followup"
    listings = load_index(folder / "masked_listings.jsonl", "pair_id")
    roster = read_rows(folder / "pairs.csv", {"pair_id", "label"})
    rows = read_rows(ROOT / "results/followup/predictions.csv",
                     {"pass", "pair_id", "prompt_variant", "condition", "known_answer", "verdict"})
    primary = [row for row in rows if row["pass"] == "1"]
    predictions = {(r["pair_id"], r["prompt_variant"], r["condition"]): r for r in primary}
    if len(predictions) != len(primary) or len(primary) != 6 * len(roster):
        raise ValueError("Unexpected primary prediction coverage")
    scores = defaultdict(list)
    changes = defaultdict(list)
    for pair in roster:
        key = pair["pair_id"]
        label = pair["label"] == "1"
        sides = [listings[key][side] for side in ("left", "right")]
        both = all(any("[hidden]" in value for value in side.values()) for side in sides)
        scores["both_masked"].append((label, both))
        titles = [tokens(side["title"].replace("[hidden]", "")) for side in sides]
        scores["title"].append((label, similarity(*titles)))
        for prompt in ("approved", "part_number_first"):
            correct = {}
            for condition in ("listings_only", "catalog_brief", "catalog_fuller"):
                row = predictions[key, prompt, condition]
                expected = "Match" if label else "Non-match"
                if row["known_answer"] != expected or row["verdict"] not in ("Match", "Non-match"):
                    raise ValueError(f"Inconsistent or incomplete verdict for {key}")
                match = row["verdict"] == "Match"
                scores[f"{prompt}_{condition}"].append((label, match))
                correct[condition] = match == label
            for baseline in ("listings_only", "catalog_brief"):
                changes[f"{prompt}_fuller_vs_{baseline}"].append(correct["catalog_fuller"] - correct[baseline])
    original = changes["approved_fuller_vs_catalog_brief"]
    revised = changes["part_number_first_fuller_vs_catalog_brief"]
    differences = [b - a for a, b in zip(original, revised, strict=True)]
    signs = [(value > 0) - (value < 0) for value in differences]
    contrast = paired_change(signs)
    return {
        "gain_comparison": {
            "difference_pp": 100 * sum(differences) / len(differences),
            "larger_part_number_first": contrast["fixed"],
            "larger_original": contrast["harmed"],
            "ties": contrast["unchanged"],
            "two_sided_sign_test_p": contrast["exact_two_sided_p"],
        },
        "metrics": {name: metrics(values, cutoff if name == "title" else 1) for name, values in scores.items()},
        "paired_changes": {name: paired_change(values) for name, values in changes.items()},
    }


def analyze():
    paths = {name: DATA / "raw" / name for name in FILES}
    if build_manifest(paths) != json.loads((DATA / "benchmark_manifest.json").read_text()):
        raise ValueError("Benchmark differs from the saved manifest")

    def catalog(filename):
        rows = index_rows(read_rows(paths[filename], {"id", "title"}), "id", filename)
        return {key: tokens(row["title"]) for key, row in rows.items()}

    left, right = catalog("tableA.csv"), catalog("tableB.csv")

    def observations(filename):
        rows = read_rows(paths[filename], {"label", "ltable_id", "rtable_id"})
        return [(row["label"] == "1", similarity(left[row["ltable_id"]], right[row["rtable_id"]]))
                for row in rows]

    validation = observations("valid.csv")
    cutoff = choose_threshold(validation)
    if cutoff <= 0:
        raise ValueError("Index requires a positive threshold")
    test = observations("test.csv")
    return {
        "title_jaccard_cutoff": cutoff,
        "validation": metrics(validation, cutoff),
        "test": metrics(test, cutoff),
        "test_positive_pairs_without_shared_token": sum(label and score == 0 for label, score in test),
        "catalog_candidates": candidate_counts(left, right, cutoff),
        "followup": followup(cutoff),
    }


if __name__ == "__main__":
    report = json.dumps(analyze(), indent=2) + "\n"
    OUTPUT.write_text(report, encoding="utf-8")
    print(report, end="")
