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

Run `python3 -m scripts.prepare_followup_schedule check` from the repository root to rebuild and compare the schedule. The [plan manifest](plan_manifest.json) records the schedule checksum and identifies the exact frozen inputs, settings, and previews. The offline check confirmed both passes cover all conditions and rejected a modified schedule in a temporary test. No model calls were made. Use a separate run database and results folder when wiring the schedule into the runner.
