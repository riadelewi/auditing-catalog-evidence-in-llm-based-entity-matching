# Held-out evaluation handoff

The schedule uses the original approved prompt, the same Qwen3 4B checkpoint and response schema as the practice pilot, and the frozen Walmart–Amazon test roster. [Plan manifest](plan_manifest.json) records the runtime settings and input and plan hashes. [Schedule](schedule.csv) records the run order, visible source IDs, and exact prompt hashes for both passes.

Each pass covers 20 distinct pairs with 10 matches and 10 non-matches. It schedules 138 calls and records 22 skipped variants for the 11 pairs without a documented sibling edit. Each scheduled prompt has an identical counterpart in the second pass. This gives 276 planned model calls before any retries.

## Validation results

- Confirmed checksums for the four source CSV files and the two held-out input files. Checked the held-out pair IDs and labels against their exact test CSV rows and checked for pair overlap with the practice roster.
- Checked all 138 distinct prompt constructions against the permitted listing fields, excerpt text, instructions, and source IDs. Verified field and catalog masks, sibling substitutions, and that benchmark labels and source notes stay outside the model messages.
- Verified the installed 4B checkpoint digest and Ollama version through the local server's metadata endpoints. Initialized the full schedule in a temporary SQLite database and confirmed it contained 276 pending questions, 44 unavailable variants, and zero attempts.
- Using practice questions and simulated replies, verified one retry for a temporary connection failure, interruption and resume, retention of a valid verdict with an invalid source ID, handling of malformed output, and CSV and JSON export. No model-generation requests were made during validation.

## Commands for the final run

From the repository root, launch the existing Ollama installation with the project model directory if the server is stopped. Leave it running in that terminal.

```sh
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS="$PWD/runs/model-comparison/models" \
  runs/model-comparison/runtime/ollama serve
```

In a second terminal, run the offline check first. The run command makes fresh calls in both passes and resumes pending questions from the same database if interrupted. Use `--port` with a custom server port and `--pass-number 1` or `--pass-number 2` to run one pass at a time.

```sh
python3 -m scripts.heldout_runner check
python3 -m scripts.heldout_runner run
python3 -m scripts.heldout_runner export
```

The local log is `runs/heldout/evaluation.sqlite3`. Export writes `predictions.csv`, `attempts.jsonl`, `run_manifest.json`, and `summary.json` under `results/heldout/`. Those files feed the paired comparisons in the [protocol](../../protocol.md).
