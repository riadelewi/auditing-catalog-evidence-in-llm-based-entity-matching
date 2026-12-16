"""Browse saved entity-matching verdicts without a model server."""

from collections import defaultdict
import json
from pathlib import Path

import streamlit as st

from scripts.prepare_benchmark import read_rows
from scripts.prepare_followup_evidence import load_index


ROOT = Path(__file__).resolve().parent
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


def load_evaluation(study):
    folder, evidence_file, title_field = EVALUATIONS[study]
    evidence = load_index(ROOT / "data" / folder / evidence_file, "pair_id")
    required = {"pair_id", "pass", "condition", "status", "verdict"}
    required.add("field_state" if study == HELD_OUT else "prompt_variant")
    predictions = read_rows(ROOT / "results" / folder / "predictions.csv", required)

    rows = defaultdict(list)
    for prediction in predictions:
        rows[prediction["pair_id"]].append(prediction)
    if rows.keys() != evidence.keys():
        raise ValueError(f"{study} has different pair IDs in its evidence and predictions.")
    return {pair_id: (evidence[pair_id][title_field], results) for pair_id, results in rows.items()}


def load_sony():
    folder = ROOT / "results/practice-missing-number/follow-up"
    rows = defaultdict(list)
    titles = {}
    for (prompt, excerpt), filename in SONY_RECORDS.items():
        record = json.loads((folder / filename).read_text(encoding="utf-8"))
        pair_id = record["pair_id"]
        titles[pair_id] = record["product"]
        rows[pair_id].extend({**row, "prompt_variant": prompt, "excerpt_setup": excerpt}
                             for row in record["results"])
    return {pair_id: (titles[pair_id], results) for pair_id, results in rows.items()}


def verdict_table(results, study):
    table = []
    for result in results:
        row = {"Pass": int(result["pass"])}
        if study == HELD_OUT:
            row["Listing field"] = result["field_state"].capitalize()
        else:
            row["Prompt"] = PROMPTS[result["prompt_variant"]]
        if study == SONY:
            row["Catalog setup"] = result["excerpt_setup"]
        row["Evidence"] = CONDITIONS[result["condition"]]
        row["Saved verdict"] = result["verdict"] or (
            "Unavailable" if result.get("status") == "unavailable" else "No valid answer"
        )
        table.append(row)
    return table


def main():
    st.set_page_config(page_title="Catalog Evidence Audit", layout="wide")
    st.title("Catalog Evidence Audit")
    study = st.selectbox("Study", [HELD_OUT, SONY, FOLLOW_UP])
    try:
        pairs = load_sony() if study == SONY else load_evaluation(study)
        pair_id = st.selectbox("Product pair", list(pairs),
                               format_func=lambda key: f"{pairs[key][0]} ({key})")
        product, results = pairs[pair_id]
        st.header(product)
        st.caption(f"{study} · {pair_id}")
        st.dataframe(verdict_table(results, study), hide_index=True, width="stretch")
    except (OSError, ValueError, KeyError) as error:
        st.error(f"Could not load saved results. {error}")


if __name__ == "__main__":
    main()
