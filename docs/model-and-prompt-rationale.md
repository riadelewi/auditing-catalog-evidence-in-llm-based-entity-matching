# Model and prompt choices for the catalog-evidence audit

Research reviewed December 12, 2026. The prompt and development comparison below were agreed for Milestone 2. The [completed comparison](../results/model-comparison/README.md) selected Qwen3 4B Instruct for the full practice pilot.

## What the published results tell us

| Study | Observed result | Implication for this project |
| --- | --- | --- |
| Peeters, Steiner, and Bizer, EDBT 2025 | On Walmart–Amazon, Table 2 reports 54.81 and 84.85 F1 for Llama 3.1 under two zero-shot product prompts with restricted answers. GPT-4 scored 88.78 and 89.00 under those same prompts. The paper also found that the effects of rules and demonstrations varied across models and datasets. | Write a clear product identity question. Treat the exact wording as part of the setup and hold it fixed across evidence conditions. [Paper, Table 2](https://openproceedings.org/2025/conf/edbt/paper-81.pdf#page=4) |
| Wang et al., COLING 2025 | Appendix B supplies a zero-shot pairwise prompt that presents two records and asks for a binary judgment about whether they refer to the same entity. The paper separately examines comparison and selection with other candidates. | Adapt the pairwise question. Our extension adds optional catalog evidence and asks for source IDs in the same reply. [Paper, Appendix B](https://aclanthology.org/2025.coling-main.8.pdf#page=13) |
| Zhang et al., 2026 preprint | A study spanning 1,215 fine-tuning runs across nine datasets and several Qwen3 sizes found that architecture and training matter and larger models do not reliably win. Its Walmart–Amazon cross-encoder result concerns a fine-tuned classifier. | Use published results to justify testing a compact model. Any accuracy claim about the local chat checkpoint needs its own measurement. [Paper](https://arxiv.org/abs/2607.24688) |
| Teofili et al., 2026 preprint and Cohen-Wang et al., NeurIPS 2024 | Teofili et al. found unstable and weakly faithful self-explanations across entity-resolution tasks. ContextCite studies attribution through changes to supplied context. | Record source IDs as self-reports. Measure the observed effects of removing a field, removing an excerpt, or removing both on the predicted label. [Teofili et al.](https://arxiv.org/abs/2606.01210) and [ContextCite](https://openreview.net/forum?id=PbIe0MNDQx) |

## Starting model and development comparison

Start with the local Ollama checkpoint `qwen3:4b-instruct-2507-q4_K_M`. It matches the Milestone 2 handout, is a 2.5 GB model download, and is an instruction checkpoint designed to produce direct replies. Use one fixed model, one prompt, temperature zero, and a fixed seed for the formal practice and held-out runs. Record the exact digest, Ollama version, decoding settings, and hardware. Temperature zero is a reproducibility choice for these short verdicts. Agreement still needs to be measured. [Ollama checkpoint](https://ollama.com/library/qwen3:4b-instruct-2507-q4_K_M) and [structured output documentation](https://docs.ollama.com/capabilities/structured-outputs)

Compare it against `qwen3.5:9b-q4_K_M` with thinking disabled. The Mac reports 16 GiB of memory, and the Ollama library lists the 9B download at about 6.6 GB. Measure memory use and response time during the development run. Qwen's general benchmarks motivate including the 9B candidate. The practice comparison measures performance on our own task. [Ollama checkpoint](https://ollama.com/library/qwen3.5:9b-q4_K_M), [Qwen model card](https://huggingface.co/Qwen/Qwen3.5-9B), and [Ollama thinking controls](https://docs.ollama.com/capabilities/thinking)

Use the following development comparison.

1. Use the eight practice pairs, one fixed prompt, and three questions per pair per model. Run records only with the field visible, records only with the field hidden, and verified catalog with the field hidden. That is 24 calls per model before retries.
2. Use visible-field records-only accuracy as the model selection measure, with match and non-match results reported separately. Record usable verdicts, citation-format errors, and elapsed time for all 24 calls. Keep cases where the catalog changes the verdict out of the model selection criterion so that the size and direction of that effect remain outcomes of the study.
3. Keep the 4B default unless the 9B model correctly classifies at least two additional visible-field, records-only pairs, maintains at least the same number of usable verdicts across the 24 calls, and runs within a practical time budget. Set the time budget before comparison. Report the counts as the basis for the setup decision on this small practice set. Run the full two-pass practice pilot with the selected configuration, then freeze it before evaluating the 20 held-out pairs.

## Agreed prompt

> Decide whether Listing A and Listing B refer to the same exact product version. Compare the evidence shown in the listings and use the catalog excerpt if one is provided. An omitted or hidden field means that value is unavailable. Return only a JSON object with two keys. Set `verdict` to `Match` or `Non-match`. Set `source_ids` to the IDs of the displayed sources you relied on, or an empty list if you relied on none.

Use the same field labels and order, with source labels `A` and `B` on every question and `C` on questions that include an excerpt. The catalog block carries the same label regardless of which passage is shown. The benchmark answer, source URLs, and condition names stay in the experiment records. The API supplies a fixed schema for the verdict and a list of strings. The runner separately checks cited IDs against the actual sources shown, so a citation to a missing source can be counted without losing a valid verdict.

The presentation's Microsoft Wireless Mobile Mouse 4000 example compared Komen with Ruby Pink. It reports four incorrect decisions with the original prompt and four correct decisions with the part-number-check prompt on that single pair across four evidence conditions. Those four decisions share the same pair. The example motivates documenting prompt wording. Asking the model to check part numbers first would make attention to that evidence an explicit instruction. Keep the product-identity instruction neutral for the main audit and describe the presentation example as exploratory.

## Report wording to finalize after the pilot

“We adapted the zero-shot pairwise entity-matching prompt of Wang et al. to product-version identity, adding an optional catalog excerpt and a structured verdict and source-ID response. We used the same prompt and model settings across evidence conditions. We evaluated source use through changes in verdicts under controlled changes to the supplied evidence and treated cited source IDs as the model’s own reports.”

In the final Methods section, add the selected model, the observed reasons for selecting it, the exact settings, and a reference to the frozen prompt. Give the development counts as part of the setup decision. Report the existing limitation that only 1 of the 10 held-out matches fully hides the chosen number under the planned removals. The audit measures how this fixed setup responds to evidence on the screened sample.
