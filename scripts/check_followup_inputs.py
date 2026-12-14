"""Audit the exact stored follow-up requests offline before model execution."""

import argparse
from collections import Counter
from contextlib import closing
from fcntl import LOCK_NB, LOCK_SH, flock
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from scripts.followup_runner import DATABASE, RUN_ID, build_request_payload, check_storage, load_storage_plan
from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_evidence import load_index
from scripts.prepare_followup_masks import FOLLOWUP, mask_pattern, normalize
from scripts.prepare_followup_schedule import HANDOFF, SETTINGS, require
from scripts.preview_followup_prompts import ADDITION, CONDITIONS, MARKER
from scripts.preview_prompts import HIDDEN, LISTING_FIELDS


REPORT = HANDOFF / "request_input_validation.json"
CATALOG_HEADER = "\n\nCatalog excerpt [C]\n"


def payload_hash(payload):
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def review_stored_inputs(db, manifest, requests):
    check_storage(db, manifest, requests)
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    masked = load_index(FOLLOWUP / "masked_listings.jsonl", "pair_id")
    evidence = load_index(FOLLOWUP / "evidence.jsonl", "pair_id")
    pairs = read_rows(FOLLOWUP / "pairs.csv", {"pair_id", "mask_aliases"})
    aliases_by_pair = {pair["pair_id"]: mask_pattern(pair["mask_aliases"].split("|"))[1] for pair in pairs}
    approved = settings["prompts"]["approved"]["instruction"]
    part_number = settings["prompts"]["part_number_first"]["instruction"]
    require(approved.count(MARKER) == 1 and
            part_number == approved.replace(MARKER, ADDITION + " " + MARKER, 1),
            "The prompt instructions differ beyond the approved part-number addition")

    rows = {}
    hashes_by_request = {}
    for row in db.execute("SELECT * FROM questions ORDER BY pass, number"):
        pair_id, condition, prompt = (row[key] for key in ("pair_id", "condition", "prompt_variant"))
        request_id = row["request_id"]
        payload = build_request_payload(row, manifest["settings"])
        instruction = settings["prompts"][prompt]
        listing_blocks = []
        for source_id, side in (("A", "left"), ("B", "right")):
            listing = masked[pair_id][side]
            lines = [f"Listing {source_id} [{source_id}]"]
            lines.extend(f"{label}: {listing[field]}" for field, label in LISTING_FIELDS)
            listing_blocks.append("\n".join(lines))
        body = "\n\n".join(listing_blocks)
        catalog = evidence[pair_id].get(condition)
        full_body = body if catalog is None else body + CATALOG_HEADER + catalog
        expected = {
            **settings["request_settings"],
            "messages": [{"role": instruction["role"], "content": instruction["instruction"] + "\n\n" + full_body}],
        }
        # Compare the entire outgoing body with an allowlist built from the frozen inputs.
        require(payload == expected, f"{request_id} contains unexpected model-facing content or options")
        require(not any(alias in normalize(full_body) for alias in aliases_by_pair[pair_id]),
                f"{request_id} contains a designated model-number alias")
        sources = ["A", "B"] if catalog is None else ["A", "B", "C"]
        visible = json.loads(row["question"])["visible_source_ids"]
        require(visible == sources == settings["visible_source_ids_by_condition"][condition] and
                row["visible_source_ids"] == "|".join(sources), f"{request_id} has inconsistent visible source IDs")
        message, = payload["messages"]
        content = message["content"]
        require(row["prompt_sha256"] == sha256(content.encode("utf-8")).hexdigest(),
                f"{request_id} has a prompt checksum mismatch")
        key = (row["pass"], pair_id, prompt, condition)
        require(key not in rows, f"{request_id} repeats an existing variant in the same pass")
        rows[key] = (row["prompt_sha256"], content, full_body)
        hashes_by_request[request_id] = payload_hash(payload)

    prompt_comparisons = evidence_groups = repeat_comparisons = 0
    for pair in pairs:
        pair_id = pair["pair_id"]
        for number in manifest["passes"]:
            for condition in CONDITIONS:
                left = rows[number, pair_id, "approved", condition]
                right = rows[number, pair_id, "part_number_first", condition]
                require(left[2] == right[2], f"{pair_id} {condition} changes evidence between prompts")
                prompt_comparisons += 1
            for name in settings["prompts"]:
                alone, brief, fuller = [rows[number, pair_id, name, condition][2] for condition in CONDITIONS]
                require(brief.startswith(alone + CATALOG_HEADER) and
                        fuller.startswith(brief + "\nSpecifications: ") and
                        fuller.count(HIDDEN) == brief.count(HIDDEN) == alone.count(HIDDEN) + 1,
                        f"{pair_id} {name} differs outside the planned catalog changes")
                evidence_groups += 1
        for name in settings["prompts"]:
            for condition in CONDITIONS:
                require(rows[1, pair_id, name, condition] == rows[2, pair_id, name, condition],
                        f"{pair_id} {name} {condition} has different prompt text or hash across passes")
                repeat_comparisons += 1

    return {
        "run_id": manifest["run_id"],
        "schedule_id": manifest["schedule_id"],
        "schedule_sha256": manifest["schedule_sha256"],
        "request_inputs_checked": len(rows),
        "requests_per_pass": dict(sorted(Counter(key[0] for key in rows).items())),
        "prompt_wording_comparisons": prompt_comparisons,
        "three_condition_comparisons": evidence_groups,
        "identical_pass_counterparts": repeat_comparisons,
        "benchmark_labels_or_provenance_in_model_inputs": 0,
        "requests_with_unmasked_designated_aliases": 0,
        "existing_attempts": db.execute("SELECT count(*) FROM attempts").fetchone()[0],
        "model_calls_during_check": 0,
        "request_payloads_sha256": payload_hash(hashes_by_request),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("review", "check"))
    parser.add_argument("--database", type=Path, default=DATABASE)
    args = parser.parse_args()
    try:
        manifest, requests = load_storage_plan(RUN_ID)
        with args.database.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_SH | LOCK_NB)
            with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                db.row_factory = sqlite3.Row
                report = review_stored_inputs(db, manifest, requests)
        contents = json.dumps(report, indent=2) + "\n"
        if args.action == "review":
            REPORT.write_bytes(contents.encode("utf-8"))
        else:
            require(REPORT.read_bytes() == contents.encode("utf-8"), "Saved input validation differs from the rebuild")
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Follow-up input validation failed: {exc}\n")
    print(f"Verified {report['request_inputs_checked']} stored inputs and "
          f"{report['identical_pass_counterparts']} exact repeats. No model calls.")


if __name__ == "__main__":
    main()
