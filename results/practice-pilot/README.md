# Two-pass practice pilot

Qwen3 4B Instruct ran the full practice schedule of 58 questions per pass on December 12, 2026. Every scheduled question had a usable verdict in both passes. All eight practice pairs, four matches and four non-matches, had the verdicts needed for both main comparisons. This exceeds the handout's threshold of seven complete pairs.

| Run measure | Pass 1 | Pass 2 |
| --- | ---: | ---: |
| Scheduled questions and fresh API calls | 58 | 58 |
| Usable verdicts | 58 | 58 |
| Correct verdicts against the benchmark labels | 45/58 | 45/58 |
| Correct verdicts on labeled matches | 21/28 | 21/28 |
| Correct verdicts on labeled non-matches | 24/30 | 24/30 |
| Invalid, missing, or empty citation lists | 0 | 0 |
| Retry calls | 0 | 0 |
| Edited questions unavailable | 6 | 6 |
| Total API call time including model loading | 33.67 s | 31.69 s |

All 58 paired verdicts agreed exactly across the two passes. All 116 citation lists contained valid visible source IDs. That check establishes which IDs the model reported. The evidence-removal comparisons measure how the verdict responded to the input change.

| Practice condition | Listing field visible | Listing field hidden |
| --- | ---: | ---: |
| Records only | 7/8 | 7/8 |
| Catalog number hidden | 6/8 | 7/8 |
| Verified catalog | 5/8 | 7/8 |
| Edited catalog | 4/5 | 2/5 |

The accuracy counts above were identical in both passes. In pass 1, showing the verified catalog number with the listing field hidden left seven pairs correct and one pair incorrect. The Discgear Browser 50 pair (`valid:1083:20644`) showed a repeatable joint-only change. Its verdict stayed Match with either the chosen field or the catalog removed individually and changed to Non-match when both were removed. The right listing still showed the identifier under the planned removals, so this case describes sensitivity to the two specific changes. These are development observations on eight practice pairs.

## Run record

The pilot used the selected `qwen3:4b-instruct-2507-q4_K_M` checkpoint on local Ollama 0.40.22, temperature zero, seed 6415, and the fixed JSON response schema. Both passes used the same exact prompt per question and made fresh requests. The runner was also checked with simulated interruption, temporary connection failure, malformed JSON, invalid source IDs, and unavailable edits. The run queried only the practice split.

- [Predictions](predictions.csv) records the scheduled variants, benchmark labels, verdicts, source IDs, and prompt hashes, including unavailable edits.
- [Attempts](attempts.jsonl) records the 116 actual requests' outcomes and API timings.
- [Run manifest](run_manifest.json) records the checkpoint digest, runtime, settings, and input and plan checksums.
- [Summary](summary.json) records completion and repeat agreement.

The local SQLite log at `runs/practice-pilot/pilot.sqlite3` also retains the exact prompts and raw replies. See the [runner commands](../../README.md#run-the-two-pass-practice-pilot) and the [experiment protocol](../../protocol.md).
