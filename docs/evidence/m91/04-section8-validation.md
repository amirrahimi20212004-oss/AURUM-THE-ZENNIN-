# M91 Section 8 — Validation

Reproduce with `scripts/research/m91/validation.py`.

The reported quantity is the **excess** of empirical k-step diagonal
persistence over the first-order Markov prediction `P^k`, with `P` estimated
inside each fold. The brief's rule is applied literally: *any sign reversal
kills the hypothesis*. Sign reversals are reported, never averaged away.

## Full sample

| k | NORMAL | ELEVATED | STRESSED | signs |
|---|---|---|---|---|
| 1 | +0.0000 | +0.0000 | +0.0000 | `000` (identity, by construction) |
| 5 | +0.0920 | +0.2476 | +0.3423 | `+++` |
| 30 | +0.1150 | +0.2086 | +0.4182 | `+++` |
| 60 | +0.1005 | +0.1708 | +0.3694 | `+++` |

## Month folds

| Month | n (varying) | k=5 | k=30 | k=60 |
|---|---|---|---|---|
| 2026-05 | **0** | — | — | — |
| 2026-06 | 32 | insufficient | insufficient | insufficient |
| 2026-07 | 1,621,830 | `+++` | `+++` | `+++` |
| 2026-08 | 834,695 | `+++` | `+++` | `+++` |

2026-07 k=30 excess: +0.1151 / +0.2212 / +0.4250.
2026-08 k=30 excess: +0.1144 / +0.1840 / +0.4056.

May contributes **no** ticks to the varying subset and June contributes 32,
because both months are 100% hour-stamped. This is the scope limit, not a
data-handling choice.

## Walk-forward — thresholds estimated out of sample

Thresholds (p75, p90) are estimated on fold *f* and applied to fold *f+1*, so
no tick is used to set the thresholds it is then scored under.

| Fold | k=5 | k=30 | k=60 | signs |
|---|---|---|---|---|
| 0 → 1 | +0.1033 / +0.2491 / +0.3427 | +0.1278 / +0.1965 / +0.4367 | +0.1103 / +0.1602 / +0.3847 | all `+` |
| 1 → 2 | +0.1122 / +0.2326 / +0.3267 | +0.1401 / +0.1895 / +0.3925 | +0.1230 / +0.1567 / +0.3417 | all `+` |
| 2 → 3 | +0.0658 / +0.2492 / +0.3559 | +0.0821 / +0.2197 / +0.4408 | +0.0734 / +0.1833 / +0.4011 | all `+` |
| 3 → 4 | +0.1045 / +0.2096 / +0.3249 | +0.1268 / +0.1617 / +0.3888 | +0.1098 / +0.1298 / +0.3403 | all `+` |

**36 of 36 cells positive. No sign reversal in any fold, at any horizon, in any
state.**

**But the folds are narrow.** All four sit inside 2026-07-22 → 2026-08-07, so
they are four sub-periods of a 16-day window, not independent regimes. The
walk-forward shows the result is not an artifact of where the thresholds were
estimated. It does **not** show the result holds across regimes, and must not
be read as if it did.

## Negative control — full shuffle

The state sequence is shuffled completely, destroying all time structure.
Excess over Markov must collapse to zero.

| k | NORMAL | ELEVATED | STRESSED |
|---|---|---|---|
| 5 | −0.0002 | −0.0008 | −0.0003 |
| 30 | −0.0002 | −0.0007 | −0.0004 |
| 60 | +0.0001 | +0.0002 | −0.0002 |

Maximum absolute excess **0.0008**, against +0.4182 on the real series — a
factor of ~500. The control behaves exactly as required: the effect is a
property of the time ordering, and the measurement apparatus produces nothing
when the ordering is removed.

## Hypothesis status after validation

| # | Hypothesis | Status |
|---|---|---|
| H1 | Execution state is persistent | **CONFIRMED** |
| H2 | Persistence decays monotonically with horizon | **CONFIRMED** — no exception in tick or wall-clock time |
| H3 | Persistence exceeds a null | **CONFIRMED** — 5.5× the first-order Markov prediction at k=30; MI 30,000×+ its permutation null |
| H4 | Transition matrix stable across folds | **CONFIRMED WITHIN SCOPE** — 36/36 walk-forward cells positive, both available months agree; scope is 16 days |
| H5 | State propagates across instruments | **PENDING** — cross-market data being pulled |
| H6 | Not an artifact of a single episode | **CONFIRMED BY CONSTRUCTION** — Artifact A is excluded entirely |

No hypothesis was killed. H4's confirmation is real but narrow, and H5 is open.
