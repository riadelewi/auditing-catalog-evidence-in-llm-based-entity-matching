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

The follow-up schedule is the next task. Build it from the frozen 120 prompt inputs and use the saved configuration for both passes.
