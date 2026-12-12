# Held-out pair screening

The evaluation uses 20 pairs from the official DeepMatcher Structured Walmart–Amazon test split. The split contains 2,049 pairs, including 193 matches and 1,856 non-matches. The evaluation sample is balanced by design. The [benchmark manifest](../benchmark_manifest.json) records file names, download URLs, SHA-256 checksums, and counts for the two listing tables and both candidate splits.

## Selection procedure

1. Read `test.csv` in file order and keep its original line numbers, with the header on line 1. Divide the rows by their supplied labels. Shuffle each class independently with Python's `random.Random(6415).shuffle`, starting a new generator with the same seed for each class.
2. Screen each class in its shuffled order. Keep the first ten usable cases of each class. `M` and `N` numbers in the screening log show the shuffled rank within this split. Use the full `test:left_id:right_id` pair ID as the join key. The practice split has its own screening ranks.
3. Try the left `modelno` field first. Use the right field if the left value is missing, names a product family rather than an exact item, or cannot be verified. Require an independent manufacturer, retailer, or distributor catalog, manual, or datasheet that ties the number to the product. Check both listings against the likely product identity. Leave the listing text and benchmark label as supplied. Check each selected product against the practice and known presentation products.
4. Record any whole copy of the chosen identifier that would stay visible in the five displayed listing fields after hiding that listing field and removing the passage. Compare case-insensitively and allow common separators. Prefix and suffix text attached to a model is tracked only when the model has an identifier boundary. A surviving string is a prompt property. It cannot establish whether the model used the string.
5. Save short source fragments using a product heading, model line, or selected table cells. In the number-hidden passage, replace just the identifier with `[hidden]`. For an edit, choose the first documented eligible sibling in the anchor source's displayed order, using the anchor product family before looking at the other listing. Record the sibling and its location. Hold all other text fixed, even where a sibling code conflicts with a description or size in the excerpt. For example, the edited Epson 60 passage pairs the word “Magenta” with the first related code from the source table, which belongs to the black cartridge. Mark an edit unavailable when the source does not establish a suitable sibling.

Source checks were made on December 12, 2026. No experimental model verdicts were collected or used to select these pairs.

## Overlap and earlier examples

Across the full test split, 19 rows reuse at least one exact listing ID from the eight practice pairs. Four additional rows reuse an ID among the listings screened out conservatively for the presentation examples. The presentation names black LaCie ForMoa model 130935, a black Adesso iPad case, and the Komen and Ruby Pink editions of the Microsoft Wireless Mobile Mouse 4000. The local benchmark has left IDs 10 and 219 and right IDs 729, 2429, 6666, 8696, and 16186 for those products or close color and product variants. No selected row uses these IDs or a practice listing ID. The selected product descriptions and model numbers were also checked for overlap under a different listing ID. The two held-out Da-Lite cases use different products from both practice Da-Lite cases.

The presentation reports an earlier prototype on two pairs. Its slides identify products and one result but do not provide the original run logs or a complete pair roster. The exclusions here cover the identifiable presentation products and the nearby variants listed above. The slides alone cannot establish that every product ever shown to the earlier prototype was excluded.

## Screening results

| Benchmark class | Screened in order | Selected | Source unverified | Other copies still visible | No other copy visible | Edited available |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Match | 13 | 10 | 3 | 9 | 1 | 5 |
| Non-match | 14 | 10 | 4 | 5 | 5 | 4 |
| Total | 27 | 20 | 7 | 14 | 6 | 9 |

The three excluded matches used a Marware case code, a Diaper Dude case code, and a Clingo mount code. The four excluded non-matches had unverified Wintec, GE, Wilson Jones, and Sunpak identifiers. The log records their lookup leads and specific reasons. No candidate in the screened window reused an excluded practice or presentation listing ID. No scanned candidate was rejected on the basis of a model run or because the chosen identifier still appeared elsewhere.

The sole match with no additional visible copy is `test:992:19592`, the HP 61 black and tri-color combo pack. The HP 61 family name stays in the prompt. Specifically, the complete `CR259FN#140` number disappears when the selected right-side field and catalog number are hidden. That case lets us test the effect of showing the exact number under these conditions. The other nine matches retain at least one additional copy. Report both groups with their denominators and treat the one-match subgroup as descriptive. Selection favored items with verifiable sources and balanced the two classes, so the results describe this screened sample.

## Files for the report and runner

- [pairs.csv](pairs.csv) gives the benchmark IDs, supplied labels, precise field and value to hide, surviving field names, and edit availability.
- [evidence.jsonl](evidence.jsonl) gives the exact passage versions, check date, source locator, and replacement or reason no edit was available.
- [screening.csv](screening.csv) gives the complete 27-candidate screening sequence, benchmark line numbers, verification notes, and supporting URLs.
- [protocol.md](../../protocol.md) gives both rosters, prompt conditions, and planned comparisons.
