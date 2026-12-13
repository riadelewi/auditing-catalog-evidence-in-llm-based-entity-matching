"""Validate, run, resume, and export the frozen held-out experiment."""

import argparse
from collections import Counter
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
import re
import sqlite3

from scripts.practice_pilot import DATA, ROOT, PASSES, initialize, run_pass, export, save, write_csv
from scripts.prepare_benchmark import read_rows
from scripts.preview_prompts import INSTRUCTIONS, LISTING_FIELDS, build_variants, load_practice_inputs


HANDOFF = ROOT / "docs/heldout-run"
DATABASE = ROOT / "runs/heldout/evaluation.sqlite3"
OUTPUT = ROOT / "results/heldout"
CONDITIONS = {
    "records_only": None,
    "catalog_number_hidden": "catalog_number_hidden",
    "verified_catalog": "verified_catalog",
    "edited_catalog": "edited_catalog",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def input_hashes():
    benchmark = read_json(DATA / "benchmark_manifest.json")
    expected = {f"raw/{name}": entry["sha256"] for name, entry in benchmark["files"].items()}
    protocol = (ROOT / "protocol.md").read_text(encoding="utf-8")
    for filename in ("pairs.csv", "evidence.jsonl"):
        path = f"heldout/{filename}"
        expected[path], = re.findall(rf"\(data/{re.escape(path)}\) \| `([a-f0-9]{{64}})`", protocol)
    for path, digest in expected.items():
        require(sha256((DATA / path).read_bytes()).hexdigest() == digest, f"Checksum mismatch for {path}")
    return expected


def verify_passages(pair_id, evidence):
    verified = evidence["verified_catalog"]
    number = evidence["identifier"]
    replacement = evidence["replacement_identifier"]
    require(all(evidence["source"].get(key) for key in ("publisher", "url", "locator")),
            f"{pair_id} is missing source provenance")
    require(verified.count(number) == 1 and verified.replace(number, "[hidden]") == evidence["catalog_number_hidden"],
            f"{pair_id} catalog mask differs beyond the identifier")
    require(bool(evidence["replacement_locator_or_unavailability"]), f"{pair_id} lacks an edit note")
    edited = evidence["edited_catalog"]
    if edited is None:
        require(not replacement, f"{pair_id} has an unused replacement")
    else:
        require(replacement and number != replacement and verified.replace(number, replacement) == edited,
                f"{pair_id} edit differs beyond the documented replacement")


def verify_prompt(question, pair, listings, evidence, condition, state):
    # Build a whitelist of permitted text directly from the frozen inputs.
    expected = [INSTRUCTIONS]
    for side, source, id_key in (("left", "A", "left_id"), ("right", "B", "right_id")):
        listing = listings[side][pair[id_key]]
        fields = dict(listing)
        if state == "hidden" and pair["anchor_side"] == side:
            fields["modelno"] = "[hidden]"
        expected.append("\n".join([f"Listing {source} [{source}]"] +
                                  [f"{label}: {fields[key]}" for key, label in LISTING_FIELDS]))
    sources = ["A", "B"]
    if condition != "records_only":
        expected.append("Catalog excerpt [C]\n" + evidence[CONDITIONS[condition]])
        sources.append("C")
    require(question["messages"] == [{"role": "user", "content": "\n\n".join(expected)}] and
            question["visible_source_ids"] == sources,
            f"Unexpected prompt content or source IDs for {pair['pair_id']} {condition} {state}")


def prepare():
    reference = read_json(ROOT / "results/practice-pilot/run_manifest.json")
    reference["input_sha256"] = input_hashes()
    pairs, evidence, listings = load_practice_inputs(DATA, "heldout")
    test = read_rows(DATA / "raw/test.csv", {"ltable_id", "rtable_id", "label"})
    practice = read_rows(DATA / "practice/pairs.csv", {"left_id", "right_id"})
    practice_keys = {(p["left_id"], p["right_id"]) for p in practice}
    require(Counter(p["label"] for p in pairs.values()) == {"0": 10, "1": 10},
            "Expected ten matches and ten non-matches")
    scheduled, unavailable = [], []
    for pair_id, pair in pairs.items():
        left, right = pair["left_id"], pair["right_id"]
        source = test[int(pair["test_csv_line"]) - 2]
        require(pair["split"] == "test" and pair_id == f"test:{left}:{right}" and
                (left, right, pair["label"]) == (source["ltable_id"], source["rtable_id"], source["label"]) and
                (left, right) not in practice_keys, f"{pair_id} fails the split or label check")
        excerpt = evidence[pair_id]
        verify_passages(pair_id, excerpt)
        label = {"1": "Match", "0": "Non-match"}[pair["label"]]
        variants = list(build_variants(pair, excerpt, listings["left"][left], listings["right"][right]))
        expected = [(condition, state) for condition in CONDITIONS for state in ("visible", "hidden")
                    if condition != "edited_catalog" or excerpt["edited_catalog"] is not None]
        require([(q["catalog_condition"], q["listing_field_state"]) for q in variants] == expected,
                f"{pair_id} has an unexpected variant schedule")
        for question, (condition, state) in zip(variants, expected):
            verify_prompt(question, pair, listings, excerpt, condition, state)
            scheduled.append((pair_id, label, condition, state, question, "pending"))
        if excerpt["edited_catalog"] is None:
            unavailable.extend((pair_id, label, "edited_catalog", state, None, "unavailable")
                               for state in ("visible", "hidden"))
    require((len(scheduled), len(unavailable)) == (138, 22), "Unexpected held-out call or skip count")
    return reference, scheduled + unavailable


def planned_artifacts(reference, plan):
    manifest = {key: reference[key] for key in ("model", "ollama_version", "settings", "input_sha256")}
    manifest.update({
        "status": "validated_offline",
        "passes": list(PASSES),
        "planned_calls_per_pass": 138,
        "unavailable_per_pass": 22,
        "plan_sha256": sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest(),
    })
    rows = [
        {"pass": pass_no, "number": number, "pair_id": pair, "condition": condition,
         "field_state": state, "status": "scheduled" if question else status,
         "source_ids": "|".join(question["visible_source_ids"]) if question else "",
         "prompt_sha256": sha256(question["messages"][0]["content"].encode()).hexdigest() if question else ""}
        for pass_no in PASSES
        for number, (pair, _, condition, state, question, status) in enumerate(plan, 1)
    ]
    return manifest, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "run", "export"))
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--pass-number", type=int, choices=PASSES)
    args = parser.parse_args()
    try:
        reference, plan = prepare()
        manifest, rows = planned_artifacts(reference, plan)
        require(manifest == read_json(HANDOFF / "plan_manifest.json"), "Plan differs from the frozen manifest")
        saved = read_rows(HANDOFF / "schedule.csv", set(rows[0]))
        require(saved == [{key: str(value) for key, value in row.items()} for row in rows],
                "Schedule differs from the frozen CSV")
        if args.action == "check":
            print("Validated offline. Each pass schedules 138 requests and skips 22 unavailable variants.")
            return
        DATABASE.parent.mkdir(parents=True, exist_ok=True)
        with DATABASE.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX | LOCK_NB)
            mode = "ro" if args.action == "export" else "rwc"
            with sqlite3.connect(DATABASE.resolve().as_uri() + f"?mode={mode}", uri=True) as db:
                db.row_factory = sqlite3.Row
                if args.action == "run":
                    db.execute("PRAGMA foreign_keys = ON")
                    initialize(db, reference, plan, args.port)
                    for number in (args.pass_number,) if args.pass_number else PASSES:
                        run_pass(db, args.port, number, reference["settings"])
                else:
                    export(db, OUTPUT)
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Held-out runner failed: {exc}\n")


if __name__ == "__main__":
    main()
