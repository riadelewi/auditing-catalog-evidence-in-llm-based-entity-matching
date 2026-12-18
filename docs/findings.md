# Findings for Auditing Catalog Evidence in LLM-Based Entity Matching

## Final 210-pair evaluation

The uniform-mask evaluation used 105 matches and 105 non-matches, none used in the earlier Qwen experiments. Every listing had a hidden model-number field, and known identifiers were removed from listing and catalog text. The previous shortcut based on mask placement scored 105/210 by design.

| Prompt | Listings only | Brief catalog | Fuller catalog | Corrections | New errors | Gain |
|---|---:|---:|---:|---:|---:|---:|
| Original | 153/210 | 157/210 | 168/210 | 25 | 14 | +5.2 pp |
| Part numbers first | 152/210 | 144/210 | 162/210 | 31 | 13 | +8.6 pp |

Corrections, new errors and gains compare brief with fuller entries. The paired 95% confidence interval for the original prompt's gain was −0.6 to +11.0 points. For part numbers first, it was +2.5 to +14.7 points. The primary difference in gains was +3.33 points (95% interval −2.93 to +9.59). Both prompts improved on the sample, but the overall difference remains uncertain.

With fuller entries, the original prompt reduced missed matches by ten and false merges by one. The part-number-first prompt reduced missed matches by 26 but increased false merges by eight. All 1,260 verdicts repeated in the second pass. Eight of 2,520 source-ID lists were invalid, with usable verdicts. Accuracy was calculated from the first pass only.

The results concern one checkpoint and a balanced, selected sample with verified catalog evidence. The catalog lookup used known identifiers, so the study does not measure retrieval quality from incomplete listings. The added specification line may repeat facts already available. The experiment cannot separate the effect of new information from repetition or additional wording.

[Final analysis](../results/replication/uniform-mask-replication-01/analysis.json) · [Setup and case review](replication-run/README.md) · [Selection and limitations](../data/replication/README.md)

## Preliminary held-out evaluation

We tested whether a verified catalog excerpt improved product matching on 20 screened Walmart–Amazon benchmark pairs, with ten matches and ten non-matches. We used the original prompt and a pinned Qwen3 4B checkpoint. Each entry in the table compares the same pairs before and after the specified evidence change. The listing-field state refers to the one designated model-number field for each pair. [Original protocol](../protocol.md) [Paired results](../results/heldout/cohort_summary.csv)

| Paired comparison | Listing field | Correct before → after | Fixed | Harmed | Unchanged |
| --- | --- | ---: | ---: | ---: | ---: |
| Listings only → verified catalog | Visible | 15/20 → 14/20 | 2 | 3 | 15 |
| Listings only → verified catalog | Hidden | 17/20 → 16/20 | 0 | 1 | 19 |
| Catalog number hidden → verified catalog | Visible | 16/20 → 14/20 | 1 | 3 | 16 |
| Catalog number hidden → verified catalog | Hidden | 17/20 → 16/20 | 0 | 1 | 19 |
| Verified catalog → sibling number substituted | Visible | 6/9 → 5/9 | 1 | 2 | 6 |
| Verified catalog → sibling number substituted | Hidden | 8/9 → 5/9 | 0 | 3 | 6 |

Adding a verified excerpt reduced accuracy by **5 percentage points** in either listing-field state. With the field visible, the passage fixed two errors and introduced three. With the field hidden, it corrected zero answers and introduced one error. In that hidden-field condition, restoring the number in an otherwise identical catalog excerpt also reduced accuracy by **5 percentage points**. The Vantec dock versus enclosure (`test:1225:5261`) illustrates the harm. It was a true non-match that Qwen got right with listings alone and called Match after seeing the verified excerpt. [Original predictions and examples](../results/heldout/README.md)

The joint-removal check found **0/20** repeatable pairs where the verdict changed only after removing both the designated listing field and the entire excerpt. Other copies of the designated identifier stayed visible for **14/20** pairs after both removals, limiting what this comparison can say about full identifier removal. With the selected field hidden, Qwen reported citing the verified excerpt on **19/20** cases per pass. Removing the excerpt changed only one verdict. The reported IDs show which sources Qwen cited and leave its reasoning unresolved. [Pair metrics](../results/heldout/pair_metrics.csv) [Citation and repeatability analysis](../results/heldout/analysis.json)

Across both passes we received all 276 requested verdicts, with agreement on all 138 repeated questions. All 276 replies had valid, nonempty source-ID lists. The sibling edit was available for nine pairs, leaving 44 unavailable edit slots across the two passes. There were zero retries and zero reused answers. Total call time was 166.378 seconds. [Original run summary](../results/heldout/summary.json) [Attempt log](../results/heldout/attempts.jsonl)

## Exploratory Sony practice case

We selected the Sony MDR-XB40EX earbuds (`valid:1584:11475`) from the development pairs because Qwen repeatedly missed this true match with listings alone after the designated identifier was masked in both listings. With the original prompt, Qwen still answered Non-match with the brief excerpt or the fuller Sony specifications. With the part-number-first prompt, Qwen answered Non-match for the listings and brief excerpt, then answered Match when the excerpt included the 13.5 mm driver and sensitivity rating. The verdict was Match with the catalog number either hidden or visible, and these results repeated in the second pass. [Sony practice records](../results/practice-missing-number/follow-up/README.md)

This selected example motivated the fresh hypothesis. The brief and fuller Sony excerpts came from different source pages, so the change combined differences in language and detail. The four-pair development run also showed a trade-off. Part numbers first scored 3/4 with listings alone and 3/4 with the fuller excerpt, which corrected Sony and introduced a false match for the Griffin case. [Development run](../results/followup-practice/README.md)

## Preliminary follow-up evaluation

We tested 20 new screened pairs, again with ten matches and ten non-matches, using the same checkpoint. The part-number-first prompt asked Qwen to compare any visible manufacturer part or model numbers before weighing the remaining evidence. Each pair used the same listings and masks in all six conditions. The brief catalog excerpt identified the product and hid the designated model number. The fuller excerpt kept those lines and added verified specifications. Before inference, we set the primary comparison to the brief-to-fuller gain under each prompt on the same pairs with usable verdicts in all four conditions. All 20 qualified. [Frozen scoring plan](followup-run/analysis_plan.md) [Evidence construction](../data/followup/evidence_conditions.md)

| Prompt | Listings only | Brief catalog | Fuller catalog | Brief vs. listings only | Fuller vs. listings only | Brief → fuller |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 13/20 | 15/20 | 16/20 | +10 pp | +15 pp | +5 pp |
| Part numbers first | 12/20 | 12/20 | 15/20 | 0 pp | +15 pp | +15 pp |

Accuracy changes are in percentage points (pp). The fuller excerpt fixed one answer under the original prompt and three under part numbers first, with zero harms in either comparison. The **10-percentage-point difference in observed gains** motivated the larger replication. Both prompts gained three correct answers with fuller evidence relative to listings alone. Changing the prompt alone fixed one answer and made two wrong, a net loss of one correct answer (−5 percentage points). With fuller evidence, the original prompt had the highest absolute score, **16/20 versus 15/20**. [Within-prompt paired outcomes](../results/followup/paired_outcomes.md) [Prompt comparison](../results/followup/prompt_effect.md)

All errors were missed matches. Every condition correctly rejected all ten true non-matches. Fuller evidence reduced missed matches from five to four with the original prompt and from eight to five with part numbers first. For example, the latter prompt missed the HP transfer kit (`F-M0024`) with the brief excerpt and matched it correctly once the excerpt added LaserJet 4650 compatibility and a rated yield of 120,000 pages. The saved requests show what evidence Qwen received and which source IDs it returned. All 240 requests returned usable verdicts and valid, nonempty source lists. All 120 repeat verdicts agreed. [Case review and exact prompts](../results/followup/error_review.md) [Execution record](../results/followup/README.md)

## Scope of the preliminary findings

Both test sets were curated for verifiable catalog evidence and balanced by label. Performance describes these selected pairs and one quantized Qwen3 4B checkpoint. The original and fresh studies used different pairs, masks, and passage constructions, so their accuracy scores do not isolate the effect of any one design change. In the fresh roster, visible listing masks occurred on both sides for nine true matches and zero true non-matches. That pattern could cue the model. Each second pass checked repeatability on the same product pairs and added zero independent test pairs. [Original screening](../data/heldout/provenance.md) [Fresh mask audit](../data/followup/listing_masks.md)

## Post-hoc checks on scale and validity

For a low-cost baseline, we lowercased titles, extracted unique ASCII letter and digit sequences, and divided the number of shared tokens by the number of distinct tokens across both titles. We selected the Jaccard threshold that maximized match F1 on 2,049 validation pairs, preferring higher thresholds on ties. At the resulting cutoff of 7/11, the baseline found 76 of 193 true matches across 2,049 labeled test pairs, with 89 false positives. Its 89.9% accuracy reflects the large number of non-matches. Precision was 46.1%, recall 39.4%, and F1 42.5%. Qwen ran on smaller curated samples. [Reproducible counts](../results/matching_diagnostics.json)

We indexed the smaller catalog by token and unique token count. Each query retrieves titles sharing a token and skips lengths that cannot reach the cutoff. This follows from the upper bound on Jaccard similarity given by the shorter token count divided by the longer. The index scored 6,146,252 of 56,376,996 possible combinations and returned exactly the same 820 pair IDs as exhaustive matching. In one local comparison after tokenization, exhaustive search took 7.17 seconds and indexed search including index construction took 0.92 seconds. The subsequent [three-run benchmark](../results/search_timings.json) gave medians of 7.58 seconds and 0.86 seconds, respectively. [Reproduction instructions](../README.md#reproduce-the-title-search-timings) describe the checks. These times measure candidate search only. Most of the 820 predictions lack benchmark labels. The baseline missed 117 labeled test matches, so using the cutoff as a mandatory filter before Qwen would discard real matches.

On the same 20 fresh pairs, after removing hidden markers from titles, the baseline got 14/20 correct (F1 62.5%). The original prompt with fuller evidence got 16/20 (F1 75%). A diagnostic rule that predicts Match whenever both listings contain a mask got **19/20** using only mask positions. We chose this rule after inspecting the sample. It exposes a shortcut in the design. Qwen's reliance on that cue remains unknown. Each pair kept the same masks across conditions, so a change in mask placement cannot explain within-pair verdict changes.

The brief-to-fuller gain favored part numbers first on three pairs and the original prompt on one, with 16 ties. A post-hoc two-sided exact sign test on the four non-ties gives p = 0.625 under equally likely directions and independent pairs. This tests the direction of pairwise differences. The observed 10-point advantage is preliminary. Both prompts fixed three and harmed zero against listings alone (two-sided exact McNemar p = 0.25 each). Pass 2 contributes no extra observations. These exploratory tests have limited power and the sample was screened.

These diagnostics motivated uniform masking and the larger, prespecified paired evaluation described above.
