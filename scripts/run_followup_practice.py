"""Exercise the follow-up runner on four saved practice pairs."""

import argparse
from collections import Counter
from contextlib import closing
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from scripts.followup_runner import execute_passes, export, initialize_storage, require
from scripts.prepare_benchmark import DATA, read_rows
from scripts.prepare_followup_masks import mask_pattern, normalize
from scripts.prepare_followup_schedule import ROOT, SETTINGS
from scripts.practice_missing_number import EXPECTED_MASKS, LISTING_ALIASES, PILOT_MANIFEST, SONY_SPECS_SOURCE
from scripts.preview_prompts import HIDDEN, LISTING_FIELDS, format_listing, load_practice_inputs


RUN_ID = "followup-practice-01"
LOCAL = ROOT / "runs/followup-practice"
DATABASE = LOCAL / "practice.sqlite3"
# Two previously discussed matches and the first two non-matches in the practice roster.
CASES = {
    "valid:838:715": ("Motorola cordless phone", "Cordless phone from the DECT 6.0 series."),
    "valid:1584:11475": ("Sony in-ear headphones", "The driver diameter is 13.5 mm. Rated sensitivity is 105 dB/mW."),
    "valid:2507:5037": ("Griffin FormFit protective case", "Fits the fourth-generation iPod touch. The case is black and clear."),
    "valid:2031:21740": ("Sony rewritable camcorder discs", "The pack contains three 8 cm DVD+RW discs with clear tabs."),
}


def prepare():
    config = json.loads(SETTINGS.read_text(encoding="utf-8"))
    reference = json.loads(PILOT_MANIFEST.read_text(encoding="utf-8"))
    for path, expected in reference["input_sha256"].items():
        require(sha256((DATA / path).read_bytes()).hexdigest() == expected, f"Practice input checksum mismatch for {path}")
    roster, sources, listings = load_practice_inputs(DATA)
    plan, practice_inputs = [], []
    for pair_id, (product, details) in CASES.items():
        pair = roster[pair_id]
        evidence = sources[pair_id]
        require(pair["split"] == "valid", f"{pair_id} is outside the practice split")
        pattern, aliases = mask_pattern((evidence["identifier"], *LISTING_ALIASES.get(pair_id, ())))
        blocks, mask_counts = [], {}
        for source_id, side in (("A", "left"), ("B", "right")):
            fields = listings[side][pair[side + "_id"]].copy()
            for field, _ in LISTING_FIELDS:
                fields[field], count = pattern.subn(HIDDEN, fields[field])
                if count:
                    mask_counts[f"{source_id}.{field}"] = count
            blocks.append(format_listing(source_id, fields, None))
        require(mask_counts == EXPECTED_MASKS[pair_id], f"{pair_id} differs from the reviewed practice masks")
        listings_text = "\n\n".join(blocks)
        brief = f"Product: {product}\nModel number: {HIDDEN}"
        fuller = brief + "\nSpecifications: " + details
        require(not any(alias in normalize(text) for alias in aliases for text in (listings_text, fuller)),
                f"{pair_id} exposes its target model number")
        practice_inputs.append({
            "pair_id": pair_id, "screening_id": pair["screening_id"], "catalog_brief": brief, "catalog_fuller": fuller,
            "source": SONY_SPECS_SOURCE if pair_id == "valid:1584:11475" else evidence["source"],
        })
        for condition, excerpt in (("listings_only", None), ("catalog_brief", brief), ("catalog_fuller", fuller)):
            body = listings_text if excerpt is None else listings_text + "\n\nCatalog excerpt [C]\n" + excerpt
            visible = config["visible_source_ids_by_condition"][condition]
            for name, prompt in config["prompts"].items():
                message = prompt["instruction"] + "\n\n" + body
                plan.append({
                    "run_id": RUN_ID, "schedule_id": RUN_ID, "number": len(plan) + 1, "pair_id": pair_id,
                    "screening_id": pair["screening_id"], "prompt_variant": name, "condition": condition,
                    "visible_source_ids": "|".join(visible), "prompt_sha256": sha256(message.encode("utf-8")).hexdigest(),
                    "known_answer": {"1": "Match", "0": "Non-match"}[pair["label"]],
                    "question": json.dumps({"messages": [{"role": prompt["role"], "content": message}],
                                            "visible_source_ids": visible}, ensure_ascii=False),
                })
    passes = [1, 2]
    requests = [{**row, "pass": number, "request_id": f"{RUN_ID}:p{number}:q{row['number']:03d}"}
                for number in passes for row in plan]
    manifest = {
        "database_schema_version": 1, "run_id": RUN_ID, "schedule_id": RUN_ID,
        "schedule_sha256": sha256(json.dumps(requests, sort_keys=True).encode("utf-8")).hexdigest(),
        "input_sha256": reference["input_sha256"], "model": config["model"], "settings": config["request_settings"],
        "request_timeout_seconds": config["request_timeout_seconds"], "passes": passes,
        "planned_requests_per_pass": len(plan), "planned_requests": len(requests), "split": "practice",
    }
    return manifest, requests, practice_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "run"))
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--output", type=Path, default=LOCAL / "exports")
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    try:
        manifest, requests, evidence = prepare()
        if args.action == "plan":
            print(f"Verified {len(requests)} requests across {len(evidence)} practice pairs.")
            return
        args.database.parent.mkdir(parents=True, exist_ok=True)
        with args.database.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX | LOCK_NB)
            with closing(sqlite3.connect(args.database)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys = ON")
                initialize_storage(db, manifest, requests)
                execute_passes(db, args.port, manifest, requests)
                export(db, args.output, manifest, requests)
        with (args.output / "practice_inputs.jsonl").open("w", encoding="utf-8") as handle:
            for row in evidence:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        counts = Counter(row["status"] for row in read_rows(args.output / "predictions.csv", {"status"}))
        print(f"Practice request statuses: {dict(counts)}")
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Follow-up practice failed: {exc}\n")


if __name__ == "__main__":
    main()
