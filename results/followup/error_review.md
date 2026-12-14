# Follow-up error and evidence review

The fuller catalog excerpts helped Qwen recognize true matches in this set. Across all six conditions, Qwen correctly rejected all ten benchmark non-matches. The table uses pass 1. Pass 2 returned the same verdict for every request.

| Prompt | Evidence | Missed matches among true matches | False matches among true non-matches |
| --- | --- | ---: | ---: |
| Original | Listings only | 7/10 | 0/10 |
| Original | Brief catalog | 5/10 | 0/10 |
| Original | Fuller catalog | 4/10 | 0/10 |
| Part numbers first | Listings only | 8/10 | 0/10 |
| Part numbers first | Brief catalog | 8/10 | 0/10 |
| Part numbers first | Fuller catalog | 5/10 | 0/10 |

A missed match is a benchmark Match that Qwen called Non-match. A false match is a benchmark Non-match that Qwen called Match. All ten pairs in each benchmark class had usable verdicts in every condition. The [class error counts](class_errors.csv) include the individual error IDs.

## What the fuller excerpt fixed

The listings were held constant. The brief catalog gave the product identity and a hidden model-number field. The fuller catalog kept those lines and added the specifications shown below. Each row is a benchmark Match and shows a change from Non-match to Match. Request IDs and exact messages for both sides of each comparison are in the [case log](error_review_cases.jsonl).

| Pair | Prompt that improved | Added specifications in source C | Qwen's reported citations, brief → fuller |
| --- | --- | --- | --- |
| F-M0016, Ampad file folders | Original | Assorted one-third-cut tabs, 100 folders, and 11-point stock | A, B, C → A, B, C |
| F-M0014, Apple iPad USB wall adapter | Part numbers first | 10 W output and a six-foot AC extension cord | A, B, C → A, B, C |
| F-M0024, HP Color LaserJet image transfer kit | Part numbers first | Compatibility with the HP Color LaserJet 4650 and a 120,000-page yield | A, B, C → A, B, C |
| F-M0025, Samsung Indigo Blue compact camera | Part numbers first | Indigo Blue color, 14.2 megapixels, 5x optical zoom, and a 2.7-inch LCD | A, B, C → A, B, C |

The Ampad listings already described brown letter-size folders with one-third-cut tabs and a quantity of 100. With the fuller excerpt, the original prompt got the pair right and part numbers first still missed it. For Apple and Samsung, the original prompt was correct even with listings alone. For HP, the original prompt was already correct with the brief excerpt, and Listing B had already mentioned the LaserJet 4650. Several added specifications corroborated visible listing details. The Samsung title in Listing B retained the broader `EC-ST65` family name in all conditions. The designated Indigo Blue SKU and its shortened variant were masked in accordance with the [saved mask plan](../../data/followup/listing_masks.md).

## Harms and unchanged answers

- **Made worse by changing the prompt alone.** With just sources A and B, the original prompt called Apple (F-M0014) and Samsung (F-M0025) Match. Part numbers first called both Non-match. Both configurations reported A and B as citations. Under part numbers first, the brief excerpt left both wrong and the fuller excerpt corrected both. For both prompts, moving from the brief to the fuller excerpt harmed zero previously correct answers.
- **Still wrong with the fuller excerpt.** The TP-Link switch (F-M0019) was a true match that both prompts missed in all three conditions. The listings described 24-port gigabit desktop switches. The fuller excerpt added the auto-negotiating 10/100/1000 Mbps ports and metal enclosure with the designated model number still hidden. In the fuller condition, Qwen reported C under the original prompt and A, B, and C under part numbers first. The catalog was available in both requests and the verdict stayed wrong.
- **Still correct with the fuller excerpt.** The Samsung and Transcend hard drives (F-N0021) were correctly rejected in all six conditions. Both listings described 640 GB drives. Listing A showed a red Samsung USB 3.0 drive and Listing B a black Transcend USB 2.0 drive. The fuller excerpt described the Transcend's 640 GB capacity and USB 2.0 interface. Under part numbers first, Qwen reported A and B with listings alone and A, B, and C with either excerpt. The verdict stayed Non-match.

Four pairs were missed in every condition under both prompts. They were the TP-Link switch, Balt easel, Paper Mate pencil set, and Griffin iPad screen care kit. The original prompt with fuller evidence got one more match right than part numbers first with fuller evidence, because it got Ampad right.

## How the examples were verified

The local execution database matched the frozen messages and visible-source lists for all 240 scheduled requests. The 36 reviewed prompts in the case log cover all six conditions for each of the six examples. Each record includes the exact message, prompt hash, benchmark label, verdict, visible source IDs, and the IDs Qwen returned in its reply. Source A is Listing A, B is Listing B, and C is the catalog excerpt when present. These IDs show what Qwen cited. The replies do not reveal which detail drove a verdict.

The results support the directional hypothesis on this screened sample. Fuller passages cut missed matches from eight to five under part numbers first and from five to four under the original prompt. The sample had ten non-matches and zero false matches in every condition, leaving no observed false matches for the passage to correct. The locations of the listing masks were also associated with the class in this roster. The findings describe these 20 pairs and the one Qwen3 4B checkpoint.

From the repository root, rebuild or check the output with `python3 -m scripts.review_followup_errors` or `python3 -m scripts.review_followup_errors --check`. Add `--database runs/followup/evaluation.sqlite3` to compare every saved message against the local execution database. No model calls are needed.
