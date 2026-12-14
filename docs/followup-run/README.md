# Follow-up runner configuration

The [saved configuration](settings.json) pins the exact Qwen3 4B Instruct checkpoint, Ollama version, request settings, both instruction texts, JSON schema, and allowable source IDs. It also records the SHA-256 checksum of the [frozen input manifest](../../data/followup/frozen_inputs.json).

| Setting | Value |
| --- | --- |
| Model tag | `qwen3:4b-instruct-2507-q4_K_M` |
| Local Ollama version | `0.40.22` |
| Decoding | Temperature `0`, seed `6415` |
| Limits | `4096` context tokens, up to `128` generated tokens |
| Request | Streaming disabled, model kept loaded for `10m`, 45-second timeout |

Use the approved instruction or the previously tested part-number-first version as the first section of the user message. Their exact text and digests are saved. Both variants append the same listing formatting and the assigned catalog evidence. The part-number-first variant uses the same added instruction as the Sony practice comparison.

Require a JSON object with a `verdict` of `Match` or `Non-match` and a `source_ids` array. Listings-only prompts show `A` and `B`. Catalog prompts also show `C`. An empty array is valid. Record a missing or invalid citation list separately from a valid verdict, as in the original study.

## Confirmation

The checkpoint digest, runtime version, and request settings matched the saved practice pilot, the completed original held-out run, and both Sony prompt variants. I confirmed the installed checkpoint digest and runtime via the local Ollama metadata endpoints. Seven simulated responses also confirmed how the existing scorer handles valid verdicts, invalid or missing source IDs, an empty source list, and an unreadable reply. No generation requests were made.

## Two-pass schedule

The [schedule](schedule.csv) has 240 planned requests before retries. Each pass has 120 requests, one for each of the 20 pairs under two prompts and three evidence conditions. Both passes follow the roster acceptance order, then the evidence condition order and the prompt order recorded in the input freeze. Each request has a unique pass-specific ID. Its counterpart in the other pass uses the same prompt hash and visible sources.

Run `python3 -m scripts.prepare_followup_schedule check` from the repository root to rebuild and compare the schedule. The [plan manifest](plan_manifest.json) records the schedule checksum and identifies the exact frozen inputs, settings, and previews. The offline check confirmed both passes cover all conditions and rejected a modified schedule in a temporary test. No model calls were made. The follow-up uses a separate run database and export directory.

## Request storage

Run these commands from the repo root.

```sh
python3 -m scripts.followup_runner init
python3 -m scripts.followup_runner check
python3 -m scripts.followup_runner export
```

The three commands above run offline. They initialize or check `runs/followup/evaluation.sqlite3` under run ID `followup-evaluation-01` and write provisional exports under `runs/followup/exports/followup-evaluation-01/`. The database and pending exports stay local. The [storage validation record](storage_validation.json) documents the initial 240 pending rows and zero attempts.

The database retains the run and schedule IDs, distinct request ID, pass, pair, prompt variant, evidence condition, visible source IDs, and hash for each exact prompt. The benchmark answer is an analysis field separate from the stored messages. Exports use the same request IDs when joining attempts to questions. Reinitialization checks the existing plan and preserves results and attempts. The offline check verified this using a simulated result in a temporary database and rejected a changed stored prompt hash.

## Stored request input validation

The [offline validation record](request_input_validation.json) covers the exact payloads constructed from the 240 stored questions. It checks 120 paired prompt comparisons, 80 groups of three evidence conditions, and all 120 counterpart requests across the two passes. The checker reads the SQLite database in read-only mode.

- Within each prompt and pair, the listings are identical. The two catalog variants add the expected excerpt, and the fuller excerpt adds only the specifications line.
- For a given evidence condition, the part-number-first prompt differs from the approved prompt by its saved instruction alone.
- Only the expected request options and message are sent through the payload builder. Benchmark answers, source verification notes, and designated model-number aliases do not appear in the message content.
- Both passes have identical prompt text and hashes at each question number. Unlike the prompt content, the request IDs are distinct across passes.

Replay with `python3 -m scripts.check_followup_inputs check` while the evaluation database is in its pre-run state. Temporary negative checks rejected an added benchmark answer and an unexpected catalog excerpt. No model requests were made. Practice testing is the next task.

## Practice validation

The [practice validation run](../../results/followup-practice/README.md) exercised the same payload builder, reply parser, retry and resume logic, and export format planned for the follow-up. All 48 practice verdicts were usable and all 24 paired repeats agreed. Practice used its own database, separate from the fresh-pair run. See the practice results for the exploratory accuracy comparisons and reproduction instructions.

## Final run handoff

The [launch validation record](launch_validation.json) pins the roster and schedule hashes, the two exact instructions by hash, the Qwen3 checkpoint digest, Ollama version, and expected call counts. The [settings file](settings.json) contains the exact prompt text and response format. At the handoff, the evaluation had 120 pending requests per pass and zero attempts. See the [completed run and export verification](../../results/followup/README.md).

Run the offline checks from the repository root.

```sh
python3 -m scripts.freeze_followup_inputs check
python3 -m scripts.prepare_followup_schedule check
python3 -m scripts.followup_runner init
python3 -m scripts.check_followup_inputs check
```

Start the confirmed local Ollama installation in a separate terminal from the repository root if it is stopped.

```sh
OLLAMA_HOST=127.0.0.1:11467 OLLAMA_MODELS="$PWD/runs/model-comparison/models" \
  runs/model-comparison/runtime/ollama serve
```

Check the installed version and checkpoint digest without generating replies.

```sh
python3 -m scripts.followup_runner preflight --port 11467
```

The [frozen scoring and comparison plan](analysis_plan.md) specifies how to assess the primary hypothesis, compare each prompt to its listings-only baseline, and handle failures. The following commands run the two fresh-pair passes and export the results.

```sh
python3 -m scripts.followup_runner run --port 11467
python3 -m scripts.followup_runner export
```

Expect 120 new requests per pass, 240 overall before retries. To run one pass, add `--pass-number 1` or `--pass-number 2` to the run command. If interrupted, repeat the run command with the same database. It keeps finished records and makes calls for pending requests. The export goes to `runs/followup/exports/followup-evaluation-01/`.

The handoff was tested with live metadata and simulated generation in a temporary database. The simulated launch verified single-pass execution, resuming the remaining pass, and a complete export. The real evaluation database was unchanged.
