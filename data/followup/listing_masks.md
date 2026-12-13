# Follow-up listing masks

We checked all five displayed fields in both listings for each of the 20 follow-up pairs. We replaced 41 appearances of the designated model number with `[hidden]` in 38 fields. This covered 22 appearances in model fields and 19 in titles. The other 162 displayed fields stayed unchanged. Brand, category, price, and blank fields remained as supplied.

| Benchmark class | Both sides changed | One side changed |
| --- | ---: | ---: |
| Match | 9 | 1 |
| Non-match | 0 | 10 |

The mask applies to the designated identifier and its reviewed aliases, including differences in case and separators and the recorded retailer-prefixed codes. Distinct identifiers from the opposing product remain visible. For example, the Gear Head comparison masks `MP2500PUR` while retaining the different `MP2300BLK`. The Samsung camera keeps the broader `EC-ST65` family name while masking the full and shortened Indigo Blue SKUs.

The pattern of visible masks is associated with the benchmark label in this roster. The model could pick up that cue when deciding from the listings. Record this limitation when interpreting accuracy. The same masked listings are used in every follow-up condition for a pair.

## Saved files and checks

- [Masked listings](masked_listings.jsonl) contains one row per pair and the five display fields for each side. Use these listing fields when constructing prompts.
- [Mask audit](listing_mask_audit.jsonl) records every changed field, original string, replacement, and zero-based character spans before and after masking. The audit values and benchmark labels stay outside the model messages.
- [Mask summary](listing_mask_summary.json) gives counts and checksums for the inputs and generated files.

From the repo root, run `python3 -m scripts.prepare_followup_masks --check` to verify that the exports rebuild exactly from the saved plan and benchmark files. An independent replay applied the logged spans back to the original fields and reproduced all 200 displayed fields. The normalized scan found no surviving copy of any designated identifier. The roster and source records stayed unchanged. No model calls were made.
