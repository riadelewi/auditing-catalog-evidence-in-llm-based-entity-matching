"""Record and verify the reviewed follow-up inputs without calling a model."""

import argparse
import hashlib
import json

from scripts.prepare_benchmark import DATA
from scripts.prepare_followup_masks import FOLLOWUP


ROOT = DATA.parent
MANIFEST = FOLLOWUP / "frozen_inputs.json"
FROZEN_FILES = (
    "data/benchmark_manifest.json",
    "data/raw/tableA.csv",
    "data/raw/tableB.csv",
    "data/raw/test.csv",
    *(f"data/followup/{name}" for name in (
        "eligibility.md", "exclusions.csv", "screening_manifest.json", "screening.csv", "screening_review.json",
        "pairs.csv", "source_verification.jsonl", "masked_listings.jsonl", "listing_mask_audit.jsonl",
        "listing_mask_summary.json", "excerpt_content.jsonl", "evidence.jsonl", "evidence_conditions.jsonl",
        "evidence_summary.json", "input_review.json", "prompt_preview.jsonl",
    )),
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_record(path):
    return json.loads(path.read_text(encoding="utf-8"))


def create_manifest():
    screening = read_record(FOLLOWUP / "screening_review.json")
    masks = read_record(FOLLOWUP / "listing_mask_summary.json")
    evidence = read_record(FOLLOWUP / "evidence_summary.json")
    review = read_record(FOLLOWUP / "input_review.json")
    benchmark = read_record(DATA / "benchmark_manifest.json")
    pinned = {
        f"data/raw/{name}": benchmark["files"][name]["sha256"]
        for name in ("tableA.csv", "tableB.csv", "test.csv")
    }
    for group in (screening["sha256"], masks["output_sha256"], evidence["input_sha256"], evidence["output_sha256"]):
        for name, expected in group.items():
            relative = f"data/followup/{name}"
            if relative in pinned and pinned[relative] != expected:
                raise ValueError(f"Preparation records disagree on {relative}")
            pinned[relative] = expected
    pinned["data/followup/prompt_preview.jsonl"] = review["preview_file_sha256"]
    files = {name: digest(ROOT / name) for name in FROZEN_FILES}
    for name, expected in pinned.items():
        if files[name] != expected:
            raise ValueError(f"Reviewed checksum differs for {name}")

    pairs = review["pairs"]
    if screening["selected_pairs"] != pairs or masks["pairs"] != pairs or evidence["pairs"] != pairs:
        raise ValueError("Screening, masks, evidence and review disagree on the roster size")
    if sum(review["class_counts"].values()) != pairs or review["labels_verified"] != pairs:
        raise ValueError("The class counts and verified labels disagree")
    if review["fact_source_refs_verified"] != evidence["added_details"]:
        raise ValueError("Evidence and review disagree on the number of added facts")
    conditions = list(evidence["conditions"])
    prompts = list(review["instruction_sha256"])
    if any(count != pairs for count in evidence["conditions"].values()):
        raise ValueError("An evidence condition is missing a pair")
    previews = pairs * len(conditions) * len(prompts)
    if review["prompt_previews"] != previews:
        raise ValueError("Expected one review preview per pair, condition and prompt")
    return {
        "manifest_version": 1,
        "dataset": benchmark["dataset"],
        "split": screening["split"],
        "screening_seed": screening["seed"],
        "pairs": pairs,
        "class_counts": review["class_counts"],
        "facts_used_in_fuller_excerpts": evidence["added_details"],
        "masked_occurrences": masks["occurrences_masked"],
        "mask_sides_by_label": masks["sides_changed_by_label"],
        "conditions": conditions,
        "prompt_variants": prompts,
        "instruction_sha256": review["instruction_sha256"],
        "reviewed_prompt_previews": previews,
        "planned_passes": 2,
        "planned_calls_before_retries": 2 * previews,
        "model_calls_at_freeze": 0,
        "file_sha256": files,
    }


def verify_frozen_inputs(root=ROOT):
    manifest = read_record(root / MANIFEST.relative_to(ROOT))
    if manifest["manifest_version"] != 1 or set(manifest["file_sha256"]) != set(FROZEN_FILES):
        raise ValueError("Unexpected freeze manifest version or file list")
    for name, expected in manifest["file_sha256"].items():
        if digest(root / name) != expected:
            raise ValueError(f"Frozen input checksum differs for {name}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "check"))
    args = parser.parse_args()
    try:
        if args.action == "create":
            manifest = create_manifest()
            with MANIFEST.open("x", encoding="utf-8") as handle:
                json.dump(manifest, handle, indent=2)
                handle.write("\n")
        manifest = verify_frozen_inputs()
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Follow-up input freeze failed: {exc}\n")
    print(f"Verified {len(manifest['file_sha256'])} frozen files and {manifest['pairs']} follow-up pairs. "
          f"{manifest['planned_calls_before_retries']} calls planned before retries. No model calls.")


if __name__ == "__main__":
    main()
