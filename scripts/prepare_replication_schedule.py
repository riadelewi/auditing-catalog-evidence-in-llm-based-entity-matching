"""Build and dry-run the replication request schedule entirely offline."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from random import Random

from scripts.prepare_benchmark import DATA
from scripts.prepare_followup_evidence import digest, load_index
from scripts.prepare_followup_schedule import COLUMNS, SETTINGS, require
from scripts.prepare_followup_masks import normalize
from scripts.prepare_replication import OUT, build as rebuild_replication
from scripts.preview_followup_prompts import CATALOG_HEADER, CONDITIONS, checked_instructions
from scripts.preview_prompts import HIDDEN, LISTING_FIELDS, format_listing


HANDOFF = DATA.parent / "docs" / "replication-run"
SCHEDULE = HANDOFF / "schedule.csv"
VALIDATION = HANDOFF / "dry_run_validation.json"
ANALYSIS = DATA.parent / "docs" / "replication-plan.md"
SCHEDULE_ID = "uniform-mask-replication-01"
PASS_SEEDS = {1: 641501, 2: 641502}
PAIRS_PER_CLASS = 105


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load_inputs():
    for name, contents in rebuild_replication().items():
        require((OUT / name).read_bytes() == contents.encode("utf-8"), f"Stale replication file: {name}")
    with (OUT / "pairs.csv").open(encoding="utf-8", newline="") as file:
        roster = {row["pair_id"]: row for row in csv.DictReader(file)}
    with (OUT / "sources.csv").open(encoding="utf-8", newline="") as file:
        sources = {row["screening_id"]: row for row in csv.DictReader(file)}
    inputs = load_index(OUT / "inputs.jsonl", "pair_id")
    require(inputs.keys() == roster.keys(), "Roster and masked inputs differ")
    require(Counter(row["label"] for row in roster.values()) == {"0": PAIRS_PER_CLASS, "1": PAIRS_PER_CLASS},
            "Replication classes are unbalanced")
    return roster, sources, inputs


def render_evidence_body(item, condition):
    listings = "\n\n".join(format_listing(letter, item[side], None)
                            for letter, side in (("A", "left"), ("B", "right")))
    if condition == "listings_only":
        return listings, ["A", "B"]
    return listings + "\n\n" + CATALOG_HEADER + item[condition], ["A", "B", "C"]


def render_payloads():
    roster, sources, inputs = load_inputs()
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    instructions = checked_instructions()
    require(set(instructions) == settings["prompts"].keys(), "Unexpected replication prompts")
    require(settings["model"]["tag"] == settings["request_settings"]["model"], "Model tag mismatch")
    for name, instruction in instructions.items():
        spec = settings["prompts"][name]
        require(spec["role"] == "user" and spec["instruction"] == instruction and
                spec["sha256"] == sha256(instruction.encode("utf-8")).hexdigest(), f"Prompt changed: {name}")

    variants = {}
    for pair_id, item in inputs.items():
        pair = roster[pair_id]
        fields = {field for field, _ in LISTING_FIELDS}
        require(item.keys() == {"pair_id", "left", "right", "catalog_brief", "catalog_fuller"},
                f"Unexpected input keys in {pair_id}")
        for side in ("left", "right"):
            require(item[side].keys() == fields and item[side]["modelno"] == HIDDEN and
                    sum(value.count(HIDDEN) for value in item[side].values()) == 1,
                    f"Unexpected listing mask in {pair_id} / {side}")
        source = sources[pair["screening_id"]]
        brief = f"Product: {source['product']}\nModel number: {HIDDEN}"
        require(item["catalog_brief"] == brief and
                item["catalog_fuller"] == brief + "\nSpecifications: " + source["detail"],
                f"Catalog variants differ from the frozen source record in {pair_id}")
        aliases = {normalize(alias) for side in ("left", "right")
                   for alias in source[side + "_aliases"].split("|")}
        for condition in CONDITIONS:
            body, visible = render_evidence_body(item, condition)
            normalized_body = normalize(body)
            require(not any(alias in normalized_body for alias in aliases),
                    f"A masked identifier survived in {pair_id} / {condition}")
            require(visible == settings["visible_source_ids_by_condition"][condition],
                    f"Incorrect visible source IDs in {condition}")
            for name, instruction in instructions.items():
                content = instruction + "\n\n" + body
                payload = {**settings["request_settings"], "messages": [{"role": "user", "content": content}]}
                variants[pair_id, condition, name] = (payload, visible)
    return roster, settings, variants


def build_schedule(variants, roster):
    rows = []
    for pass_number, seed in PASS_SEEDS.items():
        keys = list(variants)
        Random(seed).shuffle(keys)
        for number, key in enumerate(keys, 1):
            pair_id, condition, name = key
            payload, source_ids = variants[key]
            content = payload["messages"][0]["content"]
            rows.append({
                "schedule_id": SCHEDULE_ID, "pass": pass_number, "number": number,
                "request_id": f"{SCHEDULE_ID}:p{pass_number}:q{number:04d}",
                "pair_id": pair_id, "screening_id": roster[pair_id]["screening_id"],
                "prompt_variant": name, "condition": condition, "source_ids": "|".join(source_ids),
                "prompt_sha256": sha256(content.encode("utf-8")).hexdigest(),
            })
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def dry_run(schedule, roster, settings, variants):
    rows = list(csv.DictReader(StringIO(schedule)))
    require(len(rows) == len({row["request_id"] for row in rows}) == 2520, "Invalid request count or IDs")
    expected = set(product(roster, CONDITIONS, settings["prompts"]))
    orders, hashes_by_pass, cells = {}, {}, Counter()
    request_hashes = sha256()
    for pass_number in PASS_SEEDS:
        selected = [row for row in rows if row["pass"] == str(pass_number)]
        require([int(row["number"]) for row in selected] == list(range(1, 1261)),
                f"Invalid request numbering in pass {pass_number}")
        keys = [(row["pair_id"], row["condition"], row["prompt_variant"]) for row in selected]
        require(set(keys) == expected and len(keys) == len(expected), f"Coverage differs in pass {pass_number}")
        orders[pass_number] = keys
        hashes_by_pass[pass_number] = {}
        for row, key in zip(selected, keys, strict=True):
            pair = roster[row["pair_id"]]
            payload, visible = variants[key]
            content = payload["messages"][0]["content"]
            require(row["screening_id"] == pair["screening_id"] and row["source_ids"] == "|".join(visible)
                    and row["prompt_sha256"] == sha256(content.encode("utf-8")).hexdigest(),
                    f"Scheduled request differs from its frozen input: {row['request_id']}")
            wire = encode(payload)
            require(json.loads(wire) == payload, f"Payload failed JSON round trip: {row['request_id']}")
            payload_hash = sha256(wire).hexdigest()
            hashes_by_pass[pass_number][key] = payload_hash
            request_hashes.update(encode([row["request_id"], payload_hash]) + b"\n")
            cells[pass_number, row["prompt_variant"], row["condition"], pair["label"]] += 1
    require(orders[1] != orders[2], "Pass orders repeat")
    require(hashes_by_pass[1] == hashes_by_pass[2], "Repeat payloads differ")
    require(len(cells) == 24 and set(cells.values()) == {PAIRS_PER_CLASS}, "A schedule cell is unbalanced")
    return {
        "schedule_id": SCHEDULE_ID,
        "status": "validated_offline",
        "pairs": len(roster),
        "requests": len(rows),
        "requests_per_pass": {str(n): len(keys) for n, keys in orders.items()},
        "pass_seeds": PASS_SEEDS,
        "identical_payload_counterparts": len(expected),
        "model_calls": 0,
        "model": settings["model"],
        "schedule_sha256": sha256(schedule.encode("utf-8")).hexdigest(),
        "ordered_request_payload_hashes_sha256": request_hashes.hexdigest(),
        "input_sha256": {str(path.relative_to(DATA.parent)): digest(path)
                         for path in (SETTINGS, ANALYSIS, OUT / "audit.json", OUT / "pairs.csv", OUT / "inputs.jsonl")},
        "coverage": [
            {"pass": n, "prompt": p, "condition": c, "label": label, "requests": count}
            for (n, p, c, label), count in sorted(cells.items())
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "check"))
    args = parser.parse_args()
    try:
        roster, settings, variants = render_payloads()
        schedule = build_schedule(variants, roster)
        if args.action == "write":
            require(not SCHEDULE.exists() and not VALIDATION.exists(), "Schedule files already exist; use check")
            dry_run(schedule, roster, settings, variants)
            SCHEDULE.write_bytes(schedule.encode("utf-8"))
        require(SCHEDULE.read_bytes() == schedule.encode("utf-8"), "Saved schedule differs from the rebuild")
        report = dry_run(SCHEDULE.read_text(encoding="utf-8"), roster, settings, variants)
        report_bytes = json.dumps(report, indent=2).encode("utf-8") + b"\n"
        if args.action == "write":
            VALIDATION.write_bytes(report_bytes)
        require(VALIDATION.read_bytes() == report_bytes, "Saved dry-run report differs from the rebuild")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Replication dry run failed: {exc}\n")
    print(f"Validated {report['requests']} payloads and {report['identical_payload_counterparts']} "
          "identical pass counterparts. Model calls: 0.")


if __name__ == "__main__":
    main()
