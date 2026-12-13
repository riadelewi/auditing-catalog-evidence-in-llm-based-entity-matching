"""Check the effect of masking all listing copies of K301 on the first practice pair."""

import argparse
from hashlib import sha256
import json
import re

from scripts.compare_practice_models import api, score, try_question
from scripts.practice_pilot import DATA, PASSES, ROOT
from scripts.preview_prompts import HIDDEN, INSTRUCTIONS, LISTING_FIELDS, format_listing, load_practice_inputs


PAIR_ID = "valid:838:715"
EXPECTED_MASKS = {"A.modelno": 1, "B.title": 1, "B.modelno": 1}
PILOT_MANIFEST = ROOT / "results/practice-pilot/run_manifest.json"


def build_questions():
    pairs, excerpts, listings = load_practice_inputs(DATA)
    pair, excerpt = pairs[PAIR_ID], excerpts[PAIR_ID]
    number = excerpt["identifier"]
    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(number)}(?![A-Za-z0-9])", re.IGNORECASE)
    if number.casefold() != pair["anchor_identifier"].casefold():
        raise ValueError("Catalog and listing identifiers disagree")
    listing_blocks = []
    masked_fields = {}
    for side, source_id in (("left", "A"), ("right", "B")):
        listing = listings[side][pair[f"{side}_id"]].copy()
        for field, _ in LISTING_FIELDS:
            listing[field], count = pattern.subn(HIDDEN, listing[field])
            if count:
                masked_fields[f"{source_id}.{field}"] = count
        listing_blocks.append(format_listing(source_id, listing, None))
    if masked_fields != EXPECTED_MASKS:
        raise ValueError(f"Unexpected listing masks: {masked_fields}")

    verified = excerpt["verified_catalog"]
    hidden, count = pattern.subn(HIDDEN, verified)
    if count != 1 or hidden != excerpt["catalog_number_hidden"]:
        raise ValueError("Catalog control must differ by exactly one masked model number")

    questions = []
    for name, passage in (
        ("listings_only", None), ("catalog_number_hidden", hidden), ("verified_catalog", verified),
    ):
        sections = [INSTRUCTIONS, *listing_blocks]
        sources = ["A", "B"]
        if passage is not None:
            sections.append(f"Catalog excerpt [C]\n{passage}")
            sources.append("C")
        content = "\n\n".join(sections)
        expected_count = int(name == "verified_catalog")
        if len(pattern.findall(content)) != expected_count:
            raise ValueError(f"Unexpected visible number count in {name}")
        questions.append({
            "condition": name, "messages": [{"role": "user", "content": content}],
            "visible_source_ids": sources, "prompt_sha256": sha256(content.encode()).hexdigest(),
        })
    return {
        "pair_id": PAIR_ID, "product": excerpt["product"], "identifier": number,
        "catalog_source": excerpt["source"], "masked_fields": masked_fields,
        "benchmark_label": {"1": "Match", "0": "Non-match"}[pair["label"]],
        "questions": questions,
    }


def run(plan, port):
    reference = json.loads(PILOT_MANIFEST.read_text(encoding="utf-8"))
    for path, digest in reference["input_sha256"].items():
        if sha256((DATA / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Pilot input checksum mismatch for {path}")
    version = api(port, "version")["version"]
    models = api(port, "tags")["models"]
    model = reference["model"]
    if version != reference["ollama_version"] or not any(
        entry["name"] == model["name"] and entry["digest"] == model["digest"] for entry in models
    ):
        raise ValueError("Local Ollama or checkpoint does not match the practice pilot")
    settings = reference["settings"]
    results = []
    for number in PASSES:
        for question in plan["questions"]:
            reply, attempts = try_question(port, {**settings, "messages": question["messages"]})
            verdict, source_ids, citation_status = score(reply, question["visible_source_ids"])
            results.append({
                "pass": number, "condition": question["condition"], "prompt_sha256": question["prompt_sha256"],
                "verdict": verdict, "correct": verdict == plan["benchmark_label"] if verdict else None,
                "source_ids": source_ids, "citation_status": citation_status, "attempts": attempts,
            })
    return {**plan, "model": model, "ollama_version": version, "settings": settings,
            "input_sha256": reference["input_sha256"], "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Send requests to local Ollama")
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    plan = build_questions()
    print(json.dumps(run(plan, args.port) if args.run else plan, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
