"""Create and verify the two-pass follow-up schedule offline."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
from itertools import product
import json

from scripts.freeze_followup_inputs import FOLLOWUP, MANIFEST, ROOT, verify_frozen_inputs
from scripts.prepare_benchmark import read_rows


HANDOFF = ROOT / "docs/followup-run"
SETTINGS = HANDOFF / "settings.json"
SCHEDULE = HANDOFF / "schedule.csv"
PLAN_MANIFEST = HANDOFF / "plan_manifest.json"
SCHEDULE_ID = "followup-01"
LISTING_START = "\n\nListing A [A]\n"
COLUMNS = (
    "schedule_id", "pass", "number", "request_id", "pair_id", "screening_id",
    "prompt_variant", "condition", "source_ids", "prompt_sha256",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build_schedule():
    frozen = verify_frozen_inputs()
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    freeze_hash = sha256(MANIFEST.read_bytes()).hexdigest()
    require(settings["frozen_inputs_manifest_sha256"] == freeze_hash,
            "Runner settings refer to a different input freeze")
    prompt_names = frozen["prompt_variants"]
    conditions = frozen["conditions"]
    require(set(settings["prompts"]) == set(prompt_names), "Runner prompt keys differ from the input freeze")
    require(set(settings["visible_source_ids_by_condition"]) == set(conditions),
            "Runner evidence conditions differ from the input freeze")
    for name in prompt_names:
        prompt = settings["prompts"][name]
        require(sha256(prompt["instruction"].encode("utf-8")).hexdigest() ==
                prompt["sha256"] == frozen["instruction_sha256"][name],
                f"{name} instruction differs from the input freeze")

    roster = read_rows(FOLLOWUP / "pairs.csv", {"pair_id", "screening_id", "selection_order"})
    require(len(roster) == frozen["pairs"] and len({row["pair_id"] for row in roster}) == len(roster),
            "Saved roster count or pair uniqueness differs from the input freeze")
    require([int(row["selection_order"]) for row in roster] == list(range(1, len(roster) + 1)),
            "Roster order is inconsistent")
    with (FOLLOWUP / "prompt_preview.jsonl").open(encoding="utf-8") as handle:
        previews = [json.loads(line) for line in handle]
    expected = list(product((row["pair_id"] for row in roster), conditions, prompt_names))
    require([(row["pair_id"], row["condition"], row["prompt_variant"]) for row in previews] == expected,
            "Prompt previews do not have exactly one variant per pair, condition and prompt in the frozen order")
    require(len(previews) == frozen["reviewed_prompt_previews"], "Unexpected prompt preview count")
    screening_ids = {row["pair_id"]: row["screening_id"] for row in roster}
    pass_template = []
    for number, row in enumerate(previews, start=1):
        pair, condition, name = row["pair_id"], row["condition"], row["prompt_variant"]
        key = f"{pair} / {condition} / {name}"
        prompt = settings["prompts"][name]
        message, = row["messages"]
        require(message["role"] == prompt["role"] and
                message["content"].startswith(prompt["instruction"] + LISTING_START),
                f"{key} disagrees with the saved instruction")
        prompt_hash = sha256(message["content"].encode("utf-8")).hexdigest()
        require(prompt_hash == row["prompt_sha256"], f"{key} preview hash mismatch")
        source_ids = settings["visible_source_ids_by_condition"][condition]
        require(row["visible_source_ids"] == source_ids, f"{key} preview source IDs differ from the settings")
        pass_template.append({
            "number": number, "pair_id": pair, "screening_id": screening_ids[pair],
            "prompt_variant": name, "condition": condition, "source_ids": "|".join(source_ids),
            "prompt_sha256": prompt_hash,
        })

    require(frozen["planned_passes"] == 2, "The follow-up expects two passes")
    passes = (1, 2)
    rows = [
        {"schedule_id": SCHEDULE_ID, "pass": pass_no,
         "request_id": f"{SCHEDULE_ID}:p{pass_no}:q{row['number']:03d}", **row}
        for pass_no in passes for row in pass_template
    ]
    require(len({row["request_id"] for row in rows}) == len(rows) == frozen["planned_calls_before_retries"],
            "Request IDs are duplicated or the total disagrees with the input freeze")
    csv_output = StringIO(newline="")
    writer = csv.DictWriter(csv_output, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    schedule_csv = csv_output.getvalue()
    manifest = {
        "schema_version": 1,
        "schedule_id": SCHEDULE_ID,
        "status": "validated_offline",
        "order": "Roster acceptance order, then evidence condition, then prompt variant. Repeat the order in both passes.",
        "pairs": len(roster),
        "passes": list(passes),
        "evidence_conditions": conditions,
        "prompt_variants": prompt_names,
        "planned_requests_per_pair_per_pass": len(conditions) * len(prompt_names),
        "planned_requests_per_pass": len(pass_template),
        "total_planned_requests_before_retries": len(rows),
        "model_calls_during_schedule_validation": 0,
        "input_sha256": {
            str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest()
            for path in (MANIFEST, SETTINGS, FOLLOWUP / "prompt_preview.jsonl")
        },
        "schedule_sha256": sha256(schedule_csv.encode("utf-8")).hexdigest(),
    }
    return schedule_csv, manifest


def check_saved_schedule():
    schedule, manifest = build_schedule()
    require(SCHEDULE.read_bytes() == schedule.encode("utf-8"), "Saved schedule CSV differs from the rebuilt schedule")
    require(json.loads(PLAN_MANIFEST.read_text(encoding="utf-8")) == manifest,
            "Saved schedule manifest differs from the rebuilt manifest")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "check"))
    args = parser.parse_args()
    try:
        if args.action == "write":
            require(not SCHEDULE.exists() and not PLAN_MANIFEST.exists(), "A saved plan already exists; use check")
            schedule, manifest = build_schedule()
            SCHEDULE.write_bytes(schedule.encode("utf-8"))
            PLAN_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        manifest = check_saved_schedule()
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up schedule failed: {exc}\n")
    print(f"Verified {manifest['total_planned_requests_before_retries']} planned requests, "
          f"{manifest['planned_requests_per_pass']} per pass. No model calls.")


if __name__ == "__main__":
    main()
