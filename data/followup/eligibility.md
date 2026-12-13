# Follow-up sample size and eligibility

## Target and reason

Select **20 fresh pairs**, with **10 matches and 10 non-matches**, from the official Walmart–Amazon test split. The balanced sample gives the two error types equal representation and matches the size of the original held-out evaluation. This is a practical target for manually verifying catalog evidence. Each pair has two prompts and three evidence conditions per pass. At 20 pairs, two passes schedule **240 model calls before retries**.

Treat this as a descriptive follow-up on a screened sample. With 20 usable pairs, one changed verdict moves overall accuracy by five percentage points. The second pass checks repeatability, so the accuracy sample still has 20 product pairs.

## Eligibility rules

A pair qualifies when it passes all five checks.

1. **Fresh pair and products.** Use a pending row from the saved [test split screening order](screening.csv). Check both listing IDs and product identities against the practice set, the completed held-out set, the identifiable presentation examples, and already selected follow-up pairs. Exclude duplicated items even when they appear under different listing IDs.
2. **Credible benchmark label.** Keep the benchmark label as supplied. Verify that a match describes the same exact product version. For a non-match, document a concrete product or version difference and a reason the two listings are plausible alternatives, such as the same family or a narrow category with a shared distinguishing feature or apparent purpose. Exclude unclear or conflicting labels and obvious category mismatches.
3. **Verified catalog entry for one listing.** Select one anchor listing with an exact model or part number. Check that an independent source ties the identifier to the precise product or variant. Prefer the manufacturer's catalog, support page, or manual. A distributor or retailer record can qualify if it independently verifies the exact version. The two benchmark listings and unattributed copies of them are insufficient sources. Save the URL and page or section.
4. **Usable brief and fuller evidence.** The source must support a short product description plus at least one verified detail that adds information about the exact product. The added detail should connect to a product attribute mentioned in a listing or help distinguish the versions under comparison. Driver diameter, capacity, fit, and pack size are examples. Keep the brief excerpt unchanged at the start of the fuller version, use the same language and format, and document which source lines support each added fact. Generic sales language and repeated wording alone are insufficient.
5. **Consistent masking.** Confirm that all visible copies of the designated identifier, including formatting variants, can be masked in both listings and both excerpts while leaving the other wording intact. Keep the same masked listings across the two prompts and all three evidence conditions. Record the exact strings and fields to mask. The remaining text must still describe both products, and the fuller excerpt must still contain a usable verified detail after masking.

## Screening and stopping rules

- Follow the existing seed-`6415` order within each class. Take the next qualifying match, then the next qualifying non-match, and repeat until there are ten of each. Commit accepted pairs to the roster as the classes alternate so overlap decisions follow a recorded order.
- Record each decision in the screening log with a source locator or a reason for exclusion. Use reasons such as prior overlap, unclear label, obvious category mismatch, exact version unverified, insufficient added detail, or incomplete masking. Keep uncertain cases pending while checking sources and resolve them before admitting the pair.
- If fewer than ten genuinely qualify in either class within the documented screening scope, keep the largest balanced subset from the screened candidates. Retain the earliest eligible pairs in each class and record the stopping point, the unused eligible pairs, and the reason for the smaller set. Confirm the final count and save the roster and evidence before inference.
- Choose pairs from source and listing evidence alone. Save all model predictions for after the roster and evidence are frozen. Keep the original 20-pair evaluation and the selected Sony practice case identified separately in the report.

Start at `F-M0005` for matches and `F-N0003` for non-matches. This decision sets the screening rules. The [screening record](README.md) reports which candidates qualified under these rules.
