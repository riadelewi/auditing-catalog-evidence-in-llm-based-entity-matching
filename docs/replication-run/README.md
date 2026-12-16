# Task 4.5.4 — Replication schedule and dry run

The [schedule](schedule.csv) covers 210 pairs, two prompts, three evidence conditions and two passes. That gives 1,260 requests per pass and 2,520 before retries. Every prompt and evidence condition has 105 matches and 105 non-matches in each pass.

Each pass uses a separate fixed shuffle seed, 641501 and 641502. This preserves a reproducible order without following the roster's alternating class order. The corresponding requests across passes have identical JSON payloads, including the previously approved Qwen3 4B settings and model seed. Pass 2 measures repeatability as planned.

The offline check rebuilt the verified inputs and rendered and serialized every outgoing request body. It checked prompt text, evidence variants, source IDs, model-number masks, request IDs, class coverage and repeated payloads. Labels, pair IDs and source URLs stay outside the model-facing messages. The [validation record](dry_run_validation.json) contains counts and hashes that tie the schedule to the inputs, settings and [analysis plan](../replication-plan.md).

From the repository root, run `python3 -m scripts.prepare_replication_schedule check` to reproduce the check. This command has no model transport. The dry run made zero model calls. It validates the schedule and request bodies. It does not measure Ollama availability, response validity or matching accuracy.

## Live runner and resume check

The replication runner uses the same SQLite checkpoint and retry code as the earlier follow-up. Each attempt is logged before sending the request. The final reply and verdict are saved together. On restart the runner skips completed requests and terminal failures. If it stopped before saving a reply, it marks the old attempt interrupted and sends that request again.

The [resume validation](resume_validation.json) used the production command, the full schedule, a temporary database and a local HTTP server that returned scripted responses. After the first result was committed and the second request reached the server, the test killed the runner. Restart kept the first result, retried request 2, and advanced to request 3. Pass 2 remained pending. No Qwen calls were made. The real Ollama service was not running during this check.

Run `python3 -m scripts.check_replication_resume` from the repository root to reproduce the validation. For a real run, `python3 -m scripts.replication_runner init` checks or creates the production database. Then `python3 -m scripts.replication_runner preflight` checks the installed Ollama version and model digest. The `run` action runs both passes, and repeating that command resumes from the same database. The `export` action writes the predictions, attempt log and manifest under `runs/replication/exports/`.
