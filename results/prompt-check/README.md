# Does the instruction change the decision?

This exploratory check follows the formal [practice pilot](../practice-pilot/README.md). The presentation's slide 7 showed a correct switch from Match to Non-match in all four configurations of the Microsoft Komen and Ruby Pink mouse pair. Slide 9 describes asking for part numbers first. The switch also happened with the excerpt removed, so the slide alone cannot establish a benefit from catalog evidence.

## Method

We reconstructed the instruction because the slides did not include the full prompt. We also tried a separate passage-first instruction. We inserted one of the following additions immediately before the sentence about hidden fields in the [original prompt](../../scripts/preview_prompts.py). The order of the listings and catalog stayed fixed.

**Part numbers first**

> First, compare any visible manufacturer part or model numbers for Listing A and Listing B, checking the catalog excerpt if provided. Then consider the remaining evidence.

**Passage first**

> If a catalog excerpt is provided, first read it and identify the product version it describes. Then compare each listing with that description before deciding.

The comparison uses the saved original pilot as the baseline. Each new prompt received two fresh passes over the same 58 questions on eight practice pairs using the same Qwen3 4B checkpoint and decoding settings. Pass 1 measures accuracy. Pass 2 checks repeatability. Several questions concern each product pair, so the 58 questions are dependent. Only five pairs have an edited excerpt. No held-out pair was queried. These results leave the formal protocol unchanged.

Run `python3 -m scripts.practice_prompt_check --port 11434` with the pilot Ollama server. The runner resumes local logs under `runs/prompt-check/`. Each export folder contains predictions, attempts, settings and a summary for [part numbers first](part-number/) and [passage first](passage-first/).

## Results

| Evidence | Selected listing field | Original | Part numbers first | Passage first |
| --- | --- | ---: | ---: | ---: |
| Listings only | Visible | 7/8 | 7/8 | 7/8 |
| Listings only | Hidden | 7/8 | 8/8 | 8/8 |
| Catalog number hidden | Visible | 6/8 | 6/8 | 6/8 |
| Catalog number hidden | Hidden | 7/8 | 7/8 | 5/8 |
| Verified catalog | Visible | 5/8 | 4/8 | 4/8 |
| Verified catalog | Hidden | 7/8 | 7/8 | 7/8 |
| Edited catalog | Visible | 4/5 | 4/5 | 3/5 |
| Edited catalog | Hidden | 2/5 | 2/5 | 2/5 |
| **Overall** | **Both** | **45/58** | **45/58** | **42/58** |

All 232 new requests returned usable verdicts and valid source lists without retries. Each prompt repeated every verdict on pass 2.

Both additions fixed the Discgear pair with the field hidden and no passage, and introduced a false match for Da-Lite pair N04 with the verified passage and field visible. Passage first also lost M01 with edited evidence and the field visible, and M03 and M04 with both numbers hidden in the selected field and excerpt. All four match pairs retain another visible copy of the identifier.

With the listing field hidden, restoring the number inside the passage fixed two decisions under passage first (5/8 to 7/8). Neither other prompt changed any verdict on that comparison. The difference comes from lower accuracy when the number was masked. The verified passage still scored 7/8 for all three prompts. Adding the whole verified passage to listings alone fixed one and harmed one with the original prompt, and harmed one with each new prompt. Even the conditional passage-first wording changed an answer when no passage was present.

Keep the original prompt for the planned audit. The practice results show sensitivity to wording, with no overall accuracy gain from either addition. They cannot establish how the model internally processed the evidence.
