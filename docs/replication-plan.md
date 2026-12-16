# Task 4.5.2 — Sample size for the uniform-mask replication

Target **210 complete independent pairs**, split into 105 matches and 105 non-matches. This assumes a 10-percentage-point difference in accuracy gains, 80% power and a two-sided 5% significance level. The target is conditional on the variability below. It gives modest headroom above 198. At six conditions and two passes, 210 pairs require 2,520 scheduled requests before retries.

## Primary question and scoring

Does adding catalog specifications to a brief excerpt improve accuracy more with the part-number-first instruction than with the original prompt? Use one primary comparison. For each pair in pass 1, score correct as 1 and incorrect as 0. Subtract brief from fuller under each prompt, then subtract the original gain from the part-number-first gain. The resulting difference ranges from −2 to +2. Average it across pairs and multiply by 100 for percentage points. A positive value favors part numbers first. Report a two-sided 95% interval for the mean using the sample standard deviation divided by the square root of the complete pair count and a normal critical value. Report class-specific effects too. Listings-only comparisons are secondary and pass 2 checks repeatability.

## Planning assumptions

The earlier 20 pairs gave three +1, one −1 and sixteen zeros. Their mean was 0.10 and sample standard deviation 0.447. Only four pairs distinguished the prompts. The revised masks change the inputs. We chose 0.50 as a planning standard deviation and 10 points as the effect worth detecting. Both are assumptions. If variability reaches 0.60, the same comparison needs 284 pairs for 80% power.

Using the large-sample paired mean approximation, compute ((1.96 + 0.842) × 0.50 / 0.10)² ≈ 196.3, then round up to the next even number. The script uses unrounded normal quantiles. For background see the [R statistical manual on paired power calculations](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/power.t.test.html).

| Difference worth detecting | 80% power | 90% power |
|---|---:|---:|
| 5 points | 786 | 1,052 |
| 10 points | 198 | 264 |
| 15 points | 88 | 118 |

A simulation of 20,000 independent studies per scenario at 210 pairs gave 82.79% power and 5.26% false positives under the null. The simulation uses differences of +1, 0 and −1 with probabilities 18%, 74%, 8% under the alternative and 12.5%, 75%, 12.5% under the null. This checks one plausible distribution. Larger swings, correlated pairs or smaller effects may require more data.

## Feasibility and sampling

The previous title baseline already used the full labeled test split. Fresh here means unused in the prior Qwen evaluations and practice. After prior listing exclusions, 167 pending true matches and 1,722 pending non-matches remain. A matches-first greedy scan found 165 and 656 respectively with distinct listing IDs. At least 105 of those 165 matches (64%) would need to qualify under that selection. Catalog eligibility and distinct product identities still need review.

Use a seeded order within each class, avoid repeated listings and product identities across pairs and earlier runs, and check source quality before inference. Freeze the roster, masks and analysis before running. Record all exclusions and missing responses. Score the primary comparison only where all four verdicts are usable. Report any shortfall or class imbalance and avoid adding cases based on the observed effect. If the pool falls short, report the achievable sensitivity or obtain a new independent sample. The balanced design targets equally weighted classes, so its accuracy describes that mix.

Run `python3 -m scripts.plan_replication` from the repository root to regenerate [all scenarios and pool counts](../results/replication_plan.json). This calculation uses saved data only.
