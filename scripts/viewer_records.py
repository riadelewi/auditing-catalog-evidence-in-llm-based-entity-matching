"""Browse saved entity-matching verdicts without a model server."""

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_evidence import load_index
from scripts.preview_prompts import build_variants, index_rows


ROOT = Path(__file__).resolve().parents[1]
HELD_OUT = "Original held-out evaluation"
SONY = "Sony practice case"
FOLLOW_UP = "Fresh follow-up evaluation"
EVALUATIONS = {
    HELD_OUT: ("heldout", "evidence.jsonl", "product"),
    FOLLOW_UP: ("followup", "source_verification.jsonl", "product_identity"),
}
SONY_RECORDS = {
    ("approved", "Brief"): "valid-1584-11475.json",
    ("approved", "Fuller"): "sony-approved-sony-specifications.json",
    ("part_number_first", "Brief"): "sony-part-number-original.json",
    ("part_number_first", "Fuller"): "sony-part-number-sony-specifications.json",
}
PROMPTS = {"approved": "Original", "part_number_first": "Part numbers first"}
CONDITIONS = {
    "records_only": "Listings only",
    "listings_only": "Listings only",
    "catalog_number_hidden": "Catalog number hidden",
    "verified_catalog": "Verified catalog",
    "edited_catalog": "Sibling number substituted",
    "catalog_brief": "Brief catalog",
    "catalog_fuller": "Fuller catalog",
}


def file_version(path):
    stat = path.stat()
    return path, stat.st_ino, stat.st_mtime_ns, stat.st_size


def load_evaluation(study):
    folder, evidence_file, _ = EVALUATIONS[study]
    evidence = ROOT / "data" / folder / evidence_file
    predictions = ROOT / "results" / folder / "predictions.csv"
    return _evaluation(study, file_version(evidence), file_version(predictions))


@lru_cache(maxsize=2)
def _evaluation(study, evidence_version, prediction_version):
    title_field = EVALUATIONS[study][2]
    evidence = load_index(evidence_version[0], "pair_id")
    required = {
        "pair_id", "pass", "condition", "status", "verdict", "source_ids", "citation_status",
        "known_answer", "prompt_sha256",
    }
    required.add("field_state" if study == HELD_OUT else "prompt_variant")
    predictions = read_rows(prediction_version[0], required)

    rows = defaultdict(list)
    for prediction in predictions:
        rows[prediction["pair_id"]].append(prediction)
    if rows.keys() != evidence.keys():
        raise ValueError(f"{study} has different pair IDs in its evidence and predictions.")
    return {pair_id: (evidence[pair_id][title_field], evidence[pair_id], results)
            for pair_id, results in rows.items()}


def load_sony():
    folder = ROOT / "results/practice-missing-number/follow-up"
    rows = defaultdict(list)
    titles = {}
    for (prompt, excerpt), filename in SONY_RECORDS.items():
        record = json.loads((folder / filename).read_text(encoding="utf-8"))
        pair_id = record["pair_id"]
        titles[pair_id] = record["product"]
        questions = index_rows(record["questions"], "condition", filename)
        rows[pair_id].extend({
            **row, "prompt_variant": prompt, "excerpt_setup": excerpt,
            "known_answer": record["benchmark_label"],
            "question": questions[row["condition"]],
            "source": record["catalog_source"],
        } for row in record["results"])
    return {pair_id: (titles[pair_id], {}, results) for pair_id, results in rows.items()}


def compare_passes(results):
    comparisons = defaultdict(dict)
    for row in results:
        key = (row.get("prompt_variant", "approved"), row["condition"],
               row.get("field_state", row.get("excerpt_setup", "")))
        passes = comparisons[key]
        number = int(row["pass"])
        if number not in (1, 2) or number in passes:
            raise ValueError("Found an unexpected or repeated pass in the saved results.")
        passes[number] = row
    return comparisons


@lru_cache(maxsize=1)
def _preview_index(version):
    previews = {}
    with version[0].open(encoding="utf-8") as handle:
        for row in map(json.loads, handle):
            key = (row["pair_id"], row["prompt_variant"], row["condition"])
            if key in previews:
                raise ValueError(f"Duplicate preview for {key}")
            previews[key] = row
    return previews


@lru_cache(maxsize=1)
def _heldout_inputs(roster_version, listings_version):
    pairs = index_rows(read_rows(roster_version[0], {"pair_id"}), "pair_id", "pairs.csv")
    return pairs, load_index(listings_version[0], "pair_id")


def saved_inputs(study, pair_id, record, comparison, passes):
    prompt, condition, setup = comparison
    unavailable = all(row.get("status") == "unavailable" for row in passes.values())
    note = ""
    target = ""
    if study == HELD_OUT:
        folder = ROOT / "data/heldout"
        pairs, snapshots = _heldout_inputs(file_version(folder / "pairs.csv"),
                                           file_version(folder / "viewer_listings.jsonl"))
        pair, listings = pairs[pair_id], snapshots[pair_id]
        # An unavailable edit has no prompt of its own. Its listing state is
        # still shown so it can be compared with the scheduled conditions.
        target_condition = "records_only" if unavailable else condition
        question = next(q for q in build_variants(pair, record, listings["left"], listings["right"])
                        if (q["catalog_condition"], q["listing_field_state"]) == (target_condition, setup))
        target = {"left": "A", "right": "B"}[pair["anchor_side"]]
        source = record["source"]
        if unavailable:
            note = record["replacement_locator_or_unavailability"]
        elif condition == "edited_catalog":
            note = (
                f"Original number {record['identifier']} → substituted number {record['replacement_identifier']}. "
                f"{record['replacement_locator_or_unavailability']}"
            )
    elif study == FOLLOW_UP:
        previews = _preview_index(file_version(ROOT / "data/followup/prompt_preview.jsonl"))
        question = previews[pair_id, prompt, condition]
        source = record["source"]
    else:
        row = next(iter(passes.values()))
        question, source = row["question"], row["source"]

    content = question["messages"][0]["content"]
    digest = sha256(content.encode("utf-8")).hexdigest()
    if any(row["prompt_sha256"] != digest for row in passes.values() if row.get("status") != "unavailable"):
        raise ValueError("The saved prompt text and prediction hashes differ.")
    before_catalog, catalog_header, excerpt = content.partition("\n\nCatalog excerpt [C]\n")
    _, _, listings_text = before_catalog.partition("\n\nListing A [A]\n")
    left, separator, right = listings_text.partition("\n\nListing B [B]\n")
    if not left or not separator or not right:
        raise ValueError("The saved prompt is missing a listing.")
    return left, right, excerpt if catalog_header else "", source, note, target
