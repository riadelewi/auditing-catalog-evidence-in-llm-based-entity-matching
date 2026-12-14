"""Build brief and fuller catalog excerpts and the three follow-up evidence conditions."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_masks import DISPLAY_FIELDS, FOLLOWUP, SIDES, mask_pattern, normalize
from scripts.preview_prompts import HIDDEN, index_rows


def load_index(path, key):
    with path.open(encoding="utf-8") as handle:
        return index_rows((json.loads(line) for line in handle), key, path.name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build():
    pairs_path = FOLLOWUP / "pairs.csv"
    verification_path = FOLLOWUP / "source_verification.jsonl"
    content_path = FOLLOWUP / "excerpt_content.jsonl"
    listings_path = FOLLOWUP / "masked_listings.jsonl"
    mask_summary = json.loads((FOLLOWUP / "listing_mask_summary.json").read_text(encoding="utf-8"))
    if digest(listings_path) != mask_summary["output_sha256"][listings_path.name]:
        raise ValueError("The masked listings differ from the audited export")
    if digest(pairs_path) != mask_summary["roster_sha256"]:
        raise ValueError("The roster differs from the listing mask audit")
    pairs = read_rows(pairs_path, {"pair_id", "screening_id", "anchor_side", "anchor_identifier", "mask_aliases"})
    if len(pairs) != mask_summary["pairs"]:
        raise ValueError("The roster size differs from the listing mask audit")

    verified = load_index(verification_path, "screening_id")
    content = load_index(content_path, "screening_id")
    listings = load_index(listings_path, "pair_id")
    if verified.keys() != content.keys() or verified.keys() != {pair["screening_id"] for pair in pairs}:
        raise ValueError("The catalog records and authored excerpts do not cover the same roster")
    if listings.keys() != {pair["pair_id"] for pair in pairs}:
        raise ValueError("The saved listings and roster have different pair IDs")

    evidence_rows, condition_rows = [], []
    for pair in pairs:
        pair_id = pair["pair_id"]
        screening_id = pair["screening_id"]
        source = verified[screening_id]
        note = content[screening_id]
        if any(source[key] != pair[key] for key in ("pair_id", "anchor_side", "anchor_identifier")):
            raise ValueError(f"{screening_id} catalog provenance does not match the roster")
        product = note["product"]
        if not product.strip() or "\n" in product or HIDDEN in product:
            raise ValueError(f"{screening_id} must have a one-line product description")
        facts = source["verified_facts_for_fuller_excerpt"]
        details = note["details"]
        selected = [entry["fact_number"] for entry in details]
        if not selected or len(set(selected)) != len(selected) or any(n < 1 or n > len(facts) for n in selected):
            raise ValueError(f"{screening_id} has missing or invalid fact references")
        if any(not entry["text"].strip() or "\n" in entry["text"] or HIDDEN in entry["text"] for entry in details):
            raise ValueError(f"{screening_id} has invalid specification text")
        brief = f"Product: {product}\nModel number: {HIDDEN}"
        fuller = brief + "\nSpecifications: " + " ".join(entry["text"] for entry in details)
        _, aliases = mask_pattern(pair["mask_aliases"].split("|"))
        audit_texts = [brief, fuller]
        listing = listings[pair_id]
        if set(listing) != {"pair_id", *SIDES}:
            raise ValueError(f"{screening_id} has unexpected listing metadata")
        for side in SIDES:
            if set(listing[side]) != set(DISPLAY_FIELDS):
                raise ValueError(f"{screening_id} has unexpected listing fields")
            audit_texts.extend(listing[side].values())
        if any(alias in normalize(value) for value in audit_texts for alias in aliases):
            raise ValueError(f"{screening_id} contains a surviving target identifier")
        if any(re.search(r"https?://", excerpt) for excerpt in (brief, fuller)):
            raise ValueError(f"{screening_id} excerpt contains a provenance URL")

        evidence_rows.append({
            "pair_id": pair_id, "screening_id": screening_id, "catalog_brief": brief, "catalog_fuller": fuller,
            "source_url": source["source"]["url"], "brief_source_locator": source["source"]["identity_locator"],
            "added_details": [
                {**entry, "source_locator": facts[entry["fact_number"] - 1]["locator"]} for entry in details
            ],
        })
        for name, excerpt in (("listings_only", None), ("catalog_brief", brief), ("catalog_fuller", fuller)):
            condition_rows.append({
                "pair_id": pair_id, "condition": name,
                "listings": {side: listing[side] for side in SIDES}, "catalog_excerpt": excerpt,
            })

    payloads = {
        "evidence.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in evidence_rows),
        "evidence_conditions.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in condition_rows),
    }
    summary = {
        "pairs": len(evidence_rows),
        "conditions": dict(Counter(row["condition"] for row in condition_rows)),
        "added_details": sum(len(row["added_details"]) for row in evidence_rows),
        "input_sha256": {path.name: digest(path) for path in (pairs_path, verification_path, content_path, listings_path)},
        "output_sha256": {name: sha256(content.encode("utf-8")).hexdigest() for name, content in payloads.items()},
    }
    payloads["evidence_summary.json"] = json.dumps(summary, indent=2) + "\n"
    return payloads, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FOLLOWUP)
    parser.add_argument("--check", action="store_true", help="Compare rebuilt artifacts with the saved files")
    args = parser.parse_args()
    try:
        payloads, summary = build()
        if args.check:
            for name, content in payloads.items():
                if (args.output / name).read_bytes() != content.encode("utf-8"):
                    raise ValueError(f"Saved {name} differs from the rebuilt file")
        else:
            args.output.mkdir(parents=True, exist_ok=True)
            for name, content in payloads.items():
                (args.output / name).write_bytes(content.encode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up evidence setup failed: {exc}\n")
    print(f"Built {sum(summary['conditions'].values())} evidence inputs across {summary['pairs']} pairs "
          f"with {summary['added_details']} added facts.")


if __name__ == "__main__":
    main()
