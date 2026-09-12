# PHASE 1 — COT POSITIONING: FINDINGS

Run against `cot-prereg.md`, fixed before any result existed.
**Holdout (2024-01-01 →) was not opened and remains unread.**

## Effect Definition

```
net_t       = noncomm_long_t − noncomm_short_t
COT_index_t = percentile rank of net_t within the trailing 156 weekly
              observations [t−156, t−1]
```
Attached to price at **`release_date`** (CFTC publication), never the Tuesday
snapshot. Label: forward log return of the weekly close at h ∈ {1, 2, 4, 13}
weeks from the first weekly close at or after release.

## Economic Mechanism (the hypothesis under test)

Non-commercial (managed money) positioning is the standard proxy for
speculative crowding. When speculators are maximally long relative to their own
recent range, the marginal buyer is exhausted and the position is vulnerable to
forced unwind — so forward returns should be **lower**. Commercials, the other
side, are hedgers with inventory rather than directional conviction. The effect,
if real, is a crowding/unwind mechanism and should appear at multi-week
horizons, not at one week.

## Predictive Evidence

Discovery 2015–2019, validation 2020–2023. IC is Spearman; the ceiling is a
**block permutation** (13-week blocks, 2,000 draws, 95th percentile of |IC|),
which preserves positioning autocorrelation. Bootstrap is 2,000 resamples.

| sym | h | n | IC disc | ceiling | ratio | bootstrap 95% | n val | IC val | sign |
|---|---|---|---|---|---|---|---|---|---|
| GC | 1 | 104 | +0.0392 | 0.2191 | 0.18 | [−0.163, +0.235] | 209 | −0.0207 | FLIP |
| GC | 13 | 104 | −0.1490 | 0.5804 | 0.26 | [−0.307, +0.025] | 209 | +0.0052 | FLIP |
| SI | 13 | 104 | −0.1723 | 0.4879 | 0.35 | [−0.339, +0.015] | 209 | −0.1518 | SAME |
| CL | 13 | 89 | +0.1347 | 0.3129 | 0.43 | [−0.077, +0.333] | 209 | −0.3616 | FLIP |
| **E6** | **4** | 104 | **−0.2367** | 0.2130 | **1.11** | [−0.416, −0.035] | 209 | **+0.2016** | **FLIP** |
| **E6** | **13** | 104 | **−0.4266** | 0.3579 | **1.19** | [−0.607, −0.232] | 209 | **+0.2862** | **FLIP** |
| **B6** | **13** | 104 | **−0.6885** | 0.4801 | **1.43** | [−0.794, −0.556] | 209 | **−0.0194** | SAME |
| ES | 4 | 104 | −0.2116 | 0.3035 | 0.70 | [−0.374, −0.038] | 209 | −0.1133 | SAME |

*(full 24-cell table in `cot_results.json`)*

## Stability

**Cross-year:** of the 3 cells clearing their discovery ceiling, two reverse
sign in validation and the third retains **3%** of its magnitude
(B6 h=13: −0.6885 → −0.0194).

**Cross-instrument** at h=13, the horizon where the mechanism should be
strongest: 5 of 6 instruments show a negative discovery IC — the direction the
crowding hypothesis predicts — but only **3 of 6** preserve that sign into
validation, against a pre-registered threshold of 4.

**Cross-regime:** not reached. The volatility control is a filter applied to
surviving effects; running it on cells that already failed replication would be
a search for a rescue, which the pre-registration prohibits.

## Replication

| | discovery | validation | holdout |
|---|---|---|---|
| window | 2015–2019 | 2020–2023 | 2024-01-01 → |
| n per instrument | **89–104** | 209 | **unopened** |

## Promotion Recommendation: **REJECT**

Criteria 1 and 2 are jointly satisfied by exactly one cell of 24, and that cell
loses 97% of its magnitude in validation. Criterion 3 fails at 3 of 6.
Nothing reached criteria 4 or 5, and the holdout was therefore never opened.

## The reason this test could not have succeeded, and it is a design finding

The pre-registration warned the study was underpowered. It was worse than
forecast, and the cause is specific:

**The 156-week trailing window consumes the first three years of a history that
only begins in 2015.** Discovery (2015–2019) therefore contains just
**104 usable weekly observations**, not the ~260 the window implies. At n=104
the block-permutation ceiling runs **0.15 to 0.58** — so this design could only
have detected an effect 11× to 43× larger than the best contamination-free
result in nine milestones of OHLC work.

An IC of −0.69 was observed (B6 h=13) and still did not replicate. That is the
signature of a small sample, not of an edge.

**This is fixable and the fix is free.** The binding constraint is the vendor's
COT history, which starts 2015-01-06. The CFTC publishes Commitments of Traders
back to **1986** at no cost. A 1986–2015 backfill would add roughly 1,500
weekly observations per instrument — about 4× the current total — and would
drop the ceiling by roughly half. **Until that backfill exists, no COT result
from this vendor's window can carry weight, positive or negative.**

The honest status of the crowding hypothesis is therefore **not "rejected as
false" but "untested at usable power"** — and this report should not be cited
as evidence that COT positioning lacks predictive content.
