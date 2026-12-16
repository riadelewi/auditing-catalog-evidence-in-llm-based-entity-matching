"""Build the uniform-mask replication roster from reviewed source records."""
from collections import Counter
import argparse
import csv
import io
from hashlib import sha256
import json
from scripts.prepare_benchmark import DATA, FILES, build_manifest, read_rows
from scripts.preview_prompts import index_rows, format_listing, HIDDEN
from scripts.uniform_masks import redact
from scripts.prepare_followup_masks import normalize

OUT = DATA / "replication"


def as_csv(rows):
    with io.StringIO(newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return file.getvalue()


def build():
    raw = {name: DATA / "raw" / name for name in FILES}
    if build_manifest(raw) != json.loads((DATA / "benchmark_manifest.json").read_text()):
        raise ValueError("Unexpected benchmark files")
    tables = [index_rows(read_rows(raw[name], {"id", "modelno"}), "id", name)
              for name in ("tableA.csv", "tableB.csv")]
    test = read_rows(raw["test.csv"], {"ltable_id", "rtable_id", "label"})
    used = set()
    identities = set()

    def lookup(row):
        ids = tuple((i, row[side]) for i, side in enumerate(("left_id", "right_id")))
        items = [tables[i][number] for i, number in ids]
        codes = {normalize(item["modelno"]) for item in items if item["modelno"]}
        codes.update(normalize(item["title"]) for item in items)
        return ids, items, codes

    for folder in ("practice", "heldout", "followup"):
        for row in read_rows(DATA / folder / "pairs.csv", {"left_id","right_id"}):
            ids, _, codes = lookup(row)
            used.update(ids)
            identities.update(codes)
            identities.add(normalize(row["anchor_identifier"]))
    reviews = index_rows(read_rows(OUT / "sources.csv", {"screening_id","identifier","url","detail"}),
                         "screening_id", "sources.csv")
    candidates = read_rows(DATA / "followup/screening.csv", {"screening_id", "label", "status"})
    log, accepted = [], {"1": [], "0": []}
    exclusions = {
        "F-M0055": "conflicting_memory_capacity",
        "F-M0131": "conflicting_label_dimensions",
        "F-M0175": "conflicting_cable_length",
        "F-M0094": "marketplace_only_review",
        "F-N0150": "exact_catalog_code_unconfirmed",
    }
    for row in sorted(candidates, key=lambda r: (-int(r["label"]), int(r["class_rank"]))):
        if row["status"] != "pending_screening":
            continue
        ids, items, codes = lookup(row)
        key = row["screening_id"]
        record = test[int(row["test_csv_line"]) - 2]
        if (record["ltable_id"], record["rtable_id"], record["label"]) != (
                row["left_id"], row["right_id"], row["label"]):
            raise ValueError(f"Benchmark mismatch at {key}")
        source = reviews.get(key)
        decision = dict(screening_id=key, pair_id=row["pair_id"], label=row["label"], status="no_approved_source")
        log.append(decision)
        if key in exclusions:
            decision["status"] = exclusions[key]
            continue
        if used.intersection(ids) or identities.intersection(codes):
            decision["status"] = "listing_or_model_overlap"
            continue
        if not source:
            continue
        identifier = normalize(source["identifier"])
        anchor = items[("left", "right").index(source["anchor_side"])]
        if (not identifier or identifier != normalize(anchor["modelno"])
                or identifier != normalize(source["source_code"])
                or not source["url"].startswith(("https://", "http://"))
                or not source["detail"].strip() or not source["source_heading"]):
            raise ValueError(f"Invalid source at {key}")
        aliases = set(source["left_aliases"].split("|") + source["right_aliases"].split("|"))
        targets = {normalize(a) for a in aliases}
        if not {normalize(item["modelno"]) for item in items if item["modelno"]} <= targets:
            raise ValueError(f"Missing mask rule at {key}")
        if targets.intersection(identities) or identifier in identities:
            decision["status"] = "identifier_overlap"
            continue
        cleaned = []
        for item, side in zip(items, ("left", "right")):
            aliases = source[side + "_aliases"].split("|") if source[side + "_aliases"] else []
            if item["modelno"]:
                aliases.append(item["modelno"])
            try:
                cleaned.append(redact(item, aliases))
            except ValueError:
                break
        if len(cleaned) != 2:
            decision["status"] = "needs_mask_review"
            continue
        brief = f"Product: {source['product']}\nModel number: {HIDDEN}"
        fuller = brief + "\nSpecifications: " + source["detail"]
        text = "\n\n".join(format_listing(letter, fields, None) for letter, fields in zip("AB", cleaned))
        if any(code in normalize(text + fuller) for code in targets) or text.count(HIDDEN) != 2:
            decision["status"] = "needs_mask_review"
            continue
        if len(accepted[row["label"]]) >= 105:
            decision["status"] = "reserve"
            continue
        decision["status"] = "eligible"
        used.update(ids)
        identities.update(codes | targets | {identifier})
        accepted[row["label"]].append((row, decision, cleaned, brief, fuller))
    roster, inputs = [], []
    for block in zip(accepted["1"], accepted["0"]):
        for row, decision, cleaned, brief, fuller in block:
            decision["status"] = "selected"
            roster.append({k:row[k] for k in ("screening_id","pair_id","left_id","right_id","label","test_csv_line")})
            inputs.append(dict(pair_id=row["pair_id"], left=cleaned[0], right=cleaned[1],
                               catalog_brief=brief, catalog_fuller=fuller))
    if len(roster) != 210 or len({r["pair_id"] for r in roster}) != 210:
        raise ValueError(f"Incomplete selection {len(roster)} pairs, {Counter(r['status'] for r in log)}")
    sources = [reviews[r["screening_id"]] for r in roster]
    outputs = {"screening.csv": as_csv(log), "pairs.csv": as_csv(roster),
               "inputs.jsonl": "".join(json.dumps(r, ensure_ascii=False)+"\n" for r in inputs)}
    with (OUT / "page_checks.csv").open() as file:
        checks = index_rows(list(csv.DictReader(file)), "screening_id", "page_checks.csv")
    if set(checks) != {r["screening_id"] for r in roster}:
        raise ValueError("Update page checks for the chosen roster")
    for source in sources:
        check = checks[source["screening_id"]]
        if (check["status"] != "page_text"
                or not check["verified_url"].startswith(("https://", "http://"))
                or normalize(check["page_code"]) != normalize(source["identifier"])):
            raise ValueError("Unexpected code from page text")
        if check["url"] != source["url"] or check["identifier"] != source["identifier"]:
            raise ValueError("Source changed since page check")
    audit = {
        "verification_route": dict(Counter(r["review"] for r in checks.values())),
        "page_check": dict(Counter(r["status"] for r in checks.values())),
        "screening": dict(Counter(r["status"] for r in log)),
        "class_counts": dict(Counter(r["label"] for r in roster)),
        "unique_listings": {s: len({r[s+"_id"] for r in roster}) for s in ("left","right")},
        "source_code_location": dict(Counter(r["location"] for r in sources)),
        "distinct_source_urls": len({r["url"] for r in sources}),
        "unique_source_codes": len({normalize(r["identifier"]) for r in sources}),
        "anchor_side": dict(Counter(r["anchor_side"] for r in sources)),
        "both_model_fields_hidden": sum(i["left"]["modelno"] == i["right"]["modelno"] == HIDDEN for i in inputs),
        "model_calls": 0,
        "sha256": {k: sha256(v.encode()).hexdigest() for k,v in outputs.items()},
    }
    for name in ("sources.csv", "page_checks.csv"):
        audit["sha256"][name] = sha256((OUT / name).read_bytes()).hexdigest()
    outputs["audit.json"] = json.dumps(audit, indent=2)+"\n"
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, data in build().items():
        path = OUT / name
        if args.check:
            if path.read_bytes() != data.encode():
                raise SystemExit(f"Stale file {name}")
        else:
            path.write_bytes(data.encode())
