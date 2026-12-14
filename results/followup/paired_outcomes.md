# Follow-up paired outcomes

Pass 1 compares the same fresh pairs before and after each evidence change under a fixed prompt. Each row uses pairs with usable verdicts in both conditions. The eligible column gives coverage.

| Prompt | Evidence change | Eligible | Fixed | Harmed | Stayed correct | Stayed wrong | Accuracy change |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | Listings only to brief catalog | 20/20 | 2 | 0 | 13 | 5 | +10.0 pp |
| Original | Listings only to fuller catalog | 20/20 | 3 | 0 | 13 | 4 | +15.0 pp |
| Original | Brief catalog to fuller catalog | 20/20 | 1 | 0 | 15 | 4 | +5.0 pp |
| Part numbers first | Listings only to brief catalog | 20/20 | 0 | 0 | 12 | 8 | +0.0 pp |
| Part numbers first | Listings only to fuller catalog | 20/20 | 3 | 0 | 12 | 5 | +15.0 pp |
| Part numbers first | Brief catalog to fuller catalog | 20/20 | 3 | 0 | 12 | 5 | +15.0 pp |

## Changed pairs

The product names identify the source-verified listing in each pair. The detailed CSV gives both request IDs, the benchmark label, and the before and after verdicts.

| Prompt | Evidence change | Fixed pairs | Harmed pairs |
| --- | --- | --- | --- |
| Original | Listings only to brief catalog | F-M0015 (TOPS daily attendance record cards), F-M0024 (HP Color LaserJet image transfer kit) | None |
| Original | Listings only to fuller catalog | F-M0015 (TOPS daily attendance record cards), F-M0016 (Ampad brown letter-size file folders), F-M0024 (HP Color LaserJet image transfer kit) | None |
| Original | Brief catalog to fuller catalog | F-M0016 (Ampad brown letter-size file folders) | None |
| Part numbers first | Listings only to brief catalog | None | None |
| Part numbers first | Listings only to fuller catalog | F-M0014 (Apple iPad USB wall adapter), F-M0024 (HP Color LaserJet image transfer kit), F-M0025 (Samsung ST65 compact digital camera, Indigo Blue) | None |
| Part numbers first | Brief catalog to fuller catalog | F-M0014 (Apple iPad USB wall adapter), F-M0024 (HP Color LaserJet image transfer kit), F-M0025 (Samsung ST65 compact digital camera, Indigo Blue) | None |

Use the [comparison counts](paired_summary.csv) for the report and the [pair-level outcome log](paired_outcomes.csv) to trace examples. Rebuild or verify these tables with `python3 -m scripts.count_followup_outcomes` or `python3 -m scripts.count_followup_outcomes --check`.
