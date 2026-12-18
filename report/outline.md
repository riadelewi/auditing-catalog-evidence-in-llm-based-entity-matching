# Task 5.1 — ACM paper outline and page budget

Working title — **Auditing Catalog Evidence in LLM-Based Entity Matching**

The course requires a four-page, two-column ACM LaTeX report with three numbered main sections, references and an appendix outside the page limit. We will use the ACM proceedings format (`sigconf`) and the assignment structure. The introduction, system description, results and use cases are placeholders until their corresponding tasks.

## Research focus

The report will examine how verified catalog evidence changes product-matching decisions and whether adding descriptions and specifications benefits the part-number-first instruction more than the original prompt. The completed 210-pair replication is the primary evaluation. It uses the corrected uniform masks and the frozen scoring plan.

The initial 20-pair evaluation and the separate 20-pair follow-up are part of the project history. Use them briefly in the main text to motivate the changes in design, with full results and limitations in the appendix. The Sony practice pair motivated the revised prompting question. Do not pool these runs with the 210-pair replication.

## Section outline

| Required section | Planned content | Task and file |
| --- | --- | --- |
| Abstract | Research question, auditor, 210-pair experiment, main finding and uncertainty | 5.6 · `sections/abstract.tex` |
| 1 Introduction | Motivation for integrating product records in big data systems, relation to prior research and the gap, one real example, three contribution bullets (conceptual, technical, demo insights) | 5.2 · `sections/introduction.tex` |
| 2.1 Preliminaries and System Architecture | Define record pairs, benchmark verdicts, catalog conditions and model-number masks. Illustrate a real pair throughout the architecture from input and catalog evidence to Qwen verdicts and the viewer. | 5.3 · `sections/system.tex` |
| 2.2 Catalog Evidence and Uniform Masking | Exact-source verification, brief and fuller excerpts, the earlier mask problem and its correction, selection of independent product pairs | 5.3 · `sections/system.tex` |
| 2.3 Prompting and Evaluation | Pinned Qwen3 4B checkpoint, original and part-number-first prompts, six conditions, two shuffled passes and the paired analysis plan | 5.3 · `sections/system.tex` |
| 2.4 Effect of Catalog Detail on Matching Accuracy | Compact accuracy table, corrected and harmed pairs, primary paired gain and confidence interval, class-specific trade-off, repeatability, limitations | 5.4 · `sections/results.tex` |
| 3 Use Cases | Brief overview of the offline viewer and reference to a current screenshot, followed by three subsections covering evidence that helps, harms, or has opposite effects under the two prompts | 5.5 · `sections/use-cases.tex` |
| References | Verified citations to the benchmark, research context (including relevant eClass papers), model and methods where appropriate | 5.2–5.7 · `references.bib` |
| Appendix | Full earlier results, exact prompts, model settings, sampling, source checks, masks, evaluation, replay procedure and reproducibility links | 5.7 · `sections/appendix.tex` |

## Four-page budget

These are estimated allocations in full-page equivalents, including figures, tables and captions. They are guidance for drafting. LaTeX will flow content through the columns.

| Page | Allocation | Expected content |
| --- | --- | --- |
| 1 | 0.25 title, author and abstract + 0.75 introduction | Motivation, related work, research gap, teaser example, three contributions |
| 2 | 0.55 preliminaries and architecture figure + 0.45 evidence, masks and evaluation | One real pair in the system figure, compact methods and experimental setup |
| 3 | 0.65 results and limitations + 0.35 demo overview and screenshot | Accuracy and paired effects, class trade-off, readable two-column-spanning viewer image |
| 4 | 0.80 three use cases + 0.20 layout reserve | One subsection each for the mailers, memory cards and DVD players |
| Beyond 4 | No main-body allocation | References and appendix |

If figures need more room, shorten prose and move supporting tables outside the main body. Keep standard ACM margins and font sizes. Task 5.8 will verify the actual four-page main-body limit after the content and figures are complete.

## Evidence to carry into later tasks

- [Frozen replication plan](../docs/replication-plan.md) and [prepared roster](../data/replication/README.md).
- [Earlier findings](../docs/findings.md) for motivation, historical comparisons and the earlier masking limitations.
- [Existing LaTeX results draft](../docs/replication-run/results.tex) and [full analysis](../results/replication/uniform-mask-replication-01/analysis.json).
- [Pair review](../results/replication/uniform-mask-replication-01/pair_review.csv) and [demo walkthrough](../docs/demo-cases.md).

The original prompt with fuller evidence achieved 80.0% accuracy. The part-number-first prompt gained 8.6 percentage points over brief evidence, compared with 5.2 points under the original prompt. The primary difference in gains is 3.3 points (95% confidence interval −2.9 to +9.6). Report this prompt-specific result as inconclusive. All 2,520 verdicts were usable and all 1,260 counterparts repeated. Eight replies had invalid source IDs. Preserve these caveats and the distinction between observed verdict changes and internal model reasoning.

## Assignment coverage

- Abstract and Introduction — task 5.6 and 5.2. Include the research gap, teaser and exactly three contribution bullets.
- System Description — task 5.3 and 5.4. Include notation, an instance-driven architecture figure, and three technical subsections.
- Use Cases — task 5.5. Introduce the demo, refer to the viewer screenshot, describe the interface and include three named examples.
- References and appendix — task 5.7. Keep outside the four-page main body.
- Publishable presentation — task 5.8. Compile and inspect the paper; check readability, correctness, citations and page count.

The milestone 5 handout predates the larger replication. The earlier evaluation and use cases are retained as supporting material. The main paper now centers on the stronger later experiment and the three featured replication cases agreed in the chat.
