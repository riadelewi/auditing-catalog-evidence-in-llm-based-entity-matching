"""Build separate, label-blind prompt inputs for the masking replication."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import re

from scripts.prepare_benchmark import DATA, read_rows
from scripts.prepare_followup_evidence import load_index
from scripts.prepare_followup_masks import FOLLOWUP, DISPLAY_FIELDS, SIDES, mask_pattern, normalize
from scripts.preview_prompts import HIDDEN, format_listing, index_rows

OUTPUT = DATA / "uniform_masks"


def redact(listing, codes):
    fields = {name: listing[name] for name in DISPLAY_FIELDS}
    fields["modelno"] = HIDDEN
    pattern = mask_pattern(codes)[0] if codes else None
    for name, value in fields.items():
        if name == "modelno":
            continue
        if pattern:
            value = pattern.sub(" ", value)
            value = re.sub(r"-(?=\s)", " ", value)
        # Strip orphan separators such as a dash after a removed retailer code.
        fields[name] = " ".join(value.split()).strip(" -/#_")
        if HIDDEN in fields[name]:
            raise ValueError("Unexpected placeholder outside the model field")
    if not any(c.isalpha() for c in fields["title"]):
        raise ValueError("Missing descriptive title")
    return fields


def build():
    manifest = json.loads((DATA / "benchmark_manifest.json").read_text())
    tables = {}
    for side, name in SIDES.items():
        path = DATA / "raw" / name
        if sha256(path.read_bytes()).hexdigest() != manifest["files"][name]["sha256"]:
            raise ValueError(f"Unexpected table version for {name}")
        tables[side] = index_rows(read_rows(path, {"id", *DISPLAY_FIELDS}), "id", name)
    rules = json.loads((OUTPUT / "listing_codes.json").read_text())
    roster = read_rows(FOLLOWUP / "pairs.csv", {"pair_id", "left_id", "right_id", "mask_aliases"})
    old = load_index(FOLLOWUP / "masked_listings.jsonl", "pair_id")
    catalog = load_index(FOLLOWUP / "evidence.jsonl", "pair_id")
    settings = json.loads((DATA.parent / "docs/followup-run/settings.json").read_text())
    listings, previews = [], []
    counts = Counter()
    signatures = set()
    for pair in roster:
        key = pair["pair_id"]
        cleaned = {}
        codes = set(pair["mask_aliases"].split("|"))
        for side in SIDES:
            listing_id = pair[f"{side}_id"]
            aliases = rules[side][listing_id]
            cleaned[side] = redact(tables[side][listing_id], aliases)
            codes.update(aliases)
        listings.append({"pair_id": key, **cleaned})
        text = "\n\n".join(format_listing(letter, cleaned[side], None)
                            for side, letter in (("left", "A"), ("right", "B")))
        signatures.add(tuple((side, name, value) for side in SIDES
                             for name, value in cleaned[side].items() if HIDDEN in value))
        for condition in ("listings_only", "catalog_brief", "catalog_fuller"):
            body = text
            if condition != "listings_only":
                body += "\n\nCatalog excerpt [C]\n" + catalog[key][condition]
            if any(normalize(code) in normalize(body) for code in codes):
                raise ValueError(f"Surviving identifier in {key} / {condition}")
            for prompt, config in settings["prompts"].items():
                content = config["instruction"] + "\n\n" + body
                previews.append({
                    "pair_id": key, "prompt_variant": prompt, "condition": condition,
                    "visible_source_ids": ["A", "B"] if condition == "listings_only" else ["A", "B", "C"],
                    "messages": [{"role": "user", "content": content}],
                    "prompt_sha256": sha256(content.encode()).hexdigest(),
                })
        # Only the diagnostic below sees the answer.
        for version, inputs in (("original", old[key]), ("uniform", cleaned)):
            both = all(any(HIDDEN in value for value in inputs[side].values()) for side in SIDES)
            counts[version] += both == (pair["label"] == "1")
    if len(signatures) != 1 or len(previews) != 120 or len({r["pair_id"] for r in listings}) != 20:
        raise ValueError("Unexpected mask pattern or pilot coverage")
    outputs = {}
    for name, rows in (("masked_listings.jsonl", listings), ("prompt_preview.jsonl", previews)):
        outputs[name] = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    summary = {"pairs": len(listings), "unique_listing_mask_patterns": len(signatures),
               "both_masked_rule_correct": dict(counts), "prompts": len(previews), "model_calls": 0,
               "sha256": {name: sha256(data.encode()).hexdigest() for name, data in outputs.items()}}
    outputs["audit.json"] = json.dumps(summary, indent=2) + "\n"
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, data in build().items():
        path = OUTPUT / name
        if args.check:
            if path.read_bytes() != data.encode():
                raise SystemExit(f"Stale output: {name}")
        else:
            path.write_text(data, encoding="utf-8")
