# Practice model comparison

The comparison uses the eight practice pairs. Each model is scheduled for 24 independent calls, with eight questions under each of three conditions. See the [agreed model selection rule](../../docs/model-and-prompt-rationale.md#starting-model-and-development-comparison).

## Interim result

The 4B run completed on December 12, 2026. The 9B checkpoint download is in progress. The 4B model is the selection under the agreed rule. It classified seven of the eight baseline pairs correctly, which leaves room for a maximum improvement of one pair. Switching to 9B requires an improvement of at least two.

| Practice condition | 4B correct | 4B usable verdicts |
| --- | ---: | ---: |
| Records only, field visible | 7/8 | 8/8 |
| Records only, field hidden | 7/8 | 8/8 |
| Verified catalog, field hidden | 7/8 | 8/8 |

The 4B baseline was correct on three of four matches and four of four non-matches. All 24 verdicts were usable and all 24 source-ID lists were valid. The API calls took 15.35 seconds in total, including initial model load, with a median of 0.60 seconds. The 9B download was active during the 4B calls.

## Reproducibility

The run uses the agreed prompt, a strict JSON schema, temperature zero, seed 6415, a 4,096-token context limit, and a 128-token output limit. The per-model inference budget was set at 600 seconds before inspecting replies. The 4B Instruct checkpoint produces direct replies. The 9B request sets thinking to false. Calls are local and sequential.

- [Predictions](predictions.csv) records each completed question, expected answer, parsed verdict, source IDs, prompt hash, and timing.
- [Request attempts](attempts.jsonl) saves each API attempt and its reply or error.
- [Run manifest](run_manifest.json) records the exact checkpoint, runtime and hardware, request settings, and input checksums.
- [Summary](summary.json) records the current counts.
