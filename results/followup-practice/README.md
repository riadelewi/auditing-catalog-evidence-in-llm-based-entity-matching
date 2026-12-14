# Follow-up runner practice validation

The practice run used the saved Qwen3 4B checkpoint, both approved instruction variants, and the same three evidence conditions planned for the follow-up. We used the previously discussed Motorola and Sony matches and the first two non-matches from the original practice roster, Griffin cases and Sony Handycam media versus a camcorder. The known labels, sources, and mask metadata stayed outside model messages. These are four development pairs.

## Runner checks

All 48 live practice requests returned usable verdicts with valid source-ID lists. There were no retries. All 24 verdicts matched their counterparts in the second pass. The live run used a separate practice database at `runs/followup-practice/practice.sqlite3`. The fresh follow-up database remained at 240 pending requests and zero attempts.

Offline tests also covered malformed JSON, invalid and missing source IDs on usable verdicts, valid empty lists, temporary failure with a single retry, a permanent API error, interruption and resume, and traceable exports. The runner rejected a simulated checkpoint mismatch before generation.

## Practice findings

Each cell gives correct verdicts out of four pairs in pass 1. The pass 2 counts were identical.

| Prompt | Listings only | Brief catalog | Fuller catalog | Net change, brief to fuller |
| --- | ---: | ---: | ---: | ---: |
| Approved | 3/4 | 3/4 | 2/4 | −1 pair |
| Part numbers first | 3/4 | 2/4 | 3/4 | +1 pair |

The brief-to-fuller comparison moved in the hoped-for direction. Under the part-number-first prompt, the fuller excerpt corrected the Sony and Motorola verdicts and made the Griffin verdict wrong. Under the approved prompt, it made the Griffin verdict wrong and corrected none. The part-number-first improvement partly recovered a Motorola error that appeared only with the brief excerpt.

Against listings alone, the part-number-first prompt with fuller evidence tied at 3/4. It fixed the Sony error and introduced the Griffin false match. The Sony case helped motivate the follow-up and was deliberately included here. These comparisons guide the study and remain exploratory. They do not validate a benefit on fresh pairs.

## Saved files and commands

- [Predictions](predictions.csv) and [attempt logs](attempts.jsonl) record all 48 requests.
- [Practice evidence](practice_inputs.jsonl) and [exact practice prompt inputs](prompt_preview.jsonl) record the test material.
- [Run manifest](run_manifest.json), [run summary](summary.json), and [paired analysis](analysis.json) record the settings, counts, and comparisons.

Use `python3 -m unittest discover -s tests -p test_followup_practice.py -v` for the simulated failure checks. With the confirmed local server running, `python3 -m scripts.run_followup_practice run` runs or resumes only the practice cases. Use a new practice database path with `--database` and a new export folder with `--output` for a fresh reproduction.
