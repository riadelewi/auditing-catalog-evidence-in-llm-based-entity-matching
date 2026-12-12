# Auditing Catalog Evidence in LLM-Based Entity Matching

This Milestone 1 protocol fixes the practice and held-out rosters and the planned comparisons before the experiment. Milestone 2 will record the exact model version and digest, prompt and JSON schema, sampling settings, and run and scoring rules. The [benchmark manifest](data/benchmark_manifest.json) identifies the exact source data.

The [Milestone 2 model and prompt plan](docs/model-and-prompt-rationale.md) records the agreed prompt and selection rule. The [practice-only model comparison](results/model-comparison/README.md) selected `qwen3:4b-instruct-2507-q4_K_M` for the formal two-pass practice pilot.

## Milestone 2 configuration

The [completed practice pilot](results/practice-pilot/README.md) passed the handout's completion check with all eight practice pairs complete. Use the same [agreed prompt](docs/model-and-prompt-rationale.md#agreed-prompt) and the [pilot settings](results/practice-pilot/run_manifest.json) for the held-out audit. The manifest pins the 4B model digest, Ollama 0.40.22, temperature zero, seed 6415, a 4,096-token context limit, a 128-token response limit, and the JSON schema. The held-out roster and catalog text are pinned in the input checksums below.

Score `Match` and `Non-match` against the supplied labels. Keep a valid verdict when its source list is missing or invalid, and record the citation status separately. Count an unparseable reply or invalid verdict as missing. Retry a temporary connection failure once and keep each attempt in the log. Count unavailable edits separately from failed requests.

## Pair rosters

| Split | Match IDs | Non-match IDs |
| --- | --- | --- |
| Practice | `valid:838:715`, `valid:1108:10672`, `valid:1584:11475`, `valid:1083:20644` | `valid:2507:5037`, `valid:2031:21740`, `valid:814:4722`, `valid:278:16909` |
| Held-out | `test:903:16989`, `test:630:12817`, `test:1484:15558`, `test:992:19592`, `test:784:21196`, `test:39:10872`, `test:1632:20070`, `test:1475:12654`, `test:1107:12700`, `test:428:6990` | `test:1242:8450`, `test:1295:20642`, `test:195:539`, `test:625:18507`, `test:1933:21961`, `test:74:2656`, `test:1656:797`, `test:41:8856`, `test:1225:5261`, `test:887:16320` |

The [practice screening record](data/practice/provenance.md) and [held-out screening record](data/heldout/provenance.md) document selection and evidence. Look up the listings and passages using the full pair ID. Each split's `pairs.csv` supplies the chosen listing field and all other fields where the number remains visible. Its `evidence.jsonl` supplies the prompt text for each catalog version. Keep benchmark labels, source verification notes, URLs, and edit details in the experiment records and out of the prompts.

## Questions to run

Show both listings in a fixed order. Display the title, category, brand, model number, and price consistently. In half the questions hide just the designated `modelno` value with `[hidden]`. Leave the other listing fields as supplied. Cross the two field states with the following four catalog conditions.

| Catalog condition | Prompt evidence |
| --- | --- |
| Records only | Both listings, with the field visible or hidden as scheduled. |
| Catalog number hidden | Both listings and the catalog excerpt with its model number replaced by `[hidden]`. |
| Verified catalog | Both listings and the verified catalog excerpt. |
| Edited catalog | Both listings and the catalog excerpt with one documented sibling number substituted. |

Use the same prompt and response format for every condition. Ask for a Match or Non-match verdict and the short IDs of displayed sources the model says it used. Check cited IDs against that question's visible sources and record citation status separately from the verdict.

Run two fresh passes using the same inputs and settings. Skip the two Edited questions per pass for each pair without a documented replacement. The 8 practice pairs, including 5 with an edit, schedule 58 questions per pass and 116 across both passes. The 20 held-out pairs, including 9 with an edit, schedule 138 questions per pass and 276 across both passes. Each count precedes retries.

## Comparisons to report

1. **Showing the verified catalog number.** Use pass 1 to compare Verified catalog with Catalog number hidden when the chosen listing field is hidden in both. Count wrong to right, right to wrong, stayed right, and stayed wrong among pairs with both verdicts. Repeat the comparison with the field visible as a secondary check. Identify the pairs with other visible copies of the number.
2. **Removing the listing field and the entire excerpt.** Compare Verified catalog with the field visible, Verified catalog with the field hidden, Records only with the field visible, and Records only with the field hidden. Count a joint-only change when the two single removals leave the original verdict the same and removing both changes it. Count the pattern as repeatable when all four verdicts are available in both passes and agree across passes. Give the count over both the eligible repeatable pairs and the full held-out set. Record incomplete or unstable cases.
3. **Trying the sibling number.** Compare Verified catalog with Edited catalog for pairs where both replies are usable in the same pass and field state. Report how many qualify and count better, worse, and unchanged outcomes. Track unavailable edits separately from missing or failed responses.
4. **Checking citations and cost.** Compare the model's reported source IDs with verdict changes after hiding evidence. Count valid empty, missing, and invalid citation lists separately. Manually verify the displayed source text for cases used in the report. Count fresh calls, retries, reused answers, and time. The joint-only check adds one question per pair per pass to the three-question check that makes only the single removals.

Use practice pairs to test the runner. Before starting the held-out runs, record the final Milestone 2 settings and verify the input checksums. State each comparison's actual denominator and report the duplicate-identifier limitation from the [held-out screening record](data/heldout/provenance.md).

## Milestone 1 input checksums

| Input | SHA-256 |
| --- | --- |
| [Practice pairs](data/practice/pairs.csv) | `13df0ac2983dc3d41a20847467fd8a6ebad310c467e8fc3b65d7058ad6ba4f64` |
| [Practice passages](data/practice/evidence.jsonl) | `db6c856512c879ac4887b72b61ae9a6bd113bfee3d10913f8b44c77c1c173ec5` |
| [Held-out pairs](data/heldout/pairs.csv) | `58b643633c223bd9ef3575ad2145df8f16f0f8d15a19e4682dd085b77cb99295` |
| [Held-out passages](data/heldout/evidence.jsonl) | `414c6e63c8dc9d2aa24eccaa90d66fd3a1e4a668044db48380dfc8185728f95f` |
