# M84 — Edge Source Audit

Whether Aurum's failure is caused by **(A)** no exploitable edge in the
available data, **(B)** an edge invisible to the current representation,
**(C)** an edge destroyed by execution, or **(D)** an edge requiring a different
timescale. A system audit, not a search: no alpha discovery, no feature
generation, no optimisation, no strategy design.

**Answer: A, with a qualification that matters.** An edge exists in the data —
small, real, and reproducible across two independent instruments and four
years. It is one to two orders of magnitude too small to pay measured friction,
it is non-monotone, and it is a property of how the instrument is quoted rather
than of the market being quoted.

**Decision (Phase 7): E — stop market-edge discovery entirely.**

Read [`final-statement.md`](final-statement.md) and [`decision.md`](decision.md)
first.

## Contents

| file | phase | what it establishes |
|---|---|---|
| [`information-inventory.md`](information-inventory.md) | 1 | What Aurum has, what it lacks — and that **volume is present, fully populated, and was never used** |
| [`failure-attribution.md`](failure-attribution.md) | 2 | One root cause per failed finding: **7 of 15 were the instrument, not the market** |
| [`counterfactual.md`](counterfactual.md) | 3 | Five counterfactuals scored; **none scores High** |
| [`timescale.md`](timescale.md) | 4 | Information density per timescale; the friction barrier falls 81× with horizon, and **7 of 7 crossing cells sit below their own noise ceiling** |
| [`execution-audit.md`](execution-audit.md) | 5 | Break-even requires **18×–357×** more explained variance than exists |
| [`efficiency.md`](efficiency.md) | 6 | 921,119 states, 290 trades; another 1,000,000 states moves every cell **further** from break-even |
| [`decision.md`](decision.md) | 7 | Why A, B, C and D are rejected and E is chosen |
| [`final-statement.md`](final-statement.md) | 8 | What was proved, disproved, what stays unknowable, and where a year should go |

## Headline numbers

| | |
|---|---|
| Best contamination-free IC (XAU/USD, 15 min) | **−0.0136** |
| IC required to break even at that horizon | **0.1002** |
| Variance explained: observed vs required (60 min) | **0.0125%** vs **0.22%** |
| Break-even win rate, realised payoff 1.750:1.193 | **40.54%** (designed: 33.33%) |
| Observed win rate | **29.20%** — below break-even even with perfect execution |
| Friction shortfall at an impossible **zero** spread (60 min) | **1.66×** |
| History needed for the affordable horizons to be measurable | **20–244 years** |

## Reproducing

`apps/core/scripts/research/m84/` regenerates every number. Set
`AURUM_M83_WORKDIR` to a scratch directory holding the M81/M83 corpora, then:

```
python apps/core/scripts/research/m84/timescale.py        # phase 4: information density
python apps/core/scripts/research/m84/horizon_sweep.py    # phase 4: friction vs horizon
python apps/core/scripts/research/m84/longhorizon_null.py # phase 4: block-permutation calibration
python apps/core/scripts/research/m84/execution.py        # phase 5
python apps/core/scripts/research/m84/efficiency.py       # phase 6
```

`execution.py` and `efficiency.py` are pure arithmetic over measured constants
and need no corpus.

## Scope limits

- The 2024-07-01 holdout has still never been read.
- Friction was measured on XAU/USD fills only, and **0.15 of the 0.25 is an
  assumed spread**, not a measured one. Phase 7 quantifies exactly how much
  that can matter: not enough to change the verdict.
- Daily candles cannot be built for XAU/USD at all — 538 windows considered, 0
  built. One of the five requested timescales is unexaminable.
- The exchange-traded market-type conclusion rests on one instrument.

## Verification status of the ported scripts

The scripts in `apps/core/scripts/research/m84/` were reformatted after
producing the numbers in this directory, so each is re-run against the
originals rather than assumed equivalent.

| script | status |
|---|---|
| `execution.py` | **byte-identical** to the run that produced Phase 5 |
| `efficiency.py` | **identical** on every numeric row (the only textual change is the header label `σ` → `SE`, to clear a ruff ambiguous-character rule) |
| `horizon_sweep.py` | **identical**, 24 of 24 rows |
| `timescale.py` | **identical**, 12 of 12 rows |
| `longhorizon_null.py` | **identical** on every number across 7 cells; only wall-clock timings differ |
| `shorthorizon_null.py` | **identical** on both cells |

**All six verified.** Every number in this directory is reproducible from
committed code.

The `5m h=72` control measurement, pending when this package was first
committed, has since completed: |IC| 0.00801 against a block ceiling of
0.00766, a ratio of **1.05×**. It is the only cell that is both fully
measurable (n=243,676) and close to affordable (2.1× friction), and it sits
essentially at its own noise floor.
