# Practice check with all copies of the listing model number hidden

We used the Motorola K301 cordless phone pair (`valid:838:715`, benchmark label Match). It was the first pair in the practice roster and the original prompt preview example. The two listing model-number fields and the right title contained K301. We replaced those three copies with `[hidden]` and kept the other listing text unchanged. The original approved prompt, Qwen3 4B checkpoint, and decoding settings came from the practice pilot.

Each pass compared the same masked listings with three evidence conditions. Between the masked and verified excerpts, the only change was restoring K301. The verified excerpt was the only prompt condition that displayed K301 anywhere.

| Condition | Pass 1 | Pass 2 | Reported source IDs in both passes |
| --- | --- | --- | --- |
| Masked listings only | Match, correct | Match, correct | A, B |
| Masked listings and catalog with number hidden | Match, correct | Match, correct | A, B, C |
| Masked listings and verified catalog | Match, correct | Match, correct | C |

All six requests returned usable verdicts and valid source IDs without retries. The listings alone were sufficient for a correct verdict on this pair. Adding the excerpt and restoring its model number each changed the reported source IDs while the verdict remained correct. This pair had no accuracy gain and did not provide an example where the verified passage fixes a decision. A single already-correct practice pair cannot estimate the effect on other pairs.

The [experiment record](experiment.json) includes the exact prompts, prompt hashes, checkpoint, catalog provenance, and raw replies. To preview the inputs, run `python3 -m scripts.practice_missing_number`. Add `--run` to query the local Ollama server with the pilot checkpoint. This run queried only the practice pair.

See the [follow-up on the rest of the practice roster and the Sony case](follow-up/README.md).
