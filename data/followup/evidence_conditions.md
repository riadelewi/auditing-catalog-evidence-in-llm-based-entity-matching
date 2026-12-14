# Follow-up evidence conditions

Each of the 20 selected pairs has three saved evidence inputs. The two masked listings are identical across all three.

| Condition | Catalog text |
| --- | --- |
| Listings only | No catalog text |
| Brief catalog | A short English product description and a masked model-number line |
| Fuller catalog | The exact brief excerpt followed by an English specifications line |

The brief and fuller excerpts are controlled paraphrases of the [verified catalog facts](source_verification.md). Each added detail has a fact number and source locator. The fuller excerpts use 36 of the 37 verified details. For the LD ink cartridge, we used the printer compatibility detail and left out the vendor's page-yield estimate.

For the Sunpak filter, the brief has `Product: Sunpak circular polarizing lens filter` and `Model number: [hidden]`. The fuller version adds `Specifications: The filter diameter is 67 mm.` The exact part number stays hidden across both versions. [Kenmore Camera source](https://kenmorecamera.com/sunpak-circular-polarizer-67mm/)

## Files

- [Authored product descriptions and detail selections](excerpt_content.jsonl) record which facts were chosen. Fact numbers are one-based positions in the verified record for that pair.
- [Catalog excerpts and provenance](evidence.jsonl) stores both final excerpts for each pair, the source URL, and locators for added details.
- [Three evidence conditions per pair](evidence_conditions.jsonl) contains all 60 inputs. Only the two listing field groups and the catalog text are intended for model messages. Pair and condition IDs identify records.
- [Build summary and checksums](evidence_summary.json) records input and output hashes. Run `python3 -m scripts.prepare_followup_evidence --check` to reproduce and compare the files.

We checked that each fuller excerpt preserves the complete brief prefix, every added detail maps to a verified fact, and the designated model aliases are absent from the listings and excerpt text. Source URLs, benchmark labels, and screening notes stay outside the input text. The same listing-mask pattern appears in every condition for a given pair. No model calls were made. See the [completed side-by-side input review](input_review.md) for the exact prompt previews.
