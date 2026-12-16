"""Check the saved replication records and exercise the Streamlit viewer offline."""

from itertools import product
import json
from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

from scripts.prepare_followup_schedule import require
from scripts.viewer_records import (
    FOLLOW_UP, HELD_OUT, PROMPTS, REPLICATION, REPLICATION_CASES, REPLICATION_CONDITIONS,
    ROOT, SONY, compare_passes, load_replication, saved_inputs,
)


CASES = {
    "test:1147:16211": ("Non-match", ("Match", "Non-match", "Match", "Non-match")),
    "test:2126:17202": ("Non-match", ("Non-match", "Match", "Non-match", "Match")),
    "test:819:10176": ("Non-match", ("Match", "Non-match", "Non-match", "Match")),
}


def widget(widgets, label):
    return next(item for item in widgets if item.label == label)


def check_page(app):
    require(not (len(app.exception) or len(app.error)), "Streamlit reported an error")


def check_records(pairs):
    compared = 0
    for pair_id, (_, record, rows) in pairs.items():
        for key, passes in compare_passes(rows).items():
            left, right, excerpt, source, _, _ = saved_inputs(REPLICATION, pair_id, record, key, passes)
            require(all("Model number: [hidden]" in text for text in (left, right)),
                    f"Listing masks are missing for {pair_id}")
            require(excerpt == record["inputs"].get(key[1], ""), f"Wrong excerpt for {pair_id}")
            require(source["verified_url"].startswith("https://"), f"Missing catalog link for {pair_id}")
            compared += len(passes)
    require(compared == 2520, "Wrong number of verdicts checked")
    return compared


def check_featured(app, pairs):
    require(set(CASES) == set(REPLICATION_CASES), "Featured cases differ from the checked examples")
    inspections = 0
    for pair_id, (benchmark, transitions) in CASES.items():
        widget(app.selectbox, "Product pair").set_value(pair_id).run()
        check_page(app)
        require(any(f"Benchmark answer · {benchmark}" in item.value for item in app.markdown),
                f"Benchmark answer missing for {pair_id}")
        require(any(pair_id in item.value for item in app.caption), f"Pair ID missing for {pair_id}")
        require(len(app.get("html")) == 2 and all("[hidden]" in item.proto.body for item in app.get("html")),
                f"Masked listings are missing for {pair_id}")
        table = app.dataframe[0].value
        require(len(table) == 6 and set(table["Pass check"]) == {"Agree"}, f"Invalid verdict table for {pair_id}")
        brief_and_fuller = table[table["Evidence"] != "Listings only"]
        for column in ("Pass 1", "Pass 2"):
            require(tuple(brief_and_fuller[column]) == transitions, f"Wrong {column} verdicts for {pair_id}")

        _, record, _ = pairs[pair_id]
        for prompt, condition in product(PROMPTS, REPLICATION_CONDITIONS):
            widget(app.selectbox, "Inspect evidence for").set_value((prompt, condition, "")).run()
            check_page(app)
            if condition == "listings_only":
                require(not len(app.get("link_button")) and not len(app.text),
                        f"Listings-only view shows catalog evidence for {pair_id}")
            else:
                require(app.text[0].value == record["inputs"][condition], f"Wrong excerpt for {pair_id}")
                require(record["source"]["verified_url"] in {link.proto.url for link in app.get("link_button")},
                        f"Verified source link missing for {pair_id}")
            inspections += 1
    return inspections


def verify():
    pairs = load_replication()
    compared = check_records(pairs)
    app = AppTest.from_file(str(ROOT / "viewer.py")).run()
    check_page(app)
    require(widget(app.selectbox, "Study").value == REPLICATION, "Replication is not the default study")
    inspections = check_featured(app, pairs)
    widget(app.radio, "Browse replication").set_value("All 210 pairs").run()
    pair_picker = widget(app.selectbox, "Product pair")
    require(len(pair_picker.options) == 210, "The full roster is missing from the picker")
    final_pair = next(reversed(pairs))
    pair_picker.set_value(final_pair).run()
    check_page(app)
    require(any(final_pair in item.value for item in app.caption), "Full-roster selection did not update")
    for study in (HELD_OUT, SONY, FOLLOW_UP):
        widget(app.selectbox, "Study").set_value(study).run()
        check_page(app)
        require(len(app.dataframe) == 1, f"{study} has no saved verdict table")
    return {"status": "passed", "pairs": len(pairs), "saved_verdicts_checked": compared,
            "featured_pairs": list(CASES), "featured_evidence_selections_checked": inspections,
            "prior_studies_checked": [HELD_OUT, SONY, FOLLOW_UP]}


if __name__ == "__main__":
    report = json.dumps(verify(), indent=2) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(report, encoding="utf-8")
    print(report, end="")
