"""Initialize the follow-up roster and deterministic screening log."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import random
import re
import sys

from scripts.prepare_benchmark import DATA, FILES, build_manifest, read_rows


SEED = 6415
SPLIT = "test"
SIDES = {"left": "tableA.csv", "right": "tableB.csv"}
PRESENTATION = {
    ("left", "10"): "LaCie ForMoa black 130935",
    ("left", "219"): "Microsoft Wireless Mobile Mouse 4000, Komen edition",
    ("right", "729"): "Microsoft Wireless Mobile Mouse 4000, nearby Berry Pink variant",
    ("right", "2429"): "Adesso black iPad case ACS-100FB",
    ("right", "6666"): "Microsoft Wireless Mobile Mouse 4000, Ruby Pink edition",
    ("right", "8696"): "Microsoft Wireless Mobile Mouse 4000, Komen edition",
    ("right", "16186"): "Adesso black iPad case, nearby ACS-110GB variant",
}
REVIEWED_OVERLAPS = {
    "test:856:2814": "The right listing repeats the title and model text of practice listing B 4722 under a different ID.",
    "test:1888:14169": "The right listing is a blue Logitech M315, also present in held-out listing A 1656. "
                        "Excluded conservatively because the exact retail SKU is unclear.",
}
PAIR_FIELDS = ["screening_id", "pair_id", "split", "test_csv_line", "left_id", "right_id", "label"]
ROSTER_FIELDS = [*PAIR_FIELDS, "anchor_side", "anchor_identifier", "masked_listing_fields"]
SCREENING_FIELDS = [
    *PAIR_FIELDS, "class_rank", "status", "prior_listing_refs", "possible_identity_refs",
    "verified_side", "verified_identifier", "source_url", "source_locator", "verified_extra_detail", "reason",
]


def write_csv(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def source_exclusions():
    rows = []
    for phase in ("practice", "heldout"):
        for pair in read_rows(DATA / phase / "pairs.csv", {"pair_id", "left_id", "right_id"}):
            for side in SIDES:
                rows.append({"side": side, "listing_id": pair[f"{side}_id"], "source": phase,
                             "reference": pair["pair_id"]})
    rows.extend({"side": side, "listing_id": listing_id, "source": "presentation", "reference": note}
                for (side, listing_id), note in PRESENTATION.items())
    return rows


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def identity_keys(listing):
    brand, model = (normalize(listing[key]) for key in ("brand", "modelno"))
    title = " ".join(listing["title"].casefold().split())
    if brand and title:
        yield "title", brand, title
    if brand and len(model) >= 3 and any(char.isdigit() for char in model):
        yield "model", brand, model


def screen(exclusions, listings, pairs):
    exact = defaultdict(set)
    identities = defaultdict(set)
    for row in exclusions:
        key = row["side"], row["listing_id"]
        ref = f"{row['source']}:{key[0]}:{key[1]}"
        exact[key].add(ref)
        for identity in identity_keys(listings[key[0]][key[1]]):
            identities[identity].add(ref)

    grouped = {"1": [], "0": []}
    for line, pair in enumerate(pairs, start=2):
        grouped[pair["label"]].append((line, pair))

    for label, group in grouped.items():
        random.Random(SEED).shuffle(group)
        prefix = "M" if label == "1" else "N"
        for rank, (line, pair) in enumerate(group, start=1):
            left_id, right_id = pair["ltable_id"], pair["rtable_id"]
            pair_id = f"{SPLIT}:{left_id}:{right_id}"
            keys = (("left", left_id), ("right", right_id))
            hits = set().union(*(exact.get(key, ()) for key in keys))
            possible = set()
            if not hits:
                for side, listing_id in keys:
                    for identity in identity_keys(listings[side][listing_id]):
                        possible.update(identities.get(identity, ()))
            if hits:
                status, reason = "excluded_prior_listing", "Reuses a listing ID from an earlier example."
            elif pair_id in REVIEWED_OVERLAPS:
                if not possible:
                    raise ValueError(f"Previously reviewed identity candidate {pair_id} no longer has an overlap lead.")
                status, reason = "excluded_prior_identity", REVIEWED_OVERLAPS[pair_id]
            elif possible:
                status, reason = "pending_identity_review", "Matching title or model code needs product-level review."
            else:
                status, reason = "pending_screening", ""
            yield {
                "screening_id": f"F-{prefix}{rank:04d}", "pair_id": pair_id,
                "split": SPLIT, "test_csv_line": line, "left_id": left_id, "right_id": right_id,
                "label": label, "class_rank": rank, "status": status,
                "prior_listing_refs": "|".join(sorted(hits)), "possible_identity_refs": "|".join(sorted(possible)),
                "reason": reason,
            }


def initialize(output):
    paths = {name: DATA / "raw" / name for name in FILES}
    benchmark = json.loads((DATA / "benchmark_manifest.json").read_text(encoding="utf-8"))
    if build_manifest(paths) != benchmark:
        raise ValueError("Local benchmark files do not match the pinned manifest.")
    listings = {
        side: {row["id"]: row for row in read_rows(paths[file], {"id", "title", "modelno", "brand"})}
        for side, file in SIDES.items()
    }
    pairs = read_rows(paths[f"{SPLIT}.csv"], {"ltable_id", "rtable_id", "label"})
    exclusions = source_exclusions()
    rows = list(screen(exclusions, listings, pairs))
    if {row["pair_id"] for row in rows if row["status"] == "excluded_prior_identity"} != set(REVIEWED_OVERLAPS):
        raise ValueError("The saved product-level exclusions differ from the reviewed overlap list.")
    summary = {label: dict(Counter(row["status"] for row in rows if row["label"] == label))
               for label in ("1", "0")}
    manifest = {
        "dataset": benchmark["dataset"], "split": SPLIT, "seed": SEED,
        "ordering": "Read test.csv in source order, then shuffle each label separately with random.Random(seed). "
                    "Retain that rank after flagging or excluding earlier examples.",
        "python_version": sys.version.split()[0],
        "benchmark_input_sha256": {name: metadata["sha256"] for name, metadata in benchmark["files"].items()},
        "prior_roster_sha256": {
            phase: hashlib.sha256((DATA / phase / "pairs.csv").read_bytes()).hexdigest()
            for phase in ("practice", "heldout")
        },
        "excluded_listing_ids": len({(row["side"], row["listing_id"]) for row in exclusions}),
        "counts_by_label": summary, "roster_pairs": 0, "model_calls": 0,
    }
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / "screening.csv", SCREENING_FIELDS, rows)
    write_csv(output / "exclusions.csv", ("side", "listing_id", "source", "reference"), exclusions)
    write_csv(output / "pairs.csv", ROSTER_FIELDS, [])
    with (output / "screening_manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATA / "followup")
    args = parser.parse_args()
    try:
        initialize(args.output)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up screening setup failed: {exc}\n")


if __name__ == "__main__":
    main()
