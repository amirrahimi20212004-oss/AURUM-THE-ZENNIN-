# M83 PHASE 7 — ECONOMIC REALITY CHECK

Pre-registered: **measured numbers only**. From M77, replicated on two
independent samples: round-trip friction **0.25 price units** (spread 0.15 +
2 × slippage 0.05); realised payoff **+1.750R / −1.193R** against a designed
2:1; **~46%** of stops overshoot by ≥ 0.15R; break-even win rate therefore
**40.5%**, not 33.3%.

M82 estimated edge through a model
(`|IC| × sd(y) × E[z | decile] × ATR_median`). M83 **measures it directly
instead**: the mean forward return of the extreme deciles of the feature,
converted to price units at the corpus median ATR. No model, no assumed
z-distribution.

One correction carried forward: M82 used a median ATR of 0.969 price units.
Measured on the same clean corpus, XAU/USD's median ATR is **1.0629**. The
larger value makes every edge below look *better* than M82's, so these are
the more favourable figures of the two.

## The friction constant applies to XAU/USD only

M77 measured 0.25 price units on **gold fills**. Aurum has never measured
spread or slippage on EUR/USD or NAS100. Applying gold's constant to an
instrument quoted at 1.08 or at 15,000 produces a number with no meaning.
Those rows are reported with the edge in native units and the ratio column
left as **NOT MEASURED**. This matters: mechanically applying 0.25 to
NAS100 yields "0.2× friction/edge", which would read as the only
economically viable result in the programme and is pure artifact.

## XAU/USD — the one instrument with measured friction

Bottom/top decile of `distance_from_prev_low`, mean forward return, at the
corpus median ATR of 1.0629 price units.

| scope | h | bottom decile | top decile | long/short spread | friction ÷ spread | verdict |
|---|---|---|---|---|---|---|
| ALL | 3 | +0.00348 ATR | +0.00626 ATR | **−0.00296 px** | — | **WRONG SIGN** |
| ALL | 12 | +0.01619 ATR | −0.01690 ATR | +0.03517 px | **7.1×** | insufficient |
| new_york | 3 | +0.03384 ATR | +0.01771 ATR | +0.01714 px | **14.6×** | insufficient |
| new_york | 12 | +0.13368 ATR | +0.04768 ATR | +0.09142 px | **2.7×** | insufficient |

### The h=3 row is the important one

h=3 is the horizon that replicated in all four years (Phase 6) and across
both OTC instruments (Phase 2) — the strongest surviving reading in the
programme. At that horizon, on the full corpus, **the extreme deciles are
ordered the wrong way**: the bottom decile returns +0.00348 ATR and the top
decile +0.00626 ATR. A position taken on the feature's own sign loses
0.00296 price units per trade **before any friction is applied at all**.

This is the decile profile of `m83_mechanism.md` Probe A stated in money:
the relationship is a hump, and the IC's negative sign describes the right
shoulder, not a tradeable gradient.

### The best number in the programme, decomposed

XAU/USD, New York, h=12, bottom decile: +0.14210 price units, against 0.25
friction — **1.76×** short. That is the most favourable figure Aurum has
ever produced. It is also mostly not the survivor:

| component | ATR | price units | friction ÷ component |
|---|---|---|---|
| total bottom-decile drift | +0.13368 | +0.14210 | 1.76× |
| — of which New York session drift | +0.11393 | +0.12110 | 2.06× |
| — **feature's own contribution** | **+0.01976** | **+0.02100** | **11.90×** |
| (New York excess over corpus baseline) | +0.08094 | +0.08603 | 2.91× |

**85% of that 1.76× is the New York session drift**, which is a clock
reading that M82 already measured and which is itself 2.06× short of
friction. `distance_from_prev_low` adds 0.021 price units on top — 11.9×
short on its own. Attributing the session's drift to the feature would be
laundering a known baseline into a new finding.

Both deciles are positive in New York, so there is no short side: the
"edge" is a difference between two positive drifts, and the top-decile
short would be shorting a rising bucket.

## EUR/USD and NAS100 — edge in native units, no ratio

| instrument | scope | h | long/short spread | friction | ratio |
|---|---|---|---|---|---|
| EUR/USD | ALL | 3 | +0.081 pips | NOT MEASURED | — |
| EUR/USD | ALL | 12 | +0.272 pips | NOT MEASURED | — |
| EUR/USD | new_york | 12 | +0.152 pips | NOT MEASURED | — |
| NAS100 | ALL | 3 | **−0.603 pts** | NOT MEASURED | WRONG SIGN |
| NAS100 | ALL | 12 | **−1.481 pts** | NOT MEASURED | WRONG SIGN |
| NAS100 | new_york | 12 | **−1.408 pts** | NOT MEASURED | WRONG SIGN |

EUR/USD's best reading is a **0.27 pip** decile spread at h=12. Aurum has
not measured EUR/USD friction, so no ratio is computed; it is enough to
record that the edge is a quarter of a pip, which is an order of magnitude
below any spread this instrument is quoted at.

NAS100's decile spread is negative at every scope and horizon tested — the
extreme deciles are ordered against the effect, in the same direction as
its ATR-normalised sign reversal in Phase 3.

## Verdict

Economics: **FAILED at every horizon, on every instrument, by a factor of
between 2.7× and 11.9× where friction has actually been measured** — and at
the single best-replicating horizon (h=3, full corpus) the position is
*directionally wrong before friction is considered*.

No threshold, position size or holding period changes this. The break-even
requirement is 40.5% under M77's measured payoff asymmetry; nothing in the
survivor inventory moves the win rate far enough from 50/50 to matter at a
friction-to-edge ratio of 7× or worse.
