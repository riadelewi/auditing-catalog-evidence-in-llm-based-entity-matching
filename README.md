# Auditing Catalog Evidence in LLM-Based Entity Matching

This study examines how external catalog specifications and prompt wording affect product matching with Qwen3 4B Instruct. The final evaluation uses 210 distinct Walmart–Amazon benchmark pairs (105 matches and 105 non-matches), with model numbers masked in both listings. Each pair was evaluated under two prompts and three evidence conditions. A second pass repeated the same requests in a different order.

## Main results

| Prompt | Listings only | Brief catalog | Fuller catalog | Brief-to-fuller gain |
|---|---:|---:|---:|---:|
| Original | 72.9% | 74.8% | 80.0% | +5.2 points |
| Part numbers first | 72.4% | 68.6% | 77.1% | +8.6 points |

Fuller entries improved accuracy with both prompts on this sample. The difference in gains was 3.3 percentage points (95% confidence interval −2.9 to +9.6). The evidence is inconclusive about which prompt benefits more. The original prompt achieved the highest absolute accuracy. All 1,260 first-pass verdicts repeated in pass 2.

See the [results and limitations](docs/findings.md), [paired analysis](results/replication/uniform-mask-replication-01/analysis.json) and [experiment design](docs/replication-plan.md).

## Open the local results viewer

Use Python 3.11 or newer. Set up the viewer once from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-viewer.txt
```

Launch the viewer from the same directory.

```sh
.venv/bin/python -m streamlit run viewer.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open [the local viewer](http://127.0.0.1:8501). The default study is the [210-pair replication](docs/replication-run/README.md#results-and-pair-review). Start with a featured case or select **All 210 pairs** to browse the full roster. Use the study picker for the earlier runs. The page reads the committed [original evaluation](results/heldout/predictions.csv), [Sony practice runs](results/practice-missing-number/follow-up/README.md#sony-case-with-fuller-evidence), and [fresh follow-up](results/followup/predictions.csv). Ollama can stay off. The original evaluation includes rows for unavailable sibling edits, shown as **Unavailable**.

Use **Inspect evidence for** to switch between the exact listing and excerpt variants for the selected pair. Catalog links give the provenance of the excerpt. The results table shows both saved verdicts and each pass's reported source IDs side by side. The original evaluation uses a [snapshot of the 20 listing pairs](data/heldout/viewer_listings.jsonl) verified against all 276 logged prompts. The viewer uses the files in the repository.

The [demo walkthrough](docs/demo-cases.md) gives pair IDs, viewer steps, and verified verdicts for the three featured cases and the earlier examples.

## Reproduce the final evaluation

Run from the repository root with Python 3 and curl installed. The reported run used Python 3.14.7. Benchmark setup downloads missing files and checks them against the [saved manifest](data/benchmark_manifest.json).

```sh
python3 scripts/prepare_benchmark.py
python3 -m scripts.prepare_replication --check
python3 -m scripts.prepare_replication_schedule check
python3 -m unittest discover -s tests
```

These commands verify the frozen sample, masking rules and all 2,520 request payloads without calling Ollama. To reproduce the published statistics, copy the three input files into a temporary directory and compare the regenerated analysis with the saved result.

```sh
(
set -e
run=results/replication/uniform-mask-replication-01
out=$(mktemp -d)
cp "$run/run_manifest.json" "$run/attempts.jsonl" "$run/predictions.csv" "$out/"
python3 -m scripts.analyze_replication "$out"
cmp "$run/analysis.json" "$out/analysis.json"
echo "Identical results"
)
```

For a new inference run, follow the [replication runner instructions](docs/replication-run/README.md#live-runner-and-resume-check). They specify the pinned checkpoint, settings, preflight and checkpoint behavior. The [prompt rationale](docs/model-and-prompt-rationale.md) explains the original instruction and model selection. The [saved settings](docs/followup-run/settings.json) contain both full prompt versions. The saved results are sufficient for the viewer and offline analysis.

## Repository guide

| Path | Contents |
|---|---|
| [data/](data/README.md) | Benchmark provenance, selection, catalog evidence and masks |
| [data/replication/](data/replication/README.md) | Final 210-pair roster and input audit |
| [docs/replication-run/](docs/replication-run/README.md) | Schedule, runner and evaluation records |
| [results/replication/](results/replication/uniform-mask-replication-01) | Saved replies, scores and pair-level changes |
| [scripts/](scripts/) | Data preparation, inference, analysis and viewer support |
| [tests/](tests/) | Offline automated tests |

## Preliminary experiments

The final evaluation followed three earlier stages. Their results are preserved separately and are excluded from the 210-pair accuracy estimates.

1. [Eight practice pairs](data/practice/provenance.md), [model comparison](results/model-comparison/README.md) and [two-pass pilot](results/practice-pilot/README.md).
2. [Initial 20-pair evaluation](results/heldout/README.md) using the [original protocol](protocol.md) and [screened sources](data/heldout/provenance.md).
3. [Four exploratory prompt-development cases](results/followup-practice/README.md), followed by a [separate 20-pair evaluation](results/followup/README.md). A [masking audit](data/uniform_masks/README.md) led to the uniform masking used in the final evaluation.

### Preview practice prompts

Run from the repository root after preparing the benchmark.

```sh
python3 -m scripts.preview_prompts --pair valid:838:715
```

The command prints eight JSON Lines records for the Motorola K301 pair. Omit `--pair` to preview all 58 questions in one practice pass. The `messages` field contains the chat input. The other fields identify the local preview record. This command runs offline.

### Run the two-pass practice pilot

Start local Ollama with the 4B checkpoint named in the [model comparison](results/model-comparison/README.md). Run from the repository root.

```sh
python3 -m scripts.practice_pilot check
python3 -m scripts.practice_pilot plan
python3 -m scripts.practice_pilot run
python3 -m scripts.practice_pilot export
```

The runner checks the checkpoint digest, Ollama version, and practice input checksums against the model comparison. Use `--port` for a server on a different port. Use `--pass-number 1` or `--pass-number 2` to run or resume one pass. Run the same command to resume the local SQLite log, or use `--database` with a new path for a fresh pilot. The default log is `runs/practice-pilot/pilot.sqlite3`. The [pilot results](results/practice-pilot/README.md) link to the report exports.

### Run the initial held-out evaluation

See the [validated schedule and execution commands](docs/heldout-run/README.md).

## Catalog search and validity checks

After benchmark setup, run `python3 -m scripts.benchmark_matching` from the repository root. It verifies the input files, selects a title similarity threshold on validation data, scores the full labeled test split, searches both catalogs, and computes paired and mask diagnostics from saved follow-up results. The script uses the Python standard library and runs offline. [Results](results/matching_diagnostics.json) and [interpretation](docs/findings.md#post-hoc-checks-on-scale-and-validity).

### Reproduce the title-search timings

From the repository root, use Python 3 and curl. The first command fetches missing benchmark files and verifies their checksums. The second runs offline with the Python standard library. No model or viewer is required.

```sh
python3 scripts/prepare_benchmark.py
python3 -m scripts.verify_search
```

[Original measurements](results/search_timings.json) include all six times and the candidate ID hashes. The script prints a fresh JSON result to standard output and leaves the original intact. It checks the validation cutoff (7/11), compares all six sets of 820 ID pairs directly and checks their SHA-256 hashes against the original. For hashing, sort the string ID tuples lexicographically and encode each as UTF-8 with a comma between IDs and a trailing newline.

The script runs the diagnostics once before timing and alternates which search runs first across three rounds. Each timer includes scoring and collecting IDs, plus index construction for indexed search. It excludes tokenization, equality checks and hashing. The original medians were 7.58 s exhaustive and 0.86 s indexed. Times vary with the machine and its load. Only the counts and IDs must agree.
