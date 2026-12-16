# Catalog evidence demo

Open the [local results viewer](http://127.0.0.1:8501) using the [launch instructions](../README.md#open-the-local-results-viewer). Choose the study and product pair given for each use case. Use **Inspect evidence for** to see the inputs for a condition. The table below the evidence shows both saved verdicts and the source IDs Qwen reported.

## Featured cases from the 210-pair replication

Select **210-pair replication** and **Featured cases**. For each pair, switch **Inspect evidence for** between **Brief catalog** and **Fuller catalog** under the same prompt. The table shows listings-only results as well as both saved passes. Select **All 210 pairs** to browse the full roster by product or screening ID.

| Featured case | Pair and benchmark | What to show |
| --- | --- | --- |
| Quality Park mailers | F-N0203, `test:1147:16211`, Non-match | The fuller passage gives dimensions of 11 × 13 × 2 inches. The other listing describes 13 × 16 × 2 inches. Both prompts switch from Match to Non-match. |
| PNY memory cards | F-N0771, `test:2126:17202`, Non-match | The fuller passage repeats the first card's Class 4 rating. The other card is Class 2. Both prompts switch from Non-match to Match. |
| RCA portable DVD players | F-N0264, `test:819:10176`, Non-match | The fuller passage gives a 9-inch screen. The other player has a 7-inch screen. The original prompt switches from Match to Non-match. Part numbers first switches from Non-match to Match. |

These cases are drawn from `uniform-mask-replication-01`. The verdicts shown above repeated in both passes. [Saved pair review](../results/replication/uniform-mask-replication-01/pair_review.csv)

With Ollama stopped, the viewer check verified the displayed input hashes against all 2,520 saved verdicts, exercised all six evidence and prompt selections for each featured case, and opened the full roster and the three earlier studies. Reproduce it with `.venv/bin/python -m scripts.check_replication_viewer`. [Saved validation](replication-run/viewer_validation.json)

## Earlier demo cases

## 1. Fuller evidence recovers a missed match for the Apple adapter

- **Open** Fresh follow-up evaluation → Apple iPad USB wall adapter (`test:345:8386`, screening ID `F-M0014`).
- **Show** the two listings and the benchmark answer **Match**. In the table, compare both prompts across listings only, brief catalog, and fuller catalog. Select **Part numbers first · Brief catalog** and **Part numbers first · Fuller catalog** in turn. The brief excerpt identifies the product. The fuller excerpt keeps the model number hidden and adds 10 W output and a six-foot AC extension cord. [Saved evidence review](../results/followup/error_review.md#what-the-fuller-excerpt-fixed)
- **Why this case** The original prompt already matched the listings. Part numbers first missed the pair with listings alone and with the brief excerpt, then matched it with fuller evidence. The same example shows a cost of changing the prompt alone and a gain from adding detail with that prompt held fixed.

| Prompt | Evidence | Pass 1 | Pass 2 | Saved request number in each pass |
| --- | --- | --- | --- | --- |
| Original | Listings only | Match | Match | q001 |
| Original | Brief catalog | Match | Match | q003 |
| Original | Fuller catalog | Match | Match | q005 |
| Part numbers first | Listings only | Non-match | Non-match | q002 |
| Part numbers first | Brief catalog | Non-match | Non-match | q004 |
| Part numbers first | Fuller catalog | Match | Match | q006 |

Run `followup-evaluation-01`, schedule `followup-01`. Requests use the form `followup-01:p1:q004` and `followup-01:p2:q004`. [Run manifest](../results/followup/run_manifest.json) [Saved verdicts](../results/followup/predictions.csv)

## 2. One catalog number changes the HP 61 verdict

- **Open** Original held-out evaluation → HP 61 black and tri-color ink combo pack (`test:992:19592`).
- **Show** the benchmark answer **Match**. Keep the selected listing field visible and switch **Inspect evidence for** from **Original · Verified catalog · Listing field visible** to **Original · Sibling number substituted · Listing field visible**. The edit changes only `CR259FN#140` to `CZ073FN#140`. The HP source identifies the replacement as a black-only two-pack in the same HP 61 table. [Catalog and replacement record](../data/heldout/evidence.jsonl)
- **Why this case** The original excerpt gave the correct Match and the single-number edit produced a missed match in both passes. The viewer keeps the listings fixed and identifies the edited passage. Qwen reported C in all four replies.

| Catalog version with listing field visible | Pass 1 | Pass 2 | Saved question number in each pass |
| --- | --- | --- | --- |
| Verified | Match | Match | 27 |
| Sibling number substituted | Non-match | Non-match | 29 |

This pair is one of nine eligible for the substitution comparison. [Saved verdicts](../results/heldout/predictions.csv) [Paired results](../results/heldout/cohort_summary.csv)

## 3. A correct C2G verdict holds through both removals

- **Open** Original held-out evaluation → C2G TOSLINK digital audio selector switch (`test:74:2656`).
- **Show** the benchmark answer **Non-match**, the selector switch in Listing A, and the splitter in Listing B. Start with **Original · Verified catalog · Listing field visible**. Then inspect the other three rows in the order below. In the final condition, Listing A's `28734` field is hidden and the verified excerpt containing the same number is absent. The listing titles still describe different products. [Listing snapshot](../data/heldout/viewer_listings.jsonl) [Catalog record](../data/heldout/evidence.jsonl)
- **Why this case** Each removal is visible in the viewer, and the correct Non-match repeats in all four conditions. The selected number has no other visible copy after both removals in this pair. The example illustrates the comparison that found zero joint-only verdict changes across 20 eligible pairs. [Joint-removal analysis](../results/heldout/analysis.json) [Pair-level results](../results/heldout/pair_metrics.csv)

| What changed | Evidence in viewer | Listing field | Pass 1 | Pass 2 | Saved question number in each pass |
| --- | --- | --- | --- | --- | --- |
| Full input | Verified catalog | Visible | Non-match | Non-match | 109 |
| Hide the listing field | Verified catalog | Hidden | Non-match | Non-match | 110 |
| Remove the excerpt | Listings only | Visible | Non-match | Non-match | 105 |
| Remove both | Listings only | Hidden | Non-match | Non-match | 106 |

The HP and C2G cases use the original held-out run, identified by plan SHA-256 `19e00c852e0abc8063d96210d16ad0f5f683da14b5280e052e4daad00b82c2bd` and start time `2026-12-13T22:04:46.191076+00:00`. For each question number, look up both pass rows in the schedule and predictions. [Run manifest](../results/heldout/run_manifest.json) [Original schedule](heldout-run/schedule.csv) [Saved verdicts](../results/heldout/predictions.csv)

## Report screenshot and offline check

[Apple adapter screenshot](figures/demo-apple-adapter.jpg) captures the live viewer with **Part numbers first · Fuller catalog** selected. The pair ID is `test:345:8386` (`F-M0014`) and the run ID is `followup-evaluation-01`. The selected fuller-excerpt requests are `followup-01:p1:q006` and `followup-01:p2:q006`. The 1346 × 1132 JPEG shows both listings, the catalog excerpt and source, the benchmark answer, and all six comparisons. Use it as a figure spanning both report columns so the verdict rows are readable. [Run manifest](../results/followup/run_manifest.json) [Saved verdicts](../results/followup/predictions.csv)

**Figure caption.** Catalog Evidence Audit viewer for a true match in the fresh follow-up. The part-number-first prompt returned Non-match with the brief catalog excerpt and Match with the fuller excerpt in both passes. The fuller excerpt kept the exact catalog model number hidden.

The offline check matched the displayed inputs, benchmark answers, verdicts, and reported citations against the execution logs for all three demo cases. It covered 12 conditions and 24 saved responses. Ollama was off before and after the check.
