"""Build and preview the practice prompts without making model calls."""

import argparse
import json

from scripts.prepare_benchmark import DATA, read_rows


INSTRUCTIONS = (
    "Decide whether Listing A and Listing B refer to the same exact product version. "
    "Compare the evidence shown in the listings and use the catalog excerpt if one is provided. "
    "An omitted or hidden field means that value is unavailable. "
    "Return only a JSON object with two keys. Set `verdict` to `Match` or `Non-match`. "
    "Set `source_ids` to the IDs of the displayed sources you relied on, "
    "or an empty list if you relied on none."
)
HIDDEN = "[hidden]"
LISTING_FIELDS = (
    ("title", "Title"),
    ("category", "Category"),
    ("brand", "Brand"),
    ("modelno", "Model number"),
    ("price", "Price"),
)
CATALOG_CONDITIONS = (
    ("records_only", None),
    ("catalog_number_hidden", "catalog_number_hidden"),
    ("verified_catalog", "verified_catalog"),
    ("edited_catalog", "edited_catalog"),
)
PAIR_COLUMNS = {
    "pair_id", "left_id", "right_id", "anchor_side", "anchor_field",
    "anchor_identifier", "edited_available",
}


def index_rows(rows, key, filename):
    indexed = {}
    for row in rows:
        value = row.get(key)
        if not value or value in indexed:
            raise ValueError(f"{filename} contains an empty or duplicate {key}.")
        indexed[value] = row
    return indexed


def load_practice_inputs(data_dir, split="practice"):
    folder = data_dir / split
    pairs = index_rows(read_rows(folder / "pairs.csv", PAIR_COLUMNS), "pair_id", "pairs.csv")
    with (folder / "evidence.jsonl").open(encoding="utf-8") as source:
        evidence = index_rows(map(json.loads, source), "pair_id", "evidence.jsonl")
    if pairs.keys() != evidence.keys():
        raise ValueError("Pair IDs and catalog evidence IDs differ.")

    columns = {"id"} | {field for field, _ in LISTING_FIELDS}
    listings = {}
    for side, filename in (("left", "tableA.csv"), ("right", "tableB.csv")):
        rows = read_rows(data_dir / "raw" / filename, columns)
        listings[side] = index_rows(rows, "id", filename)
    return pairs, evidence, listings


def format_listing(source_id, listing, hidden_field):
    lines = [f"Listing {source_id} [{source_id}]"]
    for field, label in LISTING_FIELDS:
        value = HIDDEN if field == hidden_field else listing[field]
        lines.append(f"{label}: {value}")
    return "\n".join(lines)


def build_variants(pair, evidence, left, right):
    pair_id = pair["pair_id"]
    anchor_side = pair["anchor_side"]
    anchor_field = pair["anchor_field"]
    listings = {"left": left, "right": right}
    if anchor_side not in listings or anchor_field != "modelno":
        raise ValueError(f"{pair_id} has an invalid field to hide.")
    anchor_value = listings[anchor_side][anchor_field]
    if not anchor_value or anchor_value != pair["anchor_identifier"]:
        raise ValueError(f"{pair_id} has a listing number that differs from the saved anchor.")
    if pair["edited_available"] not in {"true", "false"}:
        raise ValueError(f"{pair_id} has invalid edited availability.")

    for condition, passage_key in CATALOG_CONDITIONS:
        passage = evidence[passage_key] if passage_key else None
        if condition == "edited_catalog":
            if passage is None and pair["edited_available"] == "false":
                continue
            if pair["edited_available"] == "false":
                raise ValueError(f"{pair_id} has an edited passage marked unavailable.")
        if passage_key and (not isinstance(passage, str) or not passage.strip()):
            raise ValueError(f"{pair_id} is missing the {condition} passage.")

        for field_state in ("visible", "hidden"):
            sections = [INSTRUCTIONS]
            for side, source_id in (("left", "A"), ("right", "B")):
                hidden_field = anchor_field if field_state == "hidden" and side == anchor_side else None
                sections.append(format_listing(source_id, listings[side], hidden_field))
            source_ids = ["A", "B"]
            if passage is not None:
                sections.append(f"Catalog excerpt [C]\n{passage}")
                source_ids.append("C")
            yield {
                "pair_id": pair_id,
                "catalog_condition": condition,
                "listing_field_state": field_state,
                "visible_source_ids": source_ids,
                "messages": [{"role": "user", "content": "\n\n".join(sections)}],
            }


def practice_variants(data_dir=DATA, pair_id=None):
    pairs, evidence, listings = load_practice_inputs(data_dir)
    if pair_id is not None and pair_id not in pairs:
        raise ValueError(f"Unknown practice pair {pair_id!r}.")
    selected = (pair_id,) if pair_id is not None else pairs
    for selected_id in selected:
        pair = pairs[selected_id]
        try:
            left = listings["left"][pair["left_id"]]
            right = listings["right"][pair["right_id"]]
        except KeyError as exc:
            raise ValueError(f"{selected_id} refers to a missing listing {exc}.") from exc
        yield from build_variants(pair, evidence[selected_id], left, right)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", help="Full practice pair ID, such as valid:838:715")
    args = parser.parse_args()
    try:
        variants = list(practice_variants(pair_id=args.pair))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Prompt preview failed: {exc}\n")
    for variant in variants:
        print(json.dumps(variant, ensure_ascii=False))


if __name__ == "__main__":
    main()
