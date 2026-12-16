"""Verify saved replies and review passage effects for each replication pair."""
import csv
import json
from collections import Counter
from pathlib import Path

from scripts.analyze_replication import analyze, PROMPTS, SCHEDULE_ID
from scripts.prepare_followup_schedule import require
from scripts.prepare_replication import OUT

RESULTS = Path(__file__).resolve().parents[1] / "results" / "replication" / SCHEDULE_ID


def change(before, after, answer):
    if before == after:
        return "stayed correct" if before == answer else "stayed wrong"
    return "improved" if after == answer else "worsened"


def review():
    analysis = json.loads(json.dumps(analyze(RESULTS)))
    require(analysis == json.loads((RESULTS / "analysis.json").read_text()), "Saved analysis differs")
    require(analysis["repeatability"] == {"agree": 1260}, "Review assumes identical verdicts across passes")
    with (RESULTS / "predictions.csv").open() as file:
        predictions = {(r["pair_id"], r["prompt_variant"], r["condition"]): r
                       for r in csv.DictReader(file) if r["pass"] == "1"}
    with (OUT / "page_checks.csv").open() as file:
        urls = {r["screening_id"]: r["verified_url"] for r in csv.DictReader(file)}
    rows = []
    for item in map(json.loads, (OUT / "inputs.jsonl").read_text().splitlines()):
        pair = item["pair_id"]
        reference = predictions[pair, "approved", "catalog_brief"]
        answer = reference["known_answer"]
        screening = reference["screening_id"]
        row = dict(pair_id=pair, screening_id=screening, benchmark=answer)
        for prompt in PROMPTS:
            for condition in ("listings_only", "catalog_brief", "catalog_fuller"):
                prediction = predictions[pair, prompt, condition]
                row[f"{prompt}_{condition}"] = prediction["verdict"]
            row[f"{prompt}_change"] = change(row[f"{prompt}_catalog_brief"],
                                             row[f"{prompt}_catalog_fuller"], answer)
        row.update(left_title=item["left"]["title"], right_title=item["right"]["title"],
                   brief=item["catalog_brief"].replace("\n", " / "),
                   added_detail=item["catalog_fuller"].split("\nSpecifications: ")[1],
                   source=urls[screening])
        rows.append(row)
    require(len(rows) == 210, "Unexpected pair count")
    for prompt in PROMPTS:
        for group in ("all", "Match", "Non-match"):
            counts = Counter(r[f"{prompt}_change"] for r in rows if group in ("all", r["benchmark"]))
            expected = analysis["effects_by_pass_and_class"]["1"][group]["prompt_results"][prompt]
            for baseline, comparison in (("catalog_brief", "fuller_vs_brief"), ("listings_only", "fuller_vs_listings")):
                differences = Counter(str(int(r[f"{prompt}_catalog_fuller"] == r["benchmark"]) -
                                          int(r[f"{prompt}_{baseline}"] == r["benchmark"]))
                                      for r in rows if group in ("all", r["benchmark"]))
                require(differences == Counter(expected[comparison]["difference_counts"]), "Pair counts differ")
            print(prompt, group, dict(counts))
    rows.sort(key=lambda r: (not any(r[f"{p}_change"] in ("improved", "worsened") for p in PROMPTS),
                             r["screening_id"]))
    with (RESULTS / "pair_review.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    review()
