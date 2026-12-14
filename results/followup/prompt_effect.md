# What the prompt added

Pass 1 is the primary analysis. The [frozen scoring plan](../../docs/followup-run/analysis_plan.md) defines the comparisons. The [condition tables](condition_summary.md) show repeatability in pass 2.

| Comparison | Eligible | Before correct | After correct | Fixed | Harmed | Stayed correct | Stayed wrong | Accuracy change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Listings only, original to part numbers first | 20/20 | 13 | 12 | 1 | 2 | 11 | 6 | -5.0 pp |
| Brief to fuller, original | 20/20 | 15 | 16 | 1 | 0 | 15 | 4 | +5.0 pp |
| Brief to fuller, part numbers first | 20/20 | 12 | 15 | 3 | 0 | 12 | 5 | +15.0 pp |

Both brief-to-fuller rows use pairs with a usable verdict in all four prompt and evidence combinations.
The part-number-first gain minus the original-prompt gain was **+10.0 percentage points**.
The fuller excerpt improved accuracy with part numbers first, and its gain was larger than the original prompt's gain. This supports the directional hypothesis on these pairs.
With the fuller excerpt, the original prompt got 16/20 correct and the part-number-first prompt got 15/20 correct.

## Listings-only changes

- Harmed F-M0014 (Apple iPad USB wall adapter). Verdict changed from Match to Non-match. The benchmark label is Match.
- Fixed F-M0015 (TOPS daily attendance record cards). Verdict changed from Non-match to Match. The benchmark label is Match.
- Harmed F-M0025 (Samsung ST65 compact digital camera, Indigo Blue). Verdict changed from Match to Non-match. The benchmark label is Match.

The [pair-level comparison](prompt_effect_cases.csv) gives the six request IDs and verdicts for each pair. The [summary data](prompt_effect.json) records counts and percentage-point changes.

Rebuild with `python3 -m scripts.compare_followup_prompts` or verify with `python3 -m scripts.compare_followup_prompts --check`.
