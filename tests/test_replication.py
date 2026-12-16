"""Audit the committed roster and label-blind model inputs without invoking Ollama."""
import csv
import json
import unittest

from scripts.prepare_replication import OUT, build
from scripts.preview_prompts import HIDDEN
from scripts.prepare_followup_masks import normalize


class ReplicationTests(unittest.TestCase):
    def test_saved_files(self):
        for name, data in build().items():
            self.assertEqual((OUT / name).read_bytes(), data.encode(), name)

    def test_selection(self):
        audit = json.loads((OUT / "audit.json").read_text())
        self.assertEqual(audit["class_counts"], {"1": 105, "0": 105})
        self.assertEqual(audit["unique_listings"], {"left": 210, "right": 210})
        self.assertEqual(audit["unique_source_codes"], 210)
        self.assertEqual(audit["distinct_source_urls"], 210)
        self.assertEqual(audit["page_check"], {"page_text": 210})
        with (OUT / "page_checks.csv").open() as file:
            for row in csv.DictReader(file):
                self.assertEqual(row["review"] == "alternate_page",
                                 row["url"] != row["verified_url"])

    def test_inputs(self):
        with (OUT / "sources.csv").open() as file:
            sources = {r["screening_id"]: r for r in csv.DictReader(file)}
        with (OUT / "pairs.csv").open() as file:
            roster = list(csv.DictReader(file))
        inputs = (OUT / "inputs.jsonl").read_text().splitlines()
        self.assertEqual(len(inputs), 210)
        for row, line in zip(roster, inputs):
            item = json.loads(line)
            self.assertEqual(item.pop("pair_id"), row["pair_id"])
            self.assertEqual(set(item), {"left", "right", "catalog_brief", "catalog_fuller"})
            source = sources[row["screening_id"]]
            self.assertEqual(item["catalog_fuller"], item["catalog_brief"] +
                             "\nSpecifications: " + source["detail"])
            for side in ("left", "right"):
                self.assertEqual(item[side]["modelno"], HIDDEN)
                self.assertEqual(json.dumps(item[side]).count(HIDDEN), 1)
                for code in source[side + "_aliases"].split("|"):
                    self.assertNotIn(normalize(code), normalize(json.dumps(item)), row["pair_id"])
