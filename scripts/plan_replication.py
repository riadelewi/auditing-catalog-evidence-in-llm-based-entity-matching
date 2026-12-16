"""Paired power planning for a new uniform-mask replication. No model calls."""
from collections import Counter
from math import ceil, sqrt
from random import Random
from statistics import NormalDist, stdev
import json

from scripts.prepare_benchmark import DATA, read_rows

RESULTS = DATA.parent / "results"
NORMAL = NormalDist()
CRITICAL = NORMAL.inv_cdf(.975)
TARGET = 210


def pilot():
    rows = read_rows(RESULTS / "followup/prompt_effect_cases.csv", {"pair_id", "benchmark_label"})
    differences = []
    for row in rows:
        gains = {}
        for prompt in ("approved", "part_number_first"):
            brief, fuller = [row[f"{prompt}_{condition}_verdict"] for condition in ("brief", "fuller")]
            if not {brief, fuller} <= {"Match", "Non-match"}:
                raise ValueError("Incomplete pilot comparison")
            gains[prompt] = (fuller == row["benchmark_label"]) - (brief == row["benchmark_label"])
        differences.append(gains["part_number_first"] - gains["approved"])
    if len({row["pair_id"] for row in rows}) != len(differences):
        raise ValueError("Repeated pilot pair")
    return differences


def required(sd, effect, power):
    # Round up to an even number for equal representation of both labels.
    size = ((CRITICAL + NORMAL.inv_cdf(power)) * sd / effect) ** 2
    return 2 * ceil(size / 2)


def pool():
    sides = ("left_id", "right_id")
    used = {side: set() for side in sides}
    for study in ("practice", "heldout", "followup"):
        for row in read_rows(DATA / study / "pairs.csv", set(sides)):
            for side in sides:
                used[side].add(row[side])
    pending = [r for r in read_rows(DATA / "followup/screening.csv", {"status", "label", *sides})
               if r["status"] == "pending_screening" and all(r[s] not in used[s] for s in sides)]
    # Reserve the scarce matches first. This is a feasibility check, not a roster.
    counts = Counter()
    for row in sorted(pending, key=lambda r: r["label"], reverse=True):
        if all(row[s] not in used[s] for s in sides):
            counts[row["label"]] += 1
            for side in sides:
                used[side].add(row[side])
    return {"pending_excluding_prior_listing_ids": dict(Counter(r["label"] for r in pending)),
            "greedy_disjoint_by_listing_id": dict(counts)}


def simulate(effect, sd, trials=20000):
    # Three-point scenario with the requested mean and variance.
    rng = Random(6415)
    nonzero = sd ** 2 + effect ** 2
    positive = (nonzero + effect) / 2
    rejected = 0
    for _ in range(trials):
        total = squares = 0
        for _ in range(TARGET):
            draw = rng.random()
            if draw < nonzero:
                total += 1 if draw < positive else -1
                squares += 1
        variance = (squares - total ** 2 / TARGET) / (TARGET - 1)
        rejected += abs(total / TARGET) > CRITICAL * sqrt(variance / TARGET)
    return rejected / trials


def plan():
    values = pilot()
    return {
        "old_mask_pilot": {"counts": dict(Counter(values)), "sample_sd": stdev(values)},
        "two_sided_alpha": .05,
        "scenarios": [
            {"sd": sd, "effect_pp": pp, "power": power, "pairs": required(sd, pp / 100, power)}
            for sd in (stdev(values), .50, .60)
            for pp in (5, 10, 15) for power in (.80, .90)
        ],
        "target_complete_pairs": TARGET,
        "calls_two_passes_six_conditions": TARGET * 12,
        "simulation_sd_0.50": {"null_rejection_rate": simulate(0, .50),
                               "power_at_10pp": simulate(.10, .50)},
        "test_pool": pool(),
    }


if __name__ == "__main__":
    output = RESULTS / "replication_plan.json"
    output.write_text(json.dumps(plan(), indent=2) + "\n", encoding="utf-8")
