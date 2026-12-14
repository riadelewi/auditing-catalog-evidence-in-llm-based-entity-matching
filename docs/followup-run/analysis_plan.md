# Follow-up scoring and comparison plan

This plan is fixed before generation on the 20 fresh pairs. The test uses the [frozen roster and evidence](../../data/followup/frozen_inputs.json), the [two-pass schedule](schedule.csv), and the [Qwen3 4B settings and the two exact prompts](settings.json). The fresh set contains ten matches and ten non-matches. Each pass schedules six questions per pair, for 120 requests per pass and 240 total before retries. Pass 1 is the primary analysis. Pass 2 checks repeatability.

## Primary comparison

The follow-up hypothesis is that adding verified product details improves accuracy more under the **part-number-first prompt** than under the **approved prompt**.

1. In pass 1, find the pairs with a usable verdict in all four cells formed by the two prompts and the brief and fuller catalog conditions. Use that same set of pairs for both prompts.
2. For each prompt, mark each verdict right or wrong using the benchmark label. Count cases that the fuller excerpt fixed, harmed, left correct, or left wrong compared with the brief excerpt.
3. Compute each prompt's fuller-minus-brief gain as `100 × (fixed − harmed) / eligible pairs`. This is the change in accuracy in percentage points. Record the eligible count out of 20.
4. Subtract the approved prompt's gain from the part-number-first prompt's gain. The resulting difference shows how much more the added catalog detail helped under part-number-first. Report both underlying gains and the difference.

The hypothesis gets the directional result we hoped for if the part-number-first gain is positive and larger than the approved prompt's gain. If the difference favors part-number-first while its own gain is zero or negative, report a relative advantage without an accuracy improvement. A tie or a difference favoring the approved prompt gives no support for the directional hypothesis in this run. If the shared eligible set is empty, mark the primary comparison unavailable.

## Secondary comparisons

- For each of the six pass 1 conditions, report the number correct, the number with usable answers, and the number scheduled. Accuracy is correct divided by usable answers. Leave accuracy unavailable when there are zero usable answers.
- Within each prompt, compare listings only with brief catalog, listings only with fuller catalog, and brief with fuller. Use the pairs with usable verdicts on both sides of each individual comparison. Report fixed, harmed, stayed correct, and stayed wrong, with the eligible count. The brief-to-fuller count here can use more pairs than the primary shared-set comparison if coverage differs.
- Compare the two listings-only conditions on the same eligible pairs. This shows what changed with the prompt alone.
- A positive brief-to-fuller result addresses the value of **adding detail to an existing excerpt**. To judge whether providing a fuller passage helps relative to **no passage**, use the separate listings-only-to-fuller comparison under the same prompt. Report ties and harmful changes.
- Describe false matches among true non-matches and false non-matches among true matches, with class-specific counts and denominators. Inspect examples from saved records and identify the evidence shown for each example. Report source IDs as the model's stated citations.

| Paired outcome | Before | After |
| --- | --- | --- |
| Fixed | Wrong | Right |
| Harmed | Right | Wrong |
| Stayed correct | Right | Right |
| Stayed wrong | Wrong | Wrong |

## Scoring, failed requests, and repeats

- A verdict is usable when the saved parser yields exactly `Match` or `Non-match`. Compare that value with the supplied benchmark label. Keep the label fixed for the fresh roster.
- A valid verdict remains usable if cited IDs are missing or invalid. Track valid nonempty lists, valid empty lists, missing or invalid lists, unreadable replies, and request failures separately. Only a displayed source qualifies. `A` and `B` are the two listings. `C` is available only when a catalog excerpt is shown.
- A failed request without a verdict, an unreadable reply, or an invalid verdict counts as missing for the accuracy and paired analyses. Keep the scheduled row and report coverage. The existing runner retries a temporary connection or timeout failure once. Keep every attempt in the log. Do not replace missing verdicts with guesses or with the second-pass answer.
- Validate the export against the saved schedule by request ID, pass, pair, prompt, evidence condition, visible IDs, and prompt hash. Report pending and failed rows, attempts, retries, and interrupted attempts separately. Use completed terminal requests for the analysis, with their recorded verdicts or missing status.
- To check repeatability, align the two passes by pair, prompt, and evidence condition, using the identical saved prompt hash. Count agreements and disagreements among counterparts with usable verdicts in both passes, and report that denominator out of 120. Also report how many lack a verdict in either or both passes. Retain the original pass 1 score for disagreements.

## What to claim

Keep the original 20-pair study, exploratory Sony practice example, and fresh follow-up results identified separately. Interpret the follow-up descriptively for this screened sample and this model. The balance of two label classes does not represent the benchmark's underlying class distribution. In the fresh roster, masks appear on both listings for nine of ten matches and zero of ten non-matches. That pattern can be a cue in the listings, so keep it visible as a limitation. Each pair uses identical listing masks across all six conditions. The second pass repeats queries on the same pairs and adds no new product pairs.
