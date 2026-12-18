# Auditing Catalog Evidence in LLM-Based Entity Matching

This repository is for the experiment code, results viewer, and report. The project checks whether a language model uses catalog evidence when deciding if two store listings describe the same product. The study uses the DeepMatcher Structured Walmart–Amazon benchmark. The project includes practice, an initial held-out evaluation, and a 210-pair replication.

## Prepare the benchmark

Run from the project folder with Python 3 and curl installed.

```sh
python3 scripts/prepare_benchmark.py
```

The command downloads the two listing files and the official validation and test pair files into `data/raw/`. It checks that each pair's left and right IDs point to real listings and that its label is 0 or 1. It saves the source URLs, SHA-256 checksums, row counts, and label counts in `data/benchmark_manifest.json`.

Run the same command to check the saved files again. The manifest pins their checksums. Raw CSV files stay local and can be downloaded from the [official DeepMatcher distribution](https://pages.cs.wisc.edu/~anhai/data1/deepmatcher_data/Structured/Walmart-Amazon/exp_data/).

## Practice pairs

The [screening record](data/practice/provenance.md) documents the 24 validation candidates, the eight selected pairs, and the catalog sources and passage versions.

## Held-out evaluation

The [Milestone 1 protocol](protocol.md) records the selected pairs and planned comparisons. The [held-out screening record](data/heldout/provenance.md) documents how the 20 final pairs were chosen, their sources, and the limits of the sample.

## Preview practice prompts

Run from the repository root after preparing the benchmark.

```sh
python3 -m scripts.preview_prompts --pair valid:838:715
```

The command prints eight JSON Lines records for the Motorola K301 pair. Omit `--pair` to preview all 58 questions in one practice pass. The `messages` field contains the chat input. The other fields identify the local preview record. This command runs offline.

## Run the two-pass practice pilot

Start local Ollama with the 4B checkpoint named in the [model comparison](results/model-comparison/README.md). Run from the repository root.

```sh
python3 -m scripts.practice_pilot check
python3 -m scripts.practice_pilot plan
python3 -m scripts.practice_pilot run
python3 -m scripts.practice_pilot export
```

The runner checks the checkpoint digest, Ollama version, and practice input checksums against the model comparison. Use `--port` for a server on a different port. Use `--pass-number 1` or `--pass-number 2` to run or resume one pass. Run the same command to resume the local SQLite log, or use `--database` with a new path for a fresh pilot. The default log is `runs/practice-pilot/pilot.sqlite3`. The [pilot results](results/practice-pilot/README.md) link to the report exports.

## Held-out evaluation

See the [validated schedule and execution commands](docs/heldout-run/README.md).

## Follow-up candidate screening

The [follow-up screening log](data/followup/README.md) records the seeded candidate order and overlap exclusions. It is separate from the completed practice and held-out rosters.

## Findings

The [findings draft](docs/findings.md) brings together the original held-out evaluation, the exploratory Sony practice case, and the fresh follow-up. It links each comparison to the saved predictions and analysis.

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


[Uniform masking pilot](data/uniform_masks/README.md) documents the revised inputs and the mask-placement diagnostic for Task 4.5.1.

[Replication sample size and assumptions](docs/replication-plan.md) covers Task 4.5.2.
