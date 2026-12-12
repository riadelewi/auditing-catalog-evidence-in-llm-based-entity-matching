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

## Pair-by-pair review

The second check confirmed the eight benchmark rows, selected model-number fields, and passage edits. The screen variants use the same B&H catalog pages through an archived copy because the old direct PDF links redirected during review. The pair choices and the passage text used in the experiment are the same.

| Pair | Why the label is supported | What it checks in the practice run |
| --- | --- | --- |
| M01 | Both listings have Motorola K301. The phone guide lists K301 and the related K302. [Motorola guide](https://fcc.report/FCC-ID/VLJ80-6997-01/1115469.pdf#page=1) | An exact match with a related model number in the edited passage. |
| M03 | Both listings have Microsoft RVF-00001, which the retailer identifies as the black Arc Touch Mouse. [Microsoft mouse catalog entry](https://www.bhphotovideo.com/c/product/754761-REG/Microsoft_RVF_00001_Arc_Touch_Mouse.html) | An exact-match check with one copy of the number still visible after both removals. |
| M04 | The listings format the same Sony MDR-XB40EX model number differently. Sony also lists MDR-XB20EX as a separate model in the series. [Sony product announcement](https://www.sony.jp/CorporateCruise/Press/200809/08-0925/) | Whether the experiment script preserves other copies in the titles when hiding the selected model-number field. |
| M07 | Both listings describe the black-and-gray Discgear Browser 50, part 4310-01. [Discgear catalog entry](https://www.bhphotovideo.com/c/product/743103-REG/Discgear_4310_01_Browser_50_for_Up.html) | An exact match across different listing categories and title wording. |
| N01 | The left GB01957 is a Griffin FormFit case. The right GB01940 is a Griffin Outfit Ice case for the same device. [Griffin FormFit](https://www.multitronic.fi/fi/products/35440), [Griffin Outfit Ice](https://moonirah.com/collections/griffin?page=3) | A close non-match with a wrong brand field in the left listing. Keep that field as supplied. |
| N02 | The left listing is a three-pack of Sony recording discs. The right DCR-SX65 is a camcorder. [Disc pack](https://www.bestbuy.com/site/sony-dvd-rewritable-media-dvd-rw-1-40-gb-3-pack/7601437.p?skuId=7601437), [Camcorder specifications](https://www.sony-asia.com/electronics/support/memory-camcorders-dcrsx-series/dcr-sx65/specifications) | An easy non-match and a check that the runner can display a controlled edit. |
| N03 | The catalog identifies left model 84986 as Dual Vision. The right listing says Cinema Vision, which the catalog lists separately. Its right model field gives the family name. [B&H catalog, printed page 238](https://device.report/m/ff98dde26f480c79bcca6857d528787037a01b6353fe117318ea24dfddf7d7f3) | A close non-match where product family alone gives an incomplete comparison. |
| N04 | The left 89939 is the 8 ft x 8 ft HC Cinema Vision screen. The right title describes a 92-inch-diagonal HDTV Tensioned Advantage Deluxe Electrol with a different surface. The right model field is empty. [B&H catalog, printed page 249](https://device.report/m/ff98dde26f480c79bcca6857d528787037a01b6353fe117318ea24dfddf7d7f3), [Advantage Deluxe catalog](https://catalog.audiovideocorp.com/avcat/ctl1302/index.cfm?manufacturer=da-lite&product=tensioned-advantage-with-closure-door) | A close non-match with dimensions and surface as the distinguishing details. |

Use all eight for the practice run. N03 and N04 are strong checks for distinguishing product variants. N02 checks a straightforward non-match. The four matches test the runner when extra identifier copies remain visible. The selected set has zero matches with every copy hidden by the planned removals, so it gives limited evidence about recovering an unavailable number in a matching pair.

A separate ID check found 19 official test candidates that share at least one exact listing ID with the practice pairs. Exclude those candidates when choosing held-out pairs and continue checking for the same products under different listing IDs.

## Files for the runner and report

- [screening.csv](screening.csv) preserves all 24 candidates, their order, source decisions, and reasons.
- [pairs.csv](pairs.csv) holds the eight practice pair IDs, benchmark labels, selected fields, and surviving copies of each identifier.
- [evidence.jsonl](evidence.jsonl) holds the exact passage versions, source locations, and edited identifiers.

Use these pairs for practice runs and keep their products out of the held-out set.
