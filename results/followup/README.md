# Fresh follow-up execution record

Both passes of the 20-pair follow-up ran with the frozen Qwen3 4B checkpoint, the approved and part-number-first prompts, and the three evidence conditions. Each pass made 120 fresh requests. The exports contain all 240 verdicts with valid source IDs. There were zero retries or missing verdicts. All 120 verdicts agreed across passes.

| Pass | Scheduled | Usable | Missing | Request time |
| --- | ---: | ---: | ---: | ---: |
| 1 | 120 | 120 | 0 | 74.367 seconds |
| 2 | 120 | 120 | 0 | 77.295 seconds |

The execution check matched every exported request ID, prompt hash, condition, and visible-source list to the frozen schedule. It also matched every exported verdict and citation status to the raw reply. The local Ollama log independently shows 240 generation requests.

## Headline comparison from pass 1

The [report-ready condition tables](condition_summary.md) give all six accuracies, coverage and citation checks, and repeatability by condition. The [paired outcomes](paired_outcomes.md) show which individual pairs were fixed, harmed, or unchanged for every evidence comparison. The [prompt comparison](prompt_effect.md) measures the effect of changing the prompt with listings alone and compares the two gains from fuller evidence. The [error and evidence review](error_review.md) breaks down mistakes by benchmark class and traces examples to the exact model messages.

The [frozen scoring plan](../../docs/followup-run/analysis_plan.md) uses the same pairs with usable brief and fuller answers under both prompts. All 20 qualified.

| Prompt | Listings only | Brief catalog | Fuller catalog | Brief-to-fuller change |
| --- | ---: | ---: | ---: | ---: |
| Approved | 13/20 | 15/20 | 16/20 | +5 percentage points |
| Part numbers first | 12/20 | 12/20 | 15/20 | +15 percentage points |

The added details fixed one answer under the approved prompt and three under the part-number-first prompt. Neither brief-to-fuller comparison harmed a previously correct verdict. The gain was 10 percentage points larger with part-number-first, the direction specified in the frozen hypothesis. Fuller evidence also helped relative to listings only under both prompts. The approved prompt with fuller evidence had the highest single-condition accuracy, at 16/20.

These results describe the 20 screened pairs and the one checkpoint used. Nine matches and zero non-matches had masks on both listings. The pattern stays fixed within a pair across all evidence conditions and could cue the model.

## Saved records

- [Predictions](predictions.csv) and [attempt log](attempts.jsonl) contain all 240 parsed and raw results, including source IDs, call times, and status.
- [Run manifest](run_manifest.json) identifies the exact settings and schedule. [Run validation](run_validation.json) records completeness, repeatability, timing, and file hashes.
- From the repository root, run `python3 -m scripts.verify_followup_run` to check the saved exports. Exact messages are reconstructible from the frozen previews and bindings by prompt hash. The local SQLite log remains under `runs/followup/`.
