# Task 4.5.3 — Uniform masking replication

We prepared 105 matches and 105 non-matches from the Walmart–Amazon test split for the [paired comparison](../../docs/replication-plan.md). No Qwen verdicts were collected or used to choose cases.

## What the files contain

- [pairs.csv](pairs.csv) holds the 210 benchmark answers and the original test file line numbers. Treat this as scoring data.
- [inputs.jsonl](inputs.jsonl) holds the two masked listings and two catalog versions. Keep the pair ID outside the prompt. Use a randomized request schedule because the roster alternates classes.
- [sources.csv](sources.csv) holds source records for selected and additional candidates. Join by screening ID. The model must never see this table. It contains the real codes, title variants, URLs, source headings, the listing each source describes, and the fact added to the fuller excerpt.
- [screening.csv](screening.csv) covers the 1,889 previously pending rows. The first recorded exclusion takes priority. The status no_approved_source includes unreviewed rows and searches without an accepted source. It does not imply an exhaustive search or that a catalog entry cannot exist.
- [page_checks.csv](page_checks.csv) records direct code checks for 210 selected products. The first review confirmed 135. On 16 December 2026 the remaining 75 were checked against page or PDF text and the supplied detail. Of those, 51 used the original URL and 24 used a corroborating page. Use verified_url for the direct evidence and url for the original search record. The page_code column preserves spelling before normalization. For example, the [Panasonic parts index](https://www.tamayatech.com/partsindex/panasonic_010.htm) identifies KX-FATC506 as cyan toner for both listed printers in F-N0065. The 135 earlier checks were not repeated. Direct checks establish model identity for the catalog anchor. They do not independently establish the benchmark verdict or constitute a second review of every specification.
- [audit.json](audit.json) records counts and file hashes. Run `python3 -m scripts.prepare_replication --check` from the repository root with the original benchmark files present. Omit `--check` to rebuild. Run `python3 -m unittest discover -s tests` to check the saved files.

For F-M0111, the original search pointed to an Antec datasheet with a temporary download query that expired in October 2025. The source tables retain the original resource path with that query removed. The corroborating Office Depot page remains in `verified_url`. This correction changed only the source-table and audit hashes. The roster, masked inputs, schedule and all 2,520 request payloads remain identical to the completed run. The saved run manifest retains its original audit hash and the analysis accepts this specific metadata correction.

## Selection and limitations

Candidates were considered in saved class rank order among those with recorded evidence, with matches first because they were scarce. Catalog searches were selective, including a focus on similar-brand non-matches with model numbers. This is a balanced sample with available evidence. It cannot estimate the natural match rate or catalog coverage. The benchmark supplies the answer. The catalog describes one product and cannot by itself verify both listings.

We excluded repeated listing IDs, normalized full titles and recorded model codes across pairs and earlier practice, held-out and follow-up sets. We also screened reviewed aliases across selected pairs. These checks reduce reuse. Unrecorded aliases or correlated products in one family may remain. Independence is a working assumption.

The catalog lookup used the unmasked model number, usually from the left listing (207 left and 3 right). The brief excerpt names the product. The fuller version adds a paraphrased specification, use or feature. Some details repeat visible information. The experiment measures what happens when evidence is supplied, without testing automatic retrieval. Sources include manufacturers, retailers and product manuals. We matched codes ignoring punctuation, spacing and case in 197 search headings and 13 indexed text snippets. Headings may be shortened. Sources can change and the repository does not archive full pages.

Both listings always show one hidden model field. The same recorded codes and aliases are removed from descriptive fields regardless of the benchmark answer. The catalog hides its model field too. For example, F-M0160 removes both the Logitech part number and the shorter webcam code. Product families, compatibility references and technical standards may remain. The old rule of predicting a match whenever both fields are hidden now gets exactly 105 of 210 right. This removes that shortcut without ruling out every other possible cue.

The earlier 48 Qwen examples stay separate. Report actual usable pairs after inference, and retain missing outcomes in the run log. The planned sample size alone says nothing about which prompt will perform better.
