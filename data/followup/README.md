# Follow-up pair screening

The fresh follow-up uses the official DeepMatcher Structured Walmart–Amazon test split. The initializer verified the four existing benchmark files against the pinned checksums and checked that all test rows link to both listings. It read the test CSV in source order and shuffled the two label classes independently with seed `6415`, matching the original held-out screening procedure. Each entry retains the benchmark line and its rank within its class, including excluded entries.

| Benchmark label | Test rows | Excluded for a reused listing ID | Excluded after overlap review | Initially pending evidence screening |
| --- | ---: | ---: | ---: | ---: |
| Match | 193 | 11 | 0 | 182 |
| Non-match | 1,856 | 81 | 2 | 1,773 |
| Total | 2,049 | 92 | 2 | 1,955 |

## Earlier examples

The exclusion list has 63 distinct listing IDs keyed by benchmark side. It covers all 16 listings from the practice roster, all 40 from the original held-out roster, and seven listing IDs previously documented for identifiable presentation products and close variants. The presentation pilot has no complete original roster. Its exclusions follow the identifiable cases recorded in the [original screening notes](../heldout/provenance.md#overlap-and-earlier-examples).

For rows with different IDs, the initializer also looked for the same normalized title or model number within a brand. Manual review led to two conservative pair exclusions. `F-N0823` repeats the title and model text of a prior Da-Lite listing under another ID. `F-N1367` includes a blue Logitech M315 that overlaps an earlier pair, with the exact retail SKU unclear. These checks catch obvious overlaps. Review product identity again during evidence screening, including any reworded listings and overlap among newly selected pairs.

## Screening result

We reached the target in the [eligibility rules](eligibility.md). We reviewed 26 pending candidates in seeded order, advancing each class until its next qualifying pair and alternating accepted matches and non-matches. Screening stopped when both classes reached ten. No model requests were made.

| Benchmark label | Reviewed after overlap checks | Selected | Excluded during evidence screening | Last candidate reviewed |
| --- | ---: | ---: | ---: | --- |
| Match | 15 | 10 | 5 | F-M0025 |
| Non-match | 11 | 10 | 1 | F-N0021 |
| Total | 26 | 20 | 6 | |

Four exclusions lacked sufficient independent verification of the exact variant. One Endust cleaning kit had an exact catalog entry and no verified contents beyond the broad product description. One Samsung phone pair had conflicting model identifiers in the right listing. The individual reasons and lookup leads are in the screening log.

The selected pairs include matches supported by shared SKUs and closely related non-matches. For example, the Sunpak circular filters differ in diameter, and the Transcend and Samsung 640 GB portable drives differ in interface and product family. Some candidates rejected during the original held-out screening qualified here because the follow-up allows an exact identifier verified from a title and newer source checks confirmed the required detail. Those candidates were outside the original selected roster.

The selected roster records the precise listing strings to mask, including retailer prefixes and alternate separators. The [catalog verification report](source_verification.md) confirms 20 exact anchor products and 37 source-located details. The [structured source records](source_verification.jsonl) state what each source supports and what to leave out. The [listing-mask checks](listing_masks.md) document 41 replacements across 40 checked listings and link to the saved masked inputs. The [evidence conditions](evidence_conditions.md) pair those listings with the brief excerpt, fuller excerpt, or no excerpt. The [input review](input_review.md) checks all 120 prompt previews. The reviewed inputs are now frozen.

- [Screening log](screening.csv) contains all candidate IDs, labels, source CSV lines, ranks, statuses, and reasons. Reviewed rows also contain the decision order, source locators, and added detail.
- [Exclusion list](exclusions.csv) records reused listing IDs, the benchmark side, and their origins.
- [Fresh roster](pairs.csv) lists the 20 selected pairs in acceptance order, with identifiers and mask strings.
- [Screening manifest](screening_manifest.json) records the initial ordering and overlap checks. [Review manifest](screening_review.json) records the final screening counts, stopping points, and file hashes.

Run `python3 -m scripts.prepare_followup_screening --output /path/to/new-folder` from the repo root to reproduce the initial seeded screening queue in a new folder. The initializer protects an existing screening folder from being overwritten.

## Frozen input handoff

The [freeze manifest](frozen_inputs.json) records the final 10 Match and 10 Non-match pairs, both prompt variants, the three evidence conditions, and SHA-256 checksums for the roster, screening and source records, masked listings, exact excerpts, prompt previews, and benchmark inputs. The freeze was completed with zero follow-up model calls.

From the repo root, run `python3 -m scripts.freeze_followup_inputs check`. The checker compares the local files against the saved checksums. The raw benchmark tables stay under the Git-ignored `data/raw/` folder. A clean checkout can retrieve them with the existing benchmark setup command.

Use the frozen records and the [confirmed runner configuration](../../docs/followup-run/README.md) to build the follow-up runner. The [validated schedule](../../docs/followup-run/schedule.csv) uses the 120 distinct inputs for 240 planned calls over two passes, before retries. The [mask distribution caveat](listing_masks.md) remains part of the study record.
