# Follow-up on harder practice pairs

We started with Discgear because the earlier practice pilot misclassified it using listings alone when only one model field was hidden. After masking all three copies of its part number, the listings-only verdict became correct. We then checked the rest of the practice roster under the same conditions. The Sony earbuds had a repeatable listings-only error and became the candidate for a follow-up using stronger source context.

## Practice screen with the approved prompt

All visible copies of the designated target identifier were masked in the listings. For Sony, this also covered the unhyphenated spelling of its model number. Other text was kept fixed. Each entry is the verdict in both passes. The Motorola row uses the earlier identical setup.

| Practice pair | Benchmark | Listings only | Original catalog with number hidden | Original verified catalog |
| --- | --- | --- | --- | --- |
| Motorola K301 | Match | Match | Match | Match |
| Microsoft Arc Touch | Match | Match | Non-match | Non-match |
| Sony MDR-XB40EX | Match | Non-match | Non-match | Non-match |
| Discgear Browser 50 | Match | Match | Match | Match |
| Griffin cases | Non-match | Non-match | Non-match | Non-match |
| Sony Handycam media and camera | Non-match | Non-match | Non-match | Non-match |
| Da-Lite N03 screens | Non-match | Non-match | Match | Match |
| Da-Lite N04 screens | Non-match | Non-match | Non-match | Non-match |
| Correct verdicts | | 7/8 | 5/8 | 5/8 |

The Microsoft listings-only reply cited a source ID that was absent in both passes. We kept the valid match verdict under the original scoring rules. The verified catalog fixed zero pairs and harmed two in this screen.

## Sony case with fuller evidence

The original excerpt came from [Sony Japan's announcement](https://www.sony.jp/CorporateCruise/Press/200809/08-0925/) and gave the product type and model. For the follow-up, we summarized the model heading and two product attributes from [Sony UK's specifications](https://www.sony.co.uk/electronics/support/wired-headphones-in-ear/mdr-xb40ex/specifications). The 13.5 mm driver connects to Listing B's description and the sensitivity rating relates to the wording in both listings. The source summaries differed in language and detail, so the comparison does not isolate either property. Inside each pair of catalog conditions, only the model number was removed or restored.

We tested the approved and previously developed part-number-first instructions against both excerpts, holding the listings, model, response format, and decoding settings fixed. Each row repeated exactly on the second pass.

| Prompt | Catalog source | Listings only | Number hidden in catalog | Verified catalog |
| --- | --- | --- | --- | --- |
| Approved | Original brief excerpt | Non-match | Non-match | Non-match |
| Approved | Fuller Sony specifications | Non-match | Non-match | Non-match |
| Part numbers first | Original brief excerpt | Non-match | Non-match | Non-match |
| Part numbers first | Fuller Sony specifications | Non-match | Match | Match |

This gives a repeatable correction for one true match using the combination of the part-number-first instruction and the fuller specifications. The verdict also improved with the model number hidden in that excerpt, so restoring the number had no additional effect in this example. The screen and follow-up used practice pairs only. A fresh test would be needed to estimate whether the combination helps across matches and non-matches.

The JSON files record exact prompts, masks, raw replies, and source details for all 60 new calls. All 60 produced usable verdicts and 58 had valid source IDs. The original [Motorola experiment](../experiment.json) contains the six earlier calls. Reproduce a case with `python3 -m scripts.practice_missing_number --pair valid:1584:11475 --prompt part-number --catalog sony-specifications`. Add `--run` to send the requests to the local Ollama server.
