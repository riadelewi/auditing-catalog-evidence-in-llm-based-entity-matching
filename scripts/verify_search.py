"""Reproduce the three title-search comparisons without running a model."""

import hashlib
import json
import platform
from statistics import median
from time import perf_counter

from scripts.benchmark_matching import ROOT, analyze, candidate_scores, similarity, tokens
from scripts.prepare_benchmark import DATA, read_rows


def digest(ids):
    records = "".join(f"{i},{j}\n" for i, j in sorted(ids))
    return hashlib.sha256(records.encode("utf-8")).hexdigest()


def verify():
    original = json.loads((ROOT / "results/search_timings.json").read_text())
    diagnostics = analyze()  # Includes input checksums and validation cutoff selection.
    cutoff = diagnostics["title_jaccard_cutoff"]
    if cutoff != 7 / 11 or diagnostics["catalog_candidates"] != original["search_counts"]:
        raise ValueError("Unexpected validation threshold or search counts")

    def catalog(name):
        rows = read_rows(DATA / "raw" / name, {"id", "title"})
        return {r["id"]: tokens(r["title"]) for r in rows}

    left, right = catalog("tableA.csv"), catalog("tableB.csv")

    def exhaustive():
        return {(i, j) for j, y in right.items() for i, x in left.items()
                if similarity(x, y) >= cutoff}

    def indexed():
        return {(i, j) for i, j, score in candidate_scores(left, right, cutoff)
                if score >= cutoff}

    reference = None
    timings = []
    for order in [(exhaustive, indexed), (indexed, exhaustive), (exhaustive, indexed)]:
        for search in order:
            start = perf_counter()
            ids = search()
            elapsed = perf_counter() - start
            if reference is None:
                reference = ids
            fingerprint = digest(ids)
            if len(ids) != 820 or ids != reference:
                raise ValueError("Search methods disagree or candidate count changed")
            if fingerprint != original["timings"][len(timings)]["sha256"]:
                raise ValueError("Candidate IDs differ from the original run")
            timings.append(dict(method=search.__name__, seconds=elapsed,
                                count=len(ids), sha256=fingerprint))

    times = {name: median(t["seconds"] for t in timings if t["method"] == name)
             for name in ("exhaustive", "indexed")}
    return dict(python=platform.python_version(), platform=platform.platform(),
                search_counts=diagnostics["catalog_candidates"], timings=timings,
                median_seconds=times)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
