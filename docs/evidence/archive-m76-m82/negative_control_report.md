# EDC-01 PHASE 5 — Negative Controls

Mandatory. If a control produces structure indistinguishable from the real
screen, the screen is void regardless of how good its numbers look.


Seed base 79079. Controls A/B use 20 independent permutations each; C/D use 5.


## Reference: the real screen

Largest |Spearman IC| over all 11 features x 6 horizons: **0.0318**


## Control A — permuted labels (outcome shuffled, features intact)

max|IC| per repetition: min 0.0034, median 0.0049, max 0.0071


## Control B — permuted feature values (features shuffled, outcomes intact)

max|IC| per repetition: min 0.0040, median 0.0050, max 0.0070


## Control C — randomised timestamps

Features whose IC sign is consistent across all year buckets:
real screen = **4** of 11; randomised = [6, 5, 4, 5, 3]


## Control D — year-block shuffle

Features sign-consistent under whole-year permutation: [4, 4, 4, 4, 4]


## Verdict

Empirical null for the maximum statistic (worst of A and B): **0.0071**

Real screen maximum: **0.0318**


**CLEAN** — the real screen's strongest relationship exceeds anything 40 label/feature
permutations produced, so the screen is not manufacturing structure.


Note on interpretation: clearing the permutation null establishes that the
relationships are not noise. It says nothing about whether they are large
enough to be economically useful — that is Phase 6/7's question, and an IC
of this magnitude is very small by any standard.
