# Practice pair screening

The first screening window produced eight practice pairs, four matches and four non-matches. The eligibility counts describe the availability of catalog evidence in this window.

## How the pairs were selected

Use the official DeepMatcher Structured Walmart–Amazon validation file, `valid.csv`, from the [benchmark distribution](https://pages.cs.wisc.edu/~anhai/data1/deepmatcher_data/Structured/Walmart-Amazon/exp_data/). The [benchmark manifest](../benchmark_manifest.json) pins its checksum and the two listing files.

Read the validation rows in file order and keep their original line numbers, with the header on line 1. Split the rows by label. Shuffle each list independently with Python's `random.Random(6415).shuffle` and screen its first 12 entries. Label 1 means match and label 0 means non-match. Select the first four usable cases in each class.

Try the left listing first. Try the right if the left lacks a verifiable model number. Require the listing's model-number field and an independent catalog or manual that identifies that product. Compare whole identifiers, allowing for case and common separators. Record the source and every surviving copy of the number in the displayed listing fields. Keep the benchmark label and listing fields as supplied.

The screening log distinguishes a confirmed source, an unverified source, a missing or non-specific model field, and a catalog conflict with the benchmark label. Source checks were made on December 12, 2026.

## Results

| Benchmark class | Screened | Usable | Selected | Usable reserves |
| --- | ---: | ---: | ---: | ---: |
| Match | 12 | 9 | 4 | 5 |
| Non-match | 12 | 10 | 4 | 6 |
| Total | 24 | 19 | 8 | 11 |

Two matches could not be verified from an independent source. One other match used different TP-Link model numbers. The manufacturer distinguishes the wireless TL-SC3171G from the TL-SC3171, so that pair was left out of the practice set and its supplied label was preserved in the log. Two non-matches lacked an exact model-number field. [TP-Link installation guide](https://static.tp-link.com/resources/document/TL-SC3171_V1_QIG_7106503246.pdf#page=1).

| Screening ID | Benchmark answer | Chosen product and model | Edited passage |
| --- | --- | --- | --- |
| M01 | Match | Motorola cordless phone, `K301` | `K302` |
| M03 | Match | Microsoft Arc Touch Mouse, `RVF-00001` | Unavailable |
| M04 | Match | Sony in-ear headphones, `MDR-XB40EX` | `MDR-XB20EX` |
| M07 | Match | Discgear Browser 50, `4310-01` | Unavailable |
| N01 | Non-match | Griffin FormFit case, `GB01957` | Unavailable |
| N02 | Non-match | Sony 8 cm rewritable discs, `3DPW30R2H` | `DPW30R2H` |
| N03 | Non-match | Da-Lite Tensioned Cosmopolitan Electrol screen, `84986` | `84974` |
| N04 | Non-match | Da-Lite Tensioned Advantage Electrol screen, `89939` | `89934` |

All four selected matches still expose the anchor number in the opposing listing even when the selected field and the catalog are removed. The Sony headphones also repeat it in the anchor title. For those cases, describe the intervention as hiding one field and one passage. The four selected non-matches have no other whole copy of the anchor number in the displayed records. The Griffin pair's left brand field says Arkon. Its code and title match the Griffin catalog, and the discrepancy is recorded in the log. [Griffin catalog entry](https://www.multitronic.fi/fi/products/35440).

Each verified passage uses short catalog or manual fragments. For tables, the excerpt joins the product heading and relevant cells. The number-hidden version changes only the anchor identifier to `[hidden]`. The edited version replaces it with the first eligible related model in the source's displayed order, chosen from the anchor product and catalog. Five pairs have a documented edit. The other three have an unavailable edited condition. The Sony headphones use the original Japanese catalog wording.

## Files for the runner and report

- [screening.csv](screening.csv) preserves all 24 candidates, their order, source decisions, and reasons.
- [pairs.csv](pairs.csv) holds the eight practice pair IDs, benchmark labels, selected fields, and surviving copies of each identifier.
- [evidence.jsonl](evidence.jsonl) holds the exact passage versions, source locations, and edited identifiers.

Use these pairs for practice runs and keep their products out of the held-out set.
