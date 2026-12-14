"""Review the follow-up prompts offline without making model requests."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

from scripts.prepare_benchmark import DATA, read_rows
from scripts.prepare_followup_evidence import digest, load_index
from scripts.prepare_followup_masks import FOLLOWUP, SIDES, mask_pattern, normalize
from scripts.preview_prompts import HIDDEN, INSTRUCTIONS, format_listing
from scripts.practice_prompt_check import ADDITIONS


CONDITIONS = ("listings_only", "catalog_brief", "catalog_fuller")
MARKER = "An omitted or hidden field"
ADDITION = ADDITIONS["part-number"]
PRACTICE = DATA.parent / "results/practice-missing-number/follow-up"
PRACTICE_RECORDS = {
    "approved": PRACTICE / "valid-1584-11475.json",
    "part_number_first": PRACTICE / "sony-part-number-original.json",
}
CATALOG_HEADER = "Catalog excerpt [C]\n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_instructions():
    require(INSTRUCTIONS.count(MARKER) == 1, "Approved instruction has an unexpected insertion point")
    instructions = {
        "approved": INSTRUCTIONS,
        "part_number_first": INSTRUCTIONS.replace(MARKER, ADDITION + " " + MARKER, 1),
    }
    for name, path in PRACTICE_RECORDS.items():
        record = json.loads(path.read_text(encoding="utf-8"))
        prior = {
            q["messages"][0]["content"].split("\n\nListing A [A]\n", 1)[0]
            for q in record["questions"]
        }
        require(prior == {instructions[name]}, f"{name} differs from the exact saved practice instruction")
    return instructions


def review_inputs():
    instructions = checked_instructions()
    digest_record = json.loads((FOLLOWUP / "evidence_summary.json").read_text(encoding="utf-8"))
    for name, saved_hash in {**digest_record["input_sha256"], **digest_record["output_sha256"]}.items():
        require(digest(FOLLOWUP / name) == saved_hash, f"Evidence input hash differs for {name}")
    benchmark = json.loads((DATA / "benchmark_manifest.json").read_text(encoding="utf-8"))
    test_path = DATA / "raw/test.csv"
    test_hash = digest(test_path)
    require(test_hash == benchmark["files"][test_path.name]["sha256"], "Test data checksum mismatch")
    test = read_rows(test_path, {"ltable_id", "rtable_id", "label"})
    roster = read_rows(FOLLOWUP / "pairs.csv", {
        "pair_id", "screening_id", "left_id", "right_id", "label", "test_csv_line", "mask_aliases", "split",
    })
    require(Counter(row["label"] for row in roster) == {"0": 10, "1": 10}, "Expected 10 matches and 10 non-matches")
    verified = load_index(FOLLOWUP / "source_verification.jsonl", "pair_id")
    evidence = load_index(FOLLOWUP / "evidence.jsonl", "pair_id")
    listings = load_index(FOLLOWUP / "masked_listings.jsonl", "pair_id")
    with (FOLLOWUP / "evidence_conditions.jsonl").open(encoding="utf-8") as handle:
        conditions = defaultdict(dict)
        for line in handle:
            row = json.loads(line)
            group = conditions[row["pair_id"]]
            name = row["condition"]
            require(name in CONDITIONS and name not in group, "Unexpected or duplicate evidence condition")
            group[name] = row
    roster_ids = {row["pair_id"] for row in roster}
    require(len(roster_ids) == len(roster), "Duplicate pair IDs in the roster")
    require(all(roster_ids == record.keys() for record in (verified, evidence, listings, conditions)),
            "The follow-up files cover different rosters")

    previews, facts_checked = [], 0
    for pair in roster:
        pair_id = pair["pair_id"]
        line = int(pair["test_csv_line"])
        require(2 <= line <= len(test) + 1, f"{pair_id} has an invalid benchmark line")
        original = test[line - 2]
        expected_id = f"test:{original['ltable_id']}:{original['rtable_id']}"
        require(pair["split"] == "test" and (pair_id, pair["left_id"], pair["right_id"], pair["label"]) ==
                (expected_id, original["ltable_id"], original["rtable_id"], original["label"]),
                f"{pair_id} disagrees with its test CSV row")

        plan = evidence[pair_id]
        source = verified[pair_id]
        require(source["benchmark_label"] == int(pair["label"]) and
                source["screening_id"] == plan["screening_id"] == pair["screening_id"],
                f"{pair_id} source record does not agree with the benchmark roster")
        require(plan["source_url"] == source["source"]["url"] and
                plan["brief_source_locator"] == source["source"]["identity_locator"],
                f"{pair_id} has inconsistent source links or locators")
        brief = plan["catalog_brief"]
        added = plan["added_details"]
        require(bool(added), f"{pair_id} has no added catalog details")
        for item in added:
            number = item["fact_number"]
            fact_list = source["verified_facts_for_fuller_excerpt"]
            require(1 <= number <= len(fact_list), f"{pair_id} has a bad fact reference")
            require(item["source_locator"] == fact_list[number - 1]["locator"],
                    f"{pair_id} has an incorrect added-detail locator")
            facts_checked += 1
        fuller = brief + "\nSpecifications: " + " ".join(item["text"] for item in added)
        require(fuller == plan["catalog_fuller"] and
                brief.count(HIDDEN) == fuller.count(HIDDEN) == 1 and brief.endswith(f"Model number: {HIDDEN}"),
                f"{pair_id} excerpts differ outside the specification line")

        same_listings = {side: listings[pair_id][side] for side in SIDES}
        listing_text = "\n\n".join(format_listing(label, same_listings[side], None)
                                   for side, label in (("left", "A"), ("right", "B")))
        require(set(conditions[pair_id]) == set(CONDITIONS), f"{pair_id} is missing an evidence condition")
        _, aliases = mask_pattern(pair["mask_aliases"].split("|"))
        for condition, excerpt in zip(CONDITIONS, (None, brief, fuller), strict=True):
            row = conditions[pair_id][condition]
            require(row["listings"] == same_listings and row["catalog_excerpt"] == excerpt,
                    f"{pair_id} uses different listings or evidence in {condition}")
            suffix = listing_text if excerpt is None else listing_text + "\n\n" + CATALOG_HEADER + excerpt
            require(not any(alias in normalize(suffix) for alias in aliases), f"{pair_id} leaks its target identifier")
            require(not re.search(r"https?://|\b(?:benchmark_label|screening_id|source_locator)\b", suffix),
                    f"{pair_id} exposes review metadata or source URLs")
            for name, instruction in instructions.items():
                content = instruction + "\n\n" + suffix
                previews.append({
                    "pair_id": pair_id, "prompt_variant": name, "condition": condition,
                    "visible_source_ids": ["A", "B"] if excerpt is None else ["A", "B", "C"],
                    "messages": [{"role": "user", "content": content}],
                    "prompt_sha256": sha256(content.encode("utf-8")).hexdigest(),
                })

    checks = {
        "pairs": len(roster), "labels_verified": len(roster), "class_counts": {"Match": 10, "Non-match": 10},
        "fact_source_refs_verified": facts_checked, "prompt_previews": len(previews),
        "previews_by_prompt": dict(Counter(row["prompt_variant"] for row in previews)),
        "previews_by_condition": dict(Counter(row["condition"] for row in previews)),
        "instruction_sha256": {key: sha256(value.encode("utf-8")).hexdigest() for key, value in instructions.items()},
        "test_csv_sha256": test_hash, "model_calls": 0,
    }
    return previews, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true", help="Write validated preview artifacts")
    actions.add_argument("--check", action="store_true", help="Compare with the saved preview artifacts")
    args = parser.parse_args()
    try:
        previews, summary = review_inputs()
        contents = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in previews)
        summary["preview_file_sha256"] = sha256(contents.encode("utf-8")).hexdigest()
        outputs = {
            "prompt_preview.jsonl": contents,
            "input_review.json": json.dumps(summary, indent=2) + "\n",
        }
        for name, content in outputs.items():
            path = FOLLOWUP / name
            if args.write:
                path.write_bytes(content.encode("utf-8"))
            elif args.check:
                require(path.read_bytes() == content.encode("utf-8"), f"Saved {name} differs from the rebuild")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up review failed: {exc}\n")
    print(f"Checked {summary['pairs']} pair labels, {summary['fact_source_refs_verified']} fact references, "
          f"and {summary['prompt_previews']} prompt previews. No model calls.")


if __name__ == "__main__":
    main()
