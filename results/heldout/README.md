# Held-out evaluation results

The two passes used the approved prompt and the frozen Qwen3 4B checkpoint. All 276 requests returned usable verdicts and valid source lists, with no retries or reused answers. The 138 verdicts agreed across passes. Each pass scored 105/138 across all conditions. The same pairs recur across conditions, so the paired comparisons below are the basis for evaluating catalog evidence. The run took 166.378 seconds in total API call time. All executed prompt hashes matched the frozen schedule.

## Accuracy by condition

Both passes had identical counts. The selected listing field refers to the one designated model-number field for each pair.

| Evidence | Listing field visible | Listing field hidden |
| --- | ---: | ---: |
| Listings only | 15/20 | 17/20 |
| Catalog with number hidden | 16/20 | 17/20 |
| Verified catalog | 14/20 | 16/20 |
| Catalog with sibling number substituted | 5/9 | 5/9 |

| Paired change | Listing field | Eligible | Fixed | Harmed | Unchanged |
| --- | --- | ---: | ---: | ---: | ---: |
| Add verified passage to listings | Visible | 20 | 2 | 3 | 15 |
| Add verified passage to listings | Hidden | 20 | 0 | 1 | 19 |
| Restore number in catalog passage | Visible | 20 | 1 | 3 | 16 |
| Restore number in catalog passage | Hidden | 20 | 0 | 1 | 19 |
| Substitute sibling number | Visible | 9 | 1 | 2 | 6 |
| Substitute sibling number | Hidden | 9 | 0 | 3 | 6 |

Adding the verified passage reduced accuracy by one pair in either listing-field state. The primary catalog-number comparison also lost one correct verdict with the selected listing field hidden. The held-out results provide no support for an overall accuracy benefit on this screened sample. Fourteen of the 20 pairs retain another visible copy of the selected number after the planned removals. The experiment uses a small balanced sample selected for verifiable catalog evidence.

## Joint removal and citations

The joint-only pattern occurred in 0 of 20 repeatable eligible pairs, also 0 of 20 in the full sample. Per pass, the model cited the verified excerpt on 20/20 pairs with the listing field visible and 19/20 with it hidden. With the field hidden, removing the entire verified excerpt changed only one verdict. The citation count measures reported use, and the removal comparison measures verdict changes.

## Examples for the report or demo

| Pair | Product | Observed change |
| --- | --- | --- |
| `test:992:19592` | HP 61 ink combo pack | With the field visible, adding the passage fixed a false non-match. With the field hidden, all three unedited conditions stayed correct. |
| `test:1475:12654` | NETGEAR RangeMax Next notebook adapter | With the field visible, restoring the exact catalog number fixed a false non-match. The verified passage still returned a false non-match when the field was hidden. |
| `test:1225:5261` | Vantec hard drive dock vs. enclosure | In both field states, the verified excerpt turned a correct non-match into a false match. The masked excerpt and listings alone returned the correct verdict. |

## Files

- [Predictions](predictions.csv), [attempts](attempts.jsonl), [run manifest](run_manifest.json), and [run summary](summary.json) contain the execution record.
- [Pair metrics](pair_metrics.csv), [cohort summary](cohort_summary.csv), and [analysis summary](analysis.json) contain the report comparisons. Rebuild them with `python3 -m scripts.analyze_heldout`.
- The local SQLite log at `runs/heldout/evaluation.sqlite3` retains exact prompts and raw replies.
