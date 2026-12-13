# Follow-up screening setup

The fresh follow-up uses the official DeepMatcher Structured Walmart–Amazon test split. The initializer verified the four existing benchmark files against the pinned checksums and checked that all test rows link to both listings. It read the test CSV in source order and shuffled the two label classes independently with seed `6415`, matching the original held-out screening procedure. Each entry retains the benchmark line and its rank within its class, including excluded entries.

| Benchmark label | Test rows | Excluded for a reused listing ID | Excluded after overlap review | Pending evidence screening |
| --- | ---: | ---: | ---: | ---: |
| Match | 193 | 11 | 0 | 182 |
| Non-match | 1,856 | 81 | 2 | 1,773 |
| Total | 2,049 | 92 | 2 | 1,955 |

## Earlier examples

The exclusion list has 63 distinct listing IDs keyed by benchmark side. It covers all 16 listings from the practice roster, all 40 from the original held-out roster, and seven listing IDs previously documented for identifiable presentation products and close variants. The presentation pilot has no complete original roster. Its exclusions follow the identifiable cases recorded in the [original screening notes](../heldout/provenance.md#overlap-and-earlier-examples).

For rows with different IDs, the initializer also looked for the same normalized title or model number within a brand. Manual review led to two conservative pair exclusions. `F-N0823` repeats the title and model text of a prior Da-Lite listing under another ID. `F-N1367` includes a blue Logitech M315 that overlaps an earlier pair, with the exact retail SKU unclear. These checks catch obvious overlaps. Review product identity again during evidence screening, including any reworded listings and overlap among newly selected pairs.

## Where to resume

The [sample size and eligibility rules](eligibility.md) define the 20-pair target and the evidence required for screening.

Evidence screening starts at `F-M0005` for matches and `F-N0003` for non-matches. Review candidates in the saved order within each class. All 1,955 pending rows still need evidence screening. The selected roster has zero pairs, and no model requests were made.

- [Screening log](screening.csv) contains all candidate IDs, labels, source CSV lines, ranks, statuses, and reasons. Source and evidence fields are ready for the next step.
- [Exclusion list](exclusions.csv) records reused listing IDs, the benchmark side, and their origins.
- [Fresh roster](pairs.csv) is a header-only file for selected pairs.
- [Screening manifest](screening_manifest.json) records the seed, runtime version, input hashes, and counts.

Run `python3 -m scripts.prepare_followup_screening --output /path/to/new-folder` from the repo root to reproduce this starting state in a new folder. The initializer protects an existing screening folder from being overwritten.
