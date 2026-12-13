"""Mask the designated identifier in the two displayed listings for each follow-up pair."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts.prepare_benchmark import DATA, read_rows
from scripts.prepare_followup_screening import SIDES
from scripts.preview_prompts import HIDDEN, LISTING_FIELDS, index_rows


FOLLOWUP = DATA / "followup"
DISPLAY_FIELDS = tuple(field for field, _ in LISTING_FIELDS)


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def mask_pattern(aliases):
    normalized = sorted({normalize(alias) for alias in aliases}, key=lambda token: (-len(token), token))
    if not normalized or not all(normalized):
        raise ValueError("Missing or empty identifier alias")
    # Permit case and spacing or punctuation differences. Keep whole-token bounds.
    separator = r"[\s./#_-]*"
    variants = [separator.join(re.escape(char) for char in identifier) for identifier in normalized]
    pattern = re.compile(r"(?<![a-z0-9])(?:" + "|".join(variants) + r")(?![a-z0-9])", re.IGNORECASE)
    return pattern, normalized


def mask_value(original, pattern):
    changes = []
    offset = 0
    for hit in pattern.finditer(original):
        start, end = hit.span()
        masked_start = start + offset
        changes.append({
            "original": hit.group(),
            "replacement": HIDDEN,
            "original_span": [start, end],
            "masked_span": [masked_start, masked_start + len(HIDDEN)],
        })
        offset += len(HIDDEN) - (end - start)
    masked = pattern.sub(HIDDEN, original)
    restored = masked
    for change in reversed(changes):
        start, end = change["masked_span"]
        if restored[start:end] != HIDDEN:
            raise ValueError("Recorded offset does not point to a mask")
        restored = restored[:start] + change["original"] + restored[end:]
    if restored != original:
        raise ValueError("Mask reconstruction did not recover the original field")
    return masked, changes


def build():
    review = json.loads((FOLLOWUP / "screening_review.json").read_text(encoding="utf-8"))
    manifest = json.loads((DATA / "benchmark_manifest.json").read_text(encoding="utf-8"))
    pair_path = FOLLOWUP / "pairs.csv"
    pair_hash = sha256(pair_path.read_bytes()).hexdigest()
    if pair_hash != review["sha256"]["pairs.csv"]:
        raise ValueError("Follow-up roster differs from the saved screening decision")
    pairs = read_rows(pair_path, {
        "pair_id", "screening_id", "anchor_identifier", "anchor_side", "mask_aliases", "listing_mask_strings",
        "masked_listing_fields", "left_id", "right_id", "label",
    })
    if len(pairs) != review["selected_pairs"]:
        raise ValueError("Unexpected follow-up roster size")
    listings, input_hashes = {}, {}
    for side, file in SIDES.items():
        path = DATA / "raw" / file
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != manifest["files"][file]["sha256"]:
            raise ValueError(f"Listing table checksum mismatch: {file}")
        input_hashes[file] = digest
        listings[side] = index_rows(read_rows(path, {"id", *DISPLAY_FIELDS}), "id", file)

    masked_rows, audit_rows = [], []
    totals = Counter()
    sides_by_label = {name: {"one_side": 0, "both_sides": 0} for name in ("match", "non_match")}
    for pair in pairs:
        expected = json.loads(pair["listing_mask_strings"])
        aliases = pair["mask_aliases"].split("|")
        if normalize(pair["anchor_identifier"]) not in {normalize(alias) for alias in aliases}:
            raise ValueError(f"{pair['pair_id']} is missing the exact anchor alias")
        pattern, normalized_aliases = mask_pattern(aliases)
        original_hits, masked_listings, entries = {}, {}, []
        for side in SIDES:
            original_listing = listings[side][pair[f"{side}_id"]]
            fields = {}
            for field in DISPLAY_FIELDS:
                original = original_listing[field]
                if HIDDEN in original:
                    raise ValueError(f"{pair['pair_id']} contains a literal mask before editing")
                masked, changes = mask_value(original, pattern)
                if any(alias in normalize(masked) for alias in normalized_aliases):
                    raise ValueError(f"{pair['pair_id']} retains a possible alias in {side}.{field}")
                fields[field] = masked
                if changes:
                    original_hits[f"{side}.{field}"] = [entry["original"] for entry in changes]
                    entries.append({"side": side, "field": field, "replacements": changes})
                    totals[field] += len(changes)
            if not any(char.isalpha() for char in fields["title"].replace(HIDDEN, "")):
                raise ValueError(f"{pair['pair_id']} no longer has a descriptive {side} title")
            masked_listings[side] = fields
        if original_hits != expected or list(original_hits) != pair["masked_listing_fields"].split("|"):
            raise ValueError(f"{pair['pair_id']} does not agree with the reviewed mask plan: {original_hits}")
        if not any(entry["side"] == pair["anchor_side"] for entry in entries):
            raise ValueError(f"{pair['pair_id']} has no mask on the anchor listing")
        label = {"1": "match", "0": "non_match"}[pair["label"]]
        both_sides_changed = len({entry["side"] for entry in entries}) == 2
        sides_by_label[label]["both_sides" if both_sides_changed else "one_side"] += 1
        masked_rows.append({"pair_id": pair["pair_id"], **masked_listings})
        audit_rows.append({
            "pair_id": pair["pair_id"], "screening_id": pair["screening_id"],
            "anchor_identifier": pair["anchor_identifier"], "fields_changed": entries,
        })

    payloads = {
        "masked_listings.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in masked_rows),
        "listing_mask_audit.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in audit_rows),
    }
    fields_changed = sum(len(row["fields_changed"]) for row in audit_rows)
    both_sides = sum(len({entry["side"] for entry in row["fields_changed"]}) == 2 for row in audit_rows)
    summary = {
        "pairs": len(masked_rows),
        "listings_checked": len(masked_rows) * len(SIDES),
        "displayed_fields_checked": len(masked_rows) * len(SIDES) * len(DISPLAY_FIELDS),
        "fields_changed": fields_changed,
        "occurrences_masked": sum(totals.values()),
        "occurrences_by_field": dict(totals),
        "pairs_changed_on_both_sides": both_sides,
        "pairs_changed_on_one_side": len(masked_rows) - both_sides,
        "sides_changed_by_label": sides_by_label,
        "remaining_designated_aliases": 0,
        "roster_sha256": pair_hash,
        "listing_table_sha256": input_hashes,
        "output_sha256": {name: sha256(content.encode("utf-8")).hexdigest() for name, content in payloads.items()},
    }
    payloads["listing_mask_summary.json"] = json.dumps(summary, indent=2) + "\n"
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
        parser.exit(1, f"Follow-up masking failed: {exc}\n")
    print(f"Validated {summary['pairs']} pairs. Masked {summary['occurrences_masked']} occurrences "
          f"in {summary['fields_changed']} fields.")


if __name__ == "__main__":
    main()
