# M91 — Execution State Dynamics: Pre-Registration

**Registered:** 2026-09-12, before any M91 analysis was run.
**Rule:** every hypothesis, threshold rule and kill condition below was fixed
in this file before the corresponding numbers were computed. Where a result
later contradicts a pre-registered expectation, the expectation is reported as
written and marked **FALSIFIED** — it is not edited.

---

## 1. Question

Do execution conditions (quoted spread) exhibit **state persistence** — that
is, does knowing the execution state now carry information about the execution
state later, beyond what the unconditional distribution gives?

This is **not** a price-prediction study. No hypothesis below concerns
direction, return, or profitability. A finding of "execution state is highly
persistent" would be a **cost-modelling** result, not an alpha result.

## 2. Inputs fixed in advance

| Input | Value | Source |
|---|---|---|
| Instrument | XAU/USD | M90 |
| Ticks | 9,554,056 | M90 verified count |
| Span | 2026-05-19 → 2026-08-07 | M90 |
| Spread definition | `ask − price` (price is the bid) | parquet schema |
| Session classifier | production `classify_session` | M90 precedent |
| Weekend filter | production `is_weekend_closure` | DOC-07 §2/§3 |

## 3. State definition rule (fixed before computing occupancy)

Thresholds are taken from the **M90 empirical full-sample distribution** and
from nowhere else. No constant is invented, searched, or tuned.

- `NORMAL_EXECUTION`   : spread ≤ p75 (0.64)
- `ELEVATED_COST`      : p75 < spread ≤ p90 (0.90)
- `STRESSED_EXECUTION` : spread > p90

By construction this yields 75 / 15 / 10 occupancy on the full sample. That is
a **tautology, not a finding**, and is reported as such. The informative
quantities are how occupancy varies by month/session and how states persist.

**No threshold will be moved after seeing persistence results.** If the
thresholds prove badly placed, that is reported as a limitation; a second set
of thresholds may only be added as an explicitly-labelled robustness check
with both sets reported.

## 4. Hypotheses and kill conditions

| # | Hypothesis | Kill condition |
|---|---|---|
| H1 | Execution state is persistent: `P(S_{t+k}=s ∣ S_t=s) > P(S=s)` for k=1 | Diagonal dominance absent, or within permutation null |
| H2 | Persistence decays monotonically with horizon k ∈ {1,5,30,60} ticks | Non-monotone decay |
| H3 | Persistence exceeds a block-permutation null at every tested horizon | Any horizon inside the null band |
| H4 | The transition matrix is stable across months | Any month's matrix reverses an off-diagonal ordering |
| H5 | Execution state propagates across instruments (XAU/EUR/NAS100) | No cross-instrument co-movement above null |
| H6 | Persistence is not an artifact of a single regime episode | Result vanishes when the dominant episode is excluded |

**Global kill:** *any sign reversal across validation folds kills the
hypothesis it belongs to* (user's M91 brief, Section 8). A sign reversal is
reported as fatal to that hypothesis, not averaged away.

## 5. Pre-registered integrity check (Section 0), run BEFORE Sections 1–6

M90's month table shows the wide spread mode is **not uniformly distributed
over the sample**:

| Month | median | p75 | p90 | max |
|---|---|---|---|---|
| 2026-05 | 0.610 | 0.620 | 0.640 | **0.860** |
| 2026-06 | 0.660 | **2.490** | **2.870** | 3.010 |
| 2026-07 | 0.580 | 0.610 | 0.637 | 1.120 |
| 2026-08 | 0.542 | 0.627 | 0.712 | 0.855 |

The second mode (≈2.5–3.0) **does not occur at all** outside June 2026: the
maximum spread in May, July and August is 1.12, far below the wide mode.

Therefore, before measuring persistence, M91 must establish whether the June
wide mode is a **market condition** or a **data artifact**. If it is an
artifact, every persistence statistic computed on the pooled sample measures
the artifact's duration, not execution dynamics.

Pre-registered discriminating tests (chosen before running them):

| Test | Artifact signature | Market signature |
|---|---|---|
| T1 Boundary sharpness | Step change at one timestamp | Gradual onset/decay |
| T2 Spread quantisation | Wide mode on a different price grid | Same grid |
| T3 Mid-price continuity | Mid jumps at the boundary | Mid continuous |
| T4 Bid/ask symmetry | One side moves, other pinned | Both move around mid |
| T5 Realised-volatility coupling | Spread widens, volatility flat | Both rise together |
| T6 Cross-instrument concurrency | XAU only | EUR and NAS100 too |

**Pre-registered decision rule:** if ≥3 of T1–T6 show the artifact signature,
the June episode is treated as contaminated. Sections 1–6 are then run twice —
pooled and June-excluded — and the June-excluded result is the headline.

## 6. What M91 will NOT do

- No return prediction, no directional claim, no strategy, no trading rule.
- No parameter search, no threshold tuning, no indicator invention.
- No profitability estimate.
- Deferred modules remain unintegrated.

## 7. Expected result if the null is true

If execution state has no dynamics beyond its marginal distribution, then the
transition matrix rows are identical to each other and equal to the occupancy
vector, and persistence sits inside the permutation null at every horizon.
That outcome is a publishable M91 answer and would be reported as such.
