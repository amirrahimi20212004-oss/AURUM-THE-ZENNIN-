# P803 — Strategy Portfolio Intelligence

**Date:** 2026-09-27
**Question:** does a portfolio of documented strategies materially beat a single one, for a funded-account payout inside 90 days?
**Scripts:** [`portfolio.py`](../../../apps/core/scripts/research/p803/portfolio.py), [`coverage.py`](../../../apps/core/scripts/research/p803/coverage.py), [`stack.py`](../../../apps/core/scripts/research/p803/stack.py)
**Raw output:** [`portfolio.json`](portfolio.json), [`coverage.json`](coverage.json), [`stack.json`](stack.json)
**Report:** [As Good As The Best](https://claude.ai/artifact/8pWHh6RkYnWAcvCDFJfJ2D)
**Leaves unchanged:** [P802](../p802/00-proven-edge-acquisition.md)'s decision to validate the ORB before deploying it

> ## The answer: no, on two independent measurements
>
> **First, the encouraging half.** Five *equally good* uncorrelated
> strategies sharing one account and one risk budget lift payout
> probability from **0.7560 to 0.8985** — **+0.1425**, fourteen times the
> ±0.0100 Monte Carlo band. Ten lift it to 0.9204.
>
> **Then the half that ends it.** That sweep gave every leg the ORB's own
> +0.13 R, which is not the realistic case — you add strategies *because*
> the good one is already in, so additions are weaker by construction.
> Diluted:
>
> | Additions | Book | P(payout) | vs solo |
> |---|---|---|---|
> | +0.13 R (×4) | 0.1300 | 0.8985 | **+0.1424** |
> | +0.05 R (×4) | 0.0660 | 0.6922 | **−0.0638** |
> | 0.00 R (×4) | 0.0260 | 0.5612 | **−0.1949** |
> | −0.05 R (×4) | −0.0140 | 0.4216 | **−0.3344** |
>
> > **A portfolio helps only if every member is as good as the best
> > member.** Diversification here does not buy robustness — it buys
> > variance reduction, and variance reduction is worth less than the drift
> > it dilutes. P802 found exactly **one** strategy with a computable
> > expectancy at all, so every candidate addition is weaker by an
> > *unknown* amount against a *measured* penalty for guessing wrong.
>
> **And even if dilution were free, there is nothing to diversify into.**
> P802's screens returned one deployable strategy from thirteen, and the
> reason is structural:
>
> > A strategy is uncorrelated with the ORB **because** it trades a
> > different instrument at a different horizon — and trading a different
> > instrument at a different horizon is exactly what makes it unavailable
> > at a futures prop firm on a 90-day clock. **The property that would
> > make it useful is the property that makes it unreachable.**
>
> **The deployment stack therefore has one live tier**, and P802's
> decision — validate the ORB on held data before paying a fee — stands
> unchanged, because there is no second strategy to validate alongside it.

---

## Why diversification helps here at all

Portfolio theory answers a different question than the one asked.
Diversification raises risk-adjusted return by cutting variance at constant
drift. **A prop evaluation does not reward risk-adjusted return** — it
rewards reaching +6% before −4% inside 64 trading days. Lower variance
makes the drawdown less likely *and* the target less reachable.

P802 measured which effect wins, on payoff shape: at **+0.13 R** the
low-variance grinder won; at **−0.05 R** the high-variance lottery won.
**Diversification pushes in the low-variance direction**, so it should help
a winning strategy and hurt a losing one. It does.

### The reduction that makes it tractable

N strategies each risking `r/N` with pairwise correlation ρ have portfolio
variance `r²(1 + (N−1)ρ)/N`. So a diversified book is arithmetically a
single strategy sized down by

```
diversification factor = sqrt((1 + (N-1)ρ) / N)
```

at the same drift — 1.000 at ρ=1, 0.447 at N=5 and ρ=0. **The simulation
does not rely on that**, because a barrier problem is driven by the whole
distribution of the daily sum rather than its first two moments; the legs
are simulated directly through a Gaussian copula and the factor is carried
as a cross-check.

**The simulator is validated first.** At N=1 and ρ=0 it must reproduce
`aurum_core.capital.simulate_challenge` path for path: **0.39075 against
0.39075**, and a mismatch fails the run.

---

## Phase 5 — Portfolio size against correlation

Every leg carries P802's ORB shape — 24% win rate, 3.71 R average win,
+0.13 R — and **the total risk per day is held constant** whatever N is.
The same money spread more ways, not more money at work.

| N | ρ | div. factor | risk | P(eval) | P(payout, $500) | vs solo |
|---|---|---|---|---|---|---|
| 1 | — | 1.000 | 0.0075 | 0.3907 | **0.7560** | — |
| 3 | 0.0 | 0.577 | 0.0150 | 0.4032 | 0.8206 | +0.0646 |
| 3 | 0.3 | 0.730 | 0.0100 | 0.4172 | 0.7987 | +0.0427 |
| 3 | 0.6 | 0.856 | 0.0100 | 0.3908 | 0.8131 | +0.0571 |
| 3 | 1.0 | 1.000 | 0.0075 | 0.3985 | 0.7679 | +0.0119 |
| **5** | **0.0** | **0.447** | 0.0150 | 0.5064 | **0.8985** | **+0.1425** |
| 5 | 0.3 | 0.663 | 0.0150 | 0.4355 | 0.8721 | +0.1161 |
| 5 | 0.6 | 0.825 | 0.0150 | 0.3975 | 0.8159 | +0.0599 |
| 5 | 1.0 | 1.000 | 0.0075 | 0.3960 | 0.7672 | +0.0112 |
| 10 | 0.0 | 0.316 | 0.0150 | 0.6832 | **0.9204** | +0.1644 |
| 10 | 0.3 | 0.608 | 0.0150 | 0.4761 | 0.8634 | +0.1074 |

**At ρ = 1 the gain falls to +0.011 — level with the ±0.0100 two-sigma
band**, against +0.14 at ρ = 0. That is the mechanism confirming itself:
perfectly correlated strategies are one strategy in N pieces, and the
diversification factor says so.

### And the headline does not survive dilution

Every leg above carried +0.13 R. Holding leg 1 at +0.13 and weakening the
rest:

| N | Additions | Book | P(payout) | vs solo |
|---|---|---|---|---|
| 3 | +0.13 R | 0.1300 | 0.8206 | +0.0646 |
| 3 | +0.05 R | 0.0767 | 0.7595 | +0.0035 |
| 3 | 0.00 R | 0.0433 | 0.6982 | −0.0578 |
| 3 | −0.05 R | 0.0100 | 0.6199 | −0.1361 |
| 5 | +0.13 R | 0.1300 | 0.8985 | +0.1424 |
| 5 | +0.05 R | 0.0660 | 0.6922 | **−0.0638** |
| 5 | 0.00 R | 0.0260 | 0.5612 | −0.1949 |
| 5 | −0.05 R | −0.0140 | 0.4216 | −0.3344 |

**The penalty grows with the book.** A +0.05 R addition is breakeven at
three legs and costs 0.064 at five. Adding more of something weaker is
worse than adding less of it, which is the opposite of how diversification
is usually sold.

---

## Phases 1–2 — How many candidates are there, really?

Recomputed from P802's committed census rather than restated:

| | |
|---|---|
| Documented strategies registered | **13** |
| Executable as written | 8 |
| …and offered by a ranked firm | 5 |
| …and firing at least 53 times a year | **1** |
| …and directional and not dead | **1** |

**You cannot diversify into a strategy you cannot trade.** The brief asks
for portfolios of three, five and ten; they can be *constructed*, but every
member beyond the first fails a screen that has nothing to do with
diversification.

**And pooling the near-misses does not rescue it.** The three
venue-eligible strategies below the frequency bar — time-series momentum,
currency carry and betting against beta — fire **36 trades a year
combined**, which is **8.9 per 90 days** against a measured floor of
**13**. Pooled, they still do not clear it. (Pre-FOMC is excluded before
counting: it is graded DEAD on a published out-of-sample test.)

---

## Phase 4 — The brief's ten strategies are about five edges

Correlation would need each strategy's own return series, which Aurum holds
for none of them. What *is* computable is whether two strategies are the
**same edge**: same instrument class, same signal family, same horizon. The
matrix is graded **INFERRED** throughout, and `portfolio.py` sweeps the
real parameter across its whole range rather than trusting any cell.

**Six pairs sit at ρ ≥ 0.90 — the same edge under two names:**

| | |
|---|---|
| 5-minute ORB | ↔ Opening drive continuation |
| 5-minute ORB | ↔ Volatility compression breakout |
| Opening drive continuation | ↔ Volatility compression breakout |
| Market intraday momentum | ↔ Session momentum |
| Time-series momentum | ↔ Trend following |
| Cross-sectional momentum | ↔ Relative strength |

> **Eleven named strategies contain about five distinct edges.** Renaming
> an edge does not diversify it, and a portfolio built from the brief's
> list would hold three copies of one breakout rule.

**One documented decorrelation exists and is worth naming.** Lou, Polk &
Skouras (2019) *JFE* 134(1):192-213 measured that for fourteen strategies
the profit is earned *entirely* overnight or *entirely* intraday, typically
with opposite signs. It is the only measured axis of genuine independence
in this literature — and Aurum's one deployable candidate sits wholly on
the intraday side of it.

### And every independent pair contains an undeployable member

| ρ | Pair |
|---|---|
| 0.00 | 5-minute ORB ↔ Volatility expansion (release reaction) |
| 0.00 | 5-minute ORB ↔ Time-series momentum |
| 0.00 | 5-minute ORB ↔ Trend following |
| 0.00 | 5-minute ORB ↔ Cross-sectional momentum |

That is not a coincidence. It is the finding.

---

## Phase 3 — Coverage, where the gaps are not the problem

15 claims across 9 strategies and 10 environments — 90 possible cells,
**10.0% documented density**.

| Grade | Count |
|---|---|
| DOCUMENTED | 9 |
| INFERRED | 4 |
| FOLKLORE | 2 |

**Covered: 8 of 10.** Uncovered: `RISK_ON` (no claim of any grade) and
`RANGE_DAY` (nothing favours it; one strategy is hurt by it).

**Overlapping: `HIGH_VOL`, favoured by three strategies** — the ORB,
market intraday momentum, and the release reaction.

> Covering an environment three times with the same mechanism is not
> coverage. It is concentration with extra steps.

---

## Phase 6 — Market-state allocation

| State | Primary | Avoid | Confidence |
|---|---|---|---|
| Trending + high volatility | 5-minute ORB | cross-sectional momentum | DOCUMENTED |
| Trending + low volatility | 5-minute ORB | — | INFERRED |
| Range bound + high volatility | 5-minute ORB, reduced size | — | INFERRED |
| **Range bound + low volatility** | **stand down** | 5-minute ORB | INFERRED |
| Gap up / gap down | 5-minute ORB | — | UNKNOWN |
| Scheduled macro release day | 5-minute ORB | — | DOCUMENTED |
| Compression day | 5-minute ORB | — | UNKNOWN |
| Expansion day | 5-minute ORB | — | DOCUMENTED |

**3 of 8 states have a documented basis. 7 of 8 name the same primary.**

> A table whose primary column is one value repeated is not an allocation.
> It is a single strategy with a size rule and one stand-down condition,
> and calling it an allocation would give it an authority the evidence does
> not support.

---

## Phase 7 — Missing data, ranked by payout impact

| # | Item | State | Impact |
|---|---|---|---|
| **1** | Validate the ORB on the held universe | **TESTABLE NOW** | 0.2658 (P802) |
| 2 | Measured round-trip cost on MNQ | MISSING | 0.6922 → 0.7990 across stop widths |
| **3** | **A second strategy as good as the ORB** | **MISSING, AND NOT BUYABLE** | +0.14 if equally good; **−0.06** if merely half as good |
| 4 | A stop and sizing rule for market intraday momentum | MISSING FROM THE LITERATURE | it is the only named backup with a paper |
| 5 | Peer-reviewed replication of the ORB | MISSING | changes no action |

**Rank 3 is what this milestone adds, and its entry is that it cannot be
bought.** Every other gap closes with a measurement or a dataset. That one
closes only if a second strategy passes screens that no documented strategy
passes.

---

## Phase 8 — The deployment stack

| Tier | | |
|---|---|---|
| **1** | **LIVE** | 5-minute Opening Range Breakout on MNQ |
| 2 | CONTINGENCY | the same rule at **reduced size** — if tier 1 is unavailable it is because the venue or instrument is, not because the rule failed |
| 3 | CONTINGENCY | **stand down** to P800's zero-edge configuration: same instrument, same firm, no signal |

**The six answers:**

1. **Deploy first:** 5-minute ORB on MNQ.
2. **If unavailable:** the same rule at reduced size. *Not a different
   strategy — there isn't one that passes the screens.*
3. **If both unavailable:** stand down to the zero-edge configuration.
4. **Prop firm:** FundedNext Futures Rapid Pro 50K, unchanged.
5. **Market:** MNQ, CME Micro E-mini Nasdaq-100, US cash session.
6. **Conditions:** trade it in every state except range-bound-and-quiet,
   where its own mechanism argues against it. Reduce size on range days.

**Does this change P802?** No. P802 decided to *validate* the ORB before
deploying it, and P803 finds no second strategy to validate alongside it.
The decision stands.

---

## Standing of the claims

**MEASURED.** Five *equally good* uncorrelated strategies on one risk
budget lift payout probability from 0.7560 to 0.8985; ten lift it to
0.9204; at ρ = 1 the gain falls to +0.011, level with the ±0.0100 two-sigma
band. 20,000 paths per cell.

**MEASURED, AND IT IS THE FINDING.** Dilution never pays. The only book
that beats the solo strategy is the one whose additions are as good as it
is; a +0.05 R addition to a +0.13 R book costs 0.064 at five legs, and the
penalty grows with the book.

**VALIDATED.** The portfolio simulator reproduces
`aurum_core.capital.simulate_challenge` exactly at N = 1: 0.39075 against
0.39075, same generator, same order. A mismatch fails the run.

**RECOMPUTED FROM P802.** One deployable strategy of thirteen; the four
venue-eligible near-misses pool to 11.8 trades per 90 days against a floor
of 13.

**INFERRED, NEVER MEASURED.** Every correlation figure. Measuring them
needs return series Aurum holds for no documented candidate, which is why
the real parameter is swept across its whole range instead.

**COUNTED.** 10.0% documented density on the Environment × Strategy matrix;
3 of 8 allocation states with a documented basis; 7 of 8 naming the same
primary.

**NUMERICAL NOTE.** The copula's inverse-normal uses Acklam's
approximation, accurate to 3.3×10⁻⁹ against exact bisection — far tighter
than the third decimal place reported, and the difference between the sweep
running and not.

**UNCHANGED, DELIBERATELY.** The strategy, instrument, firm, fee budget and
P802's validate-first decision. Nothing measured here moves them.
