# Follow-up condition results

Pass 1 reports accuracy on the 20 fresh pairs. Pass 2 repeats the same prompts to check agreement.
The denominators in the accuracy columns count usable verdicts. The agreement denominator counts counterparts usable in both passes.

| Prompt | Evidence | Scheduled per pass | Pass 1 correct / usable | Pass 2 correct / usable | Verdicts repeated |
| --- | --- | ---: | ---: | ---: | ---: |
| Original | Listings only | 20 | 13/20 (65.0%) | 13/20 (65.0%) | 20/20 |
| Original | Brief catalog | 20 | 15/20 (75.0%) | 15/20 (75.0%) | 20/20 |
| Original | Fuller catalog | 20 | 16/20 (80.0%) | 16/20 (80.0%) | 20/20 |
| Part numbers first | Listings only | 20 | 12/20 (60.0%) | 12/20 (60.0%) | 20/20 |
| Part numbers first | Brief catalog | 20 | 12/20 (60.0%) | 12/20 (60.0%) | 20/20 |
| Part numbers first | Fuller catalog | 20 | 15/20 (75.0%) | 15/20 (75.0%) | 20/20 |

The run had 0 missing verdicts. 240 of 240 responses had nonempty, valid source-ID lists. Verdicts agreed for 120 of 120 comparable questions across the two passes.

The [condition summary CSV](condition_summary.csv) separates scheduled, usable, correct, and missing verdicts and gives each citation status for both passes. [Repeatability by condition](condition_repeatability.csv) reports comparable, agreeing, disagreeing, and incomplete counterparts.

Rebuild these tables with `python3 -m scripts.summarize_followup_conditions`. Use `--check` to compare the current exports to the saved tables.
