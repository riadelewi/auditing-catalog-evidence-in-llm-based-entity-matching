# Practice model comparison

We ran both local models on the same 24 questions built from eight practice pairs. The comparison used the fixed prompt and three questions per pair. This screen was used to select the model for the full practice pilot and the held-out audit. [Model-selection plan](../../docs/model-and-prompt-rationale.md#starting-model-and-development-comparison)

## Model selection

Use `qwen3:4b-instruct-2507-q4_K_M`. The baseline selection condition was records only with the listing field visible. The 4B model got **7 of 8** pairs right and the 9B model got **7 of 8** right. The 9B model needed to get at least two additional baseline pairs right, match or exceed the 4B model's number of usable verdicts, and stay within the 600-second inference budget. The 4B score left room for a maximum improvement of one pair. These development results describe the eight practice pairs.

The 4B baseline was correct on 3 of four matches and 4 of four non-matches. For 9B the corresponding counts were 3 of four and 4 of four.

The baseline errors came from different pairs. The 4B model missed the Sony headphones (`valid:1584:11475`) and the 9B model missed the Microsoft Arc Touch Mouse (`valid:1108:10672`). The 9B model got all eight pairs right when the verified catalog was present and the chosen field was hidden. The selection rule uses the visible-field, records-only baseline.

| Practice condition | 4B correct | 9B correct | 4B usable verdicts | 9B usable verdicts |
| --- | ---: | ---: | ---: | ---: |
| Records only, field visible | 7/8 | 7/8 | 8/8 | 8/8 |
| Records only, field hidden | 7/8 | 6/8 | 8/8 | 8/8 |
| Verified catalog, field hidden | 7/8 | 8/8 | 8/8 | 8/8 |

| Metric | 4B | 9B |
| --- | ---: | ---: |
| Usable verdicts | 24 | 24 |
| Actual calls, including any retries | 24 | 24 |
| Total API time in seconds, including initial model load | 15.354 | 45.748 |
| Median question time in seconds | 0.601 | 1.654 |
| Invalid source-ID lists | 0 | 4 |
| Valid nonempty source-ID lists | 24 | 20 |

In the four invalid citation lists, the 9B model returned `[A]` and `[B]` instead of the defined IDs `A` and `B`. All four verdicts counted as usable under the scoring rule.

## Reproducibility

Both models used Ollama 0.40.22 on the same Mac, a fixed JSON schema, temperature zero, seed 6415, a 4,096-token context limit, and a 128-token output limit. The 4B Instruct checkpoint produces direct replies. The 9B request sets thinking to false. Calls were local and sequential. Prompt hashes matched for all 24 questions, and neither run used held-out pairs.

API times exclude checkpoint downloads. The 9B download was active during the earlier 4B calls. We measured times to describe this run and check feasibility.

- [Predictions](predictions.csv) supplies the expected answer, parsed verdict, source IDs, prompt hash, and timing for each of the 48 scheduled questions.
- [Request attempts](attempts.jsonl) preserves each actual attempt and its reply or error.
- [Run manifest](run_manifest.json) names both checkpoints and their digests and records the hardware, request settings, and input checksums.
- [Summary](summary.json) records the comparison counts and selection rule.
