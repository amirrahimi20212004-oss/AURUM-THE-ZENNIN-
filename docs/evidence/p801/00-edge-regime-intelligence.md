# P801 — Edge Regime Intelligence

**Date:** 2026-09-25
**Question:** which proven edge should Amir trade, under what market conditions, and can Aurum detect those conditions before capital is deployed?
**Scripts:** [`regimes.py`](../../../apps/core/scripts/research/p801/regimes.py), [`census.py`](../../../apps/core/scripts/research/p801/census.py), [`framework.py`](../../../apps/core/scripts/research/p801/framework.py)
**Raw output:** [`regimes.json`](regimes.json), [`census.json`](census.json), [`framework.json`](framework.json)
**Report:** [Twenty-Four Years](https://claude.ai/artifact/FoR2AjFCdJiSmtMKSUpbKe)
**Builds on:** [P800](../p800/00-external-edge-acquisition.md)

> ## The answer
>
> **The hypothesis is testable and it does not survive its own
> arithmetic.** A regime filter spends *firings* to buy *expectancy*, and
> P800 measured that an edge needs six firings in 90 days to resolve the
> barrier at all. Pricing that trade directly:
>
> | Base edge | Firings | Best filter | Verdict |
> |---|---|---|---|
> | +0.05 R | 64 | 20% selectivity, **+0.0508** | worth it — *if perfect* |
> | +0.02 R | 64 | **nothing positive at any selectivity** | even perfect separation loses |
> | +0.05 R | 21 | **every selectivity negative** | 21 × 0.2 = 4 firings |
>
> And a real filter is not perfect. Keeping 30% of firings, it must reach
> **75–100% of perfect separation** just to break even.
>
> **Validating that it does would take 6,057 trades — 24 years at the one
> trade a day P800 found viable.**
>
> **Environment detection is not the missing piece.** Frequency and base
> expectancy are *prerequisites* for it to matter, and Aurum has neither
> in any edge it has tested. The route to a validatable regime filter runs
> through a **bigger edge**, not through better regime features: at +0.20 R
> the same validation needs 114 in-regime trades instead of 1,817.
>
> ### The recommendation
>
> **Deploy P800's plan unchanged, and add one thing that costs nothing:
> log the volatility regime at every trade.** It is the only action here
> that both fits the 90-day window and moves the regime question forward —
> because what Aurum lacks is not architecture, it is *labelled trades*,
> and trading is how they are made.

---

## Test one — Aurum already ran the regime experiment and nobody read it

M109's `phase2_regimes` splits the one established effect in this
repository — the 08:30 ET macro release reaction — by volatility, trend
and cross-asset regime across four instruments, and grades each side. It
has been committed for a year. Read as a sign test, where the null is that
which side survives is a coin flip:

| Dimension | Winner | Agree | p (two-sided) | Family bar | Clears |
|---|---|---|---|---|---|
| **VOLATILITY** | HIGH | **4 of 4** | 0.1250 | 0.0167 | no |
| CROSS_ASSET | OFF | 3 of 4 | 0.6250 | 0.0167 | no |
| TREND | — | 2 of 4 | 1.0000 | 0.0167 | no |

**The p floor of this design is 0.1250.** Four instruments in perfect
agreement is the strongest statement four coin flips can make, and the
family bar is 0.0167. The test *cannot certify a regime effect however
real it is* — the same arithmetic ceiling P600 found in M105, in a
different milestone, unnoticed until now.

**The volatility split is still the one to note.** HIGH alive and LOW dead
on all four instruments is consistent with the mechanism — a release moves
a market that is already moving. It is *consistent with*, not *established
by*, this test.

**The trend split is 2–2.** EUR/USD and BTC/USD say mean-reverting;
USD/JPY and XAU/USD say trending. A framework that reported a trend regime
from this data would be reporting its own prior.

A second look closes the same way: M109's 24 instrument-month cells carry
a realised volatility *and* a status, so they could in principle test the
same thing. They cannot — **20 of 24 are alive**, and a nearly constant
outcome discriminates on nothing.

---

## Test two — what a *perfect* filter would be worth

The accounting is deliberately generous to the filter. If the
unconditional expectancy is `μ` and the filter trades a fraction `s` of
the time, then in-regime expectancy is **at most** `μ/s`, and exactly
`μ/s` only when every rejected firing had expectancy zero. A real filter
does worse than every row below.

**64 firings, +0.05 R base**

| Selectivity | Kept | In-regime R | P(pass) | vs always-on | Expired | Resolvable |
|---|---|---|---|---|---|---|
| 100% | 64 | 0.0500 | 0.3649 | — | 0.001 | — |
| 50% | 32 | 0.1000 | 0.3903 | +0.0255 | 0.080 | yes |
| 30% | 19 | 0.1667 | 0.4098 | +0.0449 | 0.049 | yes |
| **20%** | **13** | **0.2500** | **0.4157** | **+0.0508** | 0.164 | yes |
| 10% | 6 | 0.5000 | 0.3584 | −0.0065 | 0.522 | no |
| 5% | 3 | 1.0000 | 0.2979 | −0.0670 | 0.702 | yes |

**64 firings, +0.02 R base** — nothing positive *and* resolvable at any
selectivity. The best cell is +0.0038 at 75%, inside the Monte Carlo band.

**21 firings, +0.05 R base** — every selectivity negative. At 20% that is
four firings, and 100% of paths go unresolved.

> The curve turns over because filtering buys drift and sells *draws*.
> Below the cut-off the paths stop failing and start **expiring**, which
> is a different failure with a different remedy.

---

## Test three — how accurate must a *real* filter be?

A real filter keeps a fraction `s` of firings and captures a fraction `c`
of the expectancy, so in-regime expectancy is `μ · c/s`. Only the ratio
matters, and it has a floor everyone forgets:

* **c/s = 1.0** → the filter is *indistinguishable from random*.
* **c/s = 1/s** → the filter is *perfect*.

A filter that keeps 30% of firings and captures 30% of the expectancy has
done nothing at all, at the cost of 70% of the trades.

| Base | Keep | Breakeven c/s | Maximum possible | Fraction of perfect required |
|---|---|---|---|---|
| +0.05 R | 30% | 2.50 – 3.33 | 3.33 | **75% – 100%** |
| +0.05 R | 50% | 2.00 | 2.00 | **100%** |
| +0.02 R | 30% | *unreachable* | 3.33 | even perfect loses |

---

## Phase 1 — Eleven families, classified on evidence *today*

| Strength today | Count |
|---|---|
| STRONG | 1 |
| MODERATE | 2 |
| WEAK | 7 |
| DEAD | 1 |

The one family graded **STRONG** is Aurum's own release-reaction result,
and it is strong precisely because it is *new* — nothing has had time to
crowd it. It also has no directional content, which is why P800 could not
deploy it. **Novelty and tradability pull in opposite directions across
this whole table.**

Phase 3 scores four forces separately, because they fail differently: an
edge can have excellent replication and no capacity left. Short-term
reversal has MEDIUM replication and **LOW capacity** — the returns are
concentrated in exactly the illiquid names that cannot absorb size.

---

## Phase 2 — The Environment × Edge matrix, and how empty it is

**20 claims across 11 families and 6 dimensions, of 66 possible cells.**

| Grade | Count |
|---|---|
| DOCUMENTED | 14 |
| INFERRED | 3 |
| FOLKLORE | 3 |

**Documented density: 21.2%.** The rest is blank, inferred or folklore. A
framework that fills those cells to look complete is filling them with its
author's priors.

### The asymmetry that is awkward for this brief

| Direction | Documented claims |
|---|---|
| When to **trade** | 9 |
| When to **stand down** | 5 |

**And 4 of those 9 come from one paper** — Gao et al. (2018), which states
four conditionals in a single results section. Strip it out and 5 selection
claims face 5 avoidance claims.

The strongest conditional result in the whole literature is a *negative*
one: Daniel & Moskowitz (2016), *JFE* 122:221-247 measured that momentum
crashes are **partly forecastable** — 14 of the 15 worst momentum returns
came when the past two-year market return was negative and the
contemporaneous return was positive.

> A system asked to **rank** edge families by environmental support is
> asking the literature a question it has mostly not answered, while
> ignoring the question it *has* answered, which is when to stop.

---

## Phase 4 — The regime state vector (design only)

| Dimension | Available | Computable today | Detection lag |
|---|---|---|---|
| VOLATILITY | HELD | **yes** | one window (M109 used 1,440 min) |
| TREND | HELD | **yes** | one window |
| CORRELATION | HELD | **yes** | one window |
| LIQUIDITY | **MISSING** | no | immediate, if it existed |
| MACRO | PARTIAL | no | zero for the calendar |
| SESSION | **MISSING** | no | zero |

**Three of six axes, not six.** An honest reading Aurum could emit
tomorrow is `VOLATILITY=HIGH | TREND=MEAN_REVERTING | CROSS_ASSET=OFF` —
and of those three, one has a consistent sign, one splits 2–2, one splits
3–1.

* **LIQUIDITY is the gap that matters most.** `HistoricalBar` has no
  bid/ask field — open item B-03 — so Aurum cannot measure a spread, a
  liquidity regime, *or* the round-trip cost that P800 found decides the
  programme's sign.
* **SESSION rests on a clock the repository has caught moving.** M108
  measured the calendar's UTC offset changing between 2025-09-17 and
  2025-12-04, and sessions/DST are explicitly not implemented.

---

## Phase 5 — The similarity engine, and the number that sizes it

**Method**, deliberately the simplest thing that could meet the bar:
trailing z-scores per dimension (never full-sample — that uses the future
to label the past); similarity as `1 −` normalised Euclidean distance over
**documented dimensions only**; and **UNKNOWN rather than 0.50** where no
documented claim exists, because a midpoint score is a claim.

**Exclusions, each with a reason:** any full-sample normalisation; the
TREND dimension until something beats a 2–2 split; SESSION until the
calendar stops moving; anything whose detection lag exceeds the holding
period — a label that arrives after the trade closes is a post-mortem, not
a filter.

### How much history

Validating the filter means showing its in-regime expectancy differs from
the unconditional one by enough to clear the measured breakeven. At a 1:2
payoff the per-trade variance is exactly 2 R², so:

| Base | Keep | Δ to detect | Trades in regime | Total trades | Years at 1/day |
|---|---|---|---|---|---|
| +0.05 R | 30% | 0.1167 R | 1,817 | **6,057** | **24.0** |
| +0.05 R | 50% | 0.0500 R | 9,893 | 19,786 | 78.5 |
| +0.02 R | 30% | — | *unreachable* | — | — |

**This is not a data-acquisition problem a vendor solves.** Aurum holds two
years of minute bars on thirteen instruments. The effect being tested is
small relative to per-trade variance, and no amount of resolution fixes a
signal-to-noise ratio.

**The one escape is real and quantified.** Sample size scales with
`1/Δ²`, so a bigger base expectancy collapses it quadratically: at +0.20 R
the same validation needs **114** in-regime trades instead of 1,817 — about
a year and a half rather than twenty-four.

---

## Phase 6 — The daily ranking, designed to be mostly empty

```
2026-09-25   VOLATILITY=HIGH | TREND=n/a | CROSS_ASSET=OFF
------------------------------------------------------
Market intraday momentum        0.71     3 documented claims
Release volatility expansion    0.64     1 documented claim
Cross-sectional momentum        AVOID    crash state matched
Trend following                 UNKNOWN  0 computable claims
Currency carry                  UNKNOWN  0 computable claims
... 6 further families          UNKNOWN
```

Two things about that mock-up are the design: **AVOID is a first-class
verdict**, because the literature is better at avoidance than selection;
and **UNKNOWN outnumbers everything else**, which is the honest state
rather than a defect to engineer away.

---

## Phase 7 — Edge × Firm, and why the matrix is degenerate

| Deployable at any firm | 2 of 11 |
|---|---|
| Market intraday momentum | 64 firings, futures, directional — WEAK today |
| Opening range breakout | 64 firings, futures, directional — WEAK today, **no primary academic source located** |

**The firm axis does not discriminate.** An edge that fires three times a
quarter fails at every firm; an edge that fires sixty-four times works at
all of them. **Firm choice and edge choice are separable** — which is why
P800 could answer the firm question without an edge, and why this
milestone does not revisit it.

---

## Phase 8 — Data audit, ranked by payout impact

| Rank | Dataset | State | Payout impact |
|---|---|---|---|
| **1** | **Bid/ask quotes on the traded instrument** | MISSING | P(payout) **0.2802 → 0.6437** across the stop range |
| **2** | **Macro consensus and actual (the surprise)** | MISSING | **+0.015 to +0.164** on the pass probability |
| 3 | CME futures bars (MES, MNQ, M6E) | MISSING | unquantified |
| 4 | Session and holiday calendar with DST | MISSING | unquantified, and lower than it looks |
| 5 | LSE minute bars, 13 instruments, 2 years | **HELD** | already spent |
| 6 | Options chains and implied volatility | MISSING | **zero inside 90 days** — no ranked firm offers options |

**The top two are not exotic: a spread and a consensus number.** Neither is
an institutional dataset, an alternative data feed or a vendor
relationship, and both outrank every dataset that is one. The framework
this milestone was asked to design needs a liquidity dimension it cannot
compute and a macro dimension it can only half compute — and both gaps are
those same two rows.

*Correction to the record:* the `marketdata` README still describes the
London Strategic Edge adapter as "adapter-boundary-only". That text is
**stale** — the adapter is live against `api.londonstrategicedge.com/vault`
and raises only when the key is absent, which is how M105–M109 obtained
two years of minute bars.

---

## Phase 9 — The six questions

**1. Which edge family?** None *on regime grounds*. The one family graded
STRONG has no direction. The one family that clears the frequency screen,
is directional, and exists in futures is **intraday momentum**, graded
WEAK and never tested here. Trade it as P800 specified — as a risk process
with an assumed edge of **zero** — not because a regime says so.

**2. Which market?** MES, one trade a day, 20-point stop, 3 contracts.
Unchanged from P800 and unaffected by anything measured here.

**3. Which prop firm?** FundedNext Futures Rapid Pro 50K. Unchanged.

**4. Which environment to monitor?** **Volatility, and only volatility.**
It is the one dimension Aurum can compute today whose sign is consistent
across instruments. Monitor it as a **log, not a filter**: record the
regime at every trade so the filter can one day be tested, and do not act
on it yet.

**5. What conditions before a trade?** P800's, and none of them is a
regime: measured `cost_r` under 0.027 at a 20-point stop; fee budget
intact; US cash session. A regime precondition would cost firings the
measured breakeven says it cannot repay.

**6. What invalidates the trade?** `cost_r` ≥ 0.027 → the venue is not
viable at any stop this account can size. Fee budget exhausted → stop. A
funded account reached → the plan ends. **Added by P801:** if the
volatility log ever shows an in-regime difference large enough to clear
the breakeven concentration, revisit — and the sample size to establish
that is in phase 5.

---

## Standing of the claims

**MEASURED.** At +0.05 R and 64 firings, a perfect filter at 20%
selectivity is worth +0.0508; at +0.02 R nothing is positive and
resolvable at any selectivity; at 21 firings every selectivity is
negative. 20,000 paths per cell.

**MEASURED.** A real filter keeping 30% of firings must reach 75–100% of
perfect separation to break even.

**DERIVED.** Validating that takes 6,057 trades — 24.0 years at one trade
a day — from a per-trade variance of 2 R² that is arithmetic, not an
estimate.

**MEASURED, NOT CERTIFIED.** M109's volatility split agrees 4 of 4 that
HIGH is where the effect lives, at p = 0.1250 against a family bar of
0.0167. **The design's p floor is 0.1250**, so it could not have cleared
the bar however real the effect.

**COUNTED.** The documented Environment × Edge matrix is 21.2% dense, with
9 selection claims (4 from one paper) against 5 avoidance claims.

**UNCHANGED FROM P800, AND DELIBERATELY.** The market, the firm, the stop,
the sizing and the probability. Nothing measured in P801 moves them.

**NOT MEASURED.** Whether a volatility filter would in fact help. That is
what the log is for, and this milestone's finding is that the sample to
answer it does not yet exist and cannot be bought.
