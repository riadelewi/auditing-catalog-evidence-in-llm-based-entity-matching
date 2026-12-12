"""Exploratory practice-only sensitivity check. Keep the original pilot unchanged."""
import argparse
import sqlite3
from scripts.practice_pilot import ROOT, PASSES, load_plan, initialize, run_pass, export

ADDITIONS = {
    "part-number": "First, compare any visible manufacturer part or model numbers for Listing A and Listing B, checking the catalog excerpt if provided. Then consider the remaining evidence.",
    "passage-first": "If a catalog excerpt is provided, first read it and identify the product version it describes. Then compare each listing with that description before deciding.",
}


def run(name, port):
    reference, plan = load_plan()
    for _, _, _, _, question, _ in plan:
        if question:
            message = question["messages"][0]
            marker = "An omitted or hidden field"
            assert message["content"].count(marker) == 1
            message["content"] = message["content"].replace(marker, ADDITIONS[name] + " " + marker)
    folder = ROOT / "runs/prompt-check"
    folder.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(folder / f"{name}.sqlite3") as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        initialize(db, reference, plan, port)
        for number in PASSES:
            run_pass(db, port, number, reference["settings"])
        export(db, ROOT / "results/prompt-check" / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    for variant in ADDITIONS:
        run(variant, args.port)
