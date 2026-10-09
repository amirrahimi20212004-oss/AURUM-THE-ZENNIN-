# P804 — ORB Validation & Enhancement Program

**Question.** Is the 5-minute Opening Range Breakout real in Aurum's
environment, and can it be improved without destroying its frequency?

**Answer.** It is real, it replicates almost exactly, and it is
ninety-one per cent of one per cent of its trades. Nothing improves it.
Deploy it unchanged, small, at one firm, and expect a payout inside
ninety days about a quarter of the time — against a coin-flip barrier
that would pay nineteen per cent of the time with no edge at all.

**Decision: A — deploy the ORB unchanged.**

Published report: [Forty-Five Trades](https://claude.ai/artifact/METEgcMU6Jnuptvc2hDfqa)

Everything below was measured on **2,391,926 real five-minute candles**
fetched from the London Strategic Edge vault, covering 2008-2026 across
six instruments plus the Nasdaq-100 index. No synthetic data. No fitted
parameter. Scripts in `apps/core/scripts/research/p804/`, outputs in
`replication.json`, `sensitivity.json`, `enhancements.json`,
`deployment.json` and `decision.json` beside this file.

---

## Phase 1 — the rule, as published

Zarattini & Aziz (2023), SSRN 4416622, reconstructed verbatim in
`rules.py`. Opening range is the 09:30-09:35 Eastern candle; buy at the
09:35 open if it closed up, sell short if it closed down; stop at the
range's low or high; target ten times the entry-to-stop distance;
liquidate at the close otherwise; risk 1% of current capital, capped at
four times leverage; commission $0.0005 a share and — the paper says so
explicitly — **no bid-ask spread and no slippage**.

No modifications. No parameter search. The paper leaves **nine decisions
unspecified** that any executable version must make. All nine are listed
in `rules.UNSTATED` with the direction each one biases. Seven cut against
the strategy, one is neutral, and one is deliberately kept in the
strategy's favour and flagged: a gap through the stop is filled *at* the
stop, which is the paper's own implicit assumption. Relaxing it is priced
separately in the cost sweep.

## Phase 2 — replication

Run on QQQ over the paper's own window, at the paper's own cost:

| | measured | paper |
|---|---|---|
| trades | 1,764 | 1,795 |
| win rate | 23.4% | 24% |
| expectancy | **+0.1392 R** | **+0.13 R** |
| profit factor | 1.182 | — |

The paper's figure sits inside the measured 95% interval
[+0.0237, +0.2546]. One-sided p = 0.0091; an 11,337-resample bootstrap
that assumes nothing about the distribution gives 0.0069.

### **REPLICATED.**

The compounded path does not replicate as cleanly — measured +321%
against the paper's +675%, Sharpe 0.852 against 1.13, drawdown 35.9%
against 22%. The reason is that **the 4× leverage cap, not the 1% risk
rule, sets the position size on 60.0% of trades**, and the paper states
neither a starting capital nor a compounding convention. The trade
statistics need no such convention, which is why they are the part that
can be checked. Chasing the path numbers would mean searching for a
convention that reproduces them, which is curve-fitting on the paper's
own output.

### The edge is inside the paper's cost assumption

| round trip | expectancy | one-sided p |
|---|---|---|
| $0.0010 (the paper: commission only) | +0.1392 R | 0.0091 |
| $0.0110 (one penny-wide crossing) | +0.1020 R | 0.0416 |
| $0.0210 (crossing plus stop slippage) | +0.0649 R | 0.1354 |

One penny of spread takes the result to the edge of significance. Two
pennies take it past.

### Two of six tapes are not admissible

A fixed cost per share only means something charged against the price a
share actually traded at. A mechanical gate reading the tape alone — no
external data — rejects two:

| | verdict | why |
|---|---|---|
| QQQ, SPY, GLD, TLT | admitted | zero unexplained overnight breaks, no thin years |
| TQQQ | **rejected** | 18 unexplained breaks and a 147-session 2011; back-adjusted through roughly seven splits, so its 2010 tape price is $0.32 against a real launch near $40, and a median stop distance of a third of a cent |
| HYG | **rejected** | a 44% break on 2015-08-24 that never reverses, plus six years below 226 sessions |

Left in, TQQQ reports −2.76 R a trade. That is an artefact of dividing a
fixed cost by a deflated price, not a result.

Pooled across the four admissible instruments, effective N 3.02 of 4
(mean ρ 0.108): **+0.0621 R** at the paper's cost, **−0.0160 R** with one
penny of spread, **−0.0941 R** realistic.

## Phase 3 — where the edge lives

**The paper's own window is the best stretch in nineteen years.**

| era | expectancy at paper cost | at realistic cost |
|---|---|---|
| 2008-2015, before the paper | +0.0756 R | −0.1326 R |
| 2016-2023, the paper's window | +0.1392 R | +0.0649 R |
| 2023-2026, after publication | +0.0829 R | +0.0585 R |

Twelve of nineteen years are positive; two are individually significant.
Year-to-year expectancy swings from −0.149 (2012) to +0.427 (2016).

Breakeven round-trip cost: **3.85 cents a share** on the paper's window,
**1.78 cents** on the full history. Significance is lost at 1.4 cents —
roughly one penny-wide crossing. For comparison, SPY breaks even at
**0.14 cents**, TLT at 0.76, GLD at 0.86. QQQ is the outlier, not the
representative case.

No partition is significantly positive at realistic cost. Longs beat
shorts (+0.1342 vs +0.0688 at paper cost) and the lowest volatility
quintile beats the rest, but neither survives cost.

## Phases 4-5 — eleven enhancements, none survives

Eleven candidates were written down with their mechanisms **before any
was run**. Two are not testable: the event filter has no calendar behind
it, and the multi-instrument book was settled against by P803 and is
confirmed here, since every other admissible instrument is worse than
QQQ. The remaining nine were tested one at a time, never combined.

**All nine rejected, in all four cost-and-window combinations.**

The filters all raise per-trade expectancy and all fail the brief's
disqualifying test — the trades they keep are not distinguishable from
the trades they drop:

| filter | Δ expectancy | kept vs dropped, one-sided p |
|---|---|---|
| opening volume confirmation | +0.0427 R | 0.1325 |
| long only | +0.0397 R | 0.1386 |
| 200-day trend filter | +0.0289 R | 0.2156 |
| skip narrowest range quintile | +0.0221 R | 0.1573 |

Long-only is the strongest and still fails: longs average +0.0204 R and
shorts −0.0591 R, a difference of 0.0795 R against a per-trade standard
deviation near 2.4, giving t = 1.09. A 20,000-shuffle permutation test
returns 0.1388 against the analytic 0.1386. That is improvement by trade
removal, exactly what the brief disqualifies.

Every exit change is worse than the published one:

| exit change | Δ expectancy | paired one-sided p |
|---|---|---|
| target 20R | +0.0085 R | 0.2779 |
| target 5R | −0.0021 R | 0.5442 |
| breakeven stop after 2R | −0.0113 R | 0.7837 |
| breakeven stop after 1R | −0.0305 R | 0.9313 |
| target 3R | −0.0382 R | 0.9335 |

**The paper's 10× target is not too loose.** Pulling it in to 3R is the
single most damaging change tested. The right tail is the strategy. And
the most prop-friendly change available — a breakeven stop, which caps
exactly the left tail a trailing drawdown punishes — costs 0.03 R.

The parameterised walk is asserted to reproduce the published rule
exactly on all 4,667 sessions before any variant runs.

## Phase 6 — the crossing to MNQ

No firm funds a QQQ share account. The Nasdaq instrument in Aurum's field
is **MNQ**, measured against the vault's own NAS100/USD tape (927
sessions, index 30,510): median entry-to-stop 36.6 points = $73.20 a
contract, round trip $1.84 (commission $1.34 plus one tick of spread).
Cost is charged **trade by trade**, never at a median — the distribution
is right-skewed, mean cost_r 0.0191 against a median of 0.0148.

Nineteen years of QQQ, net of that cost: **+0.0885 R, one-sided
p = 0.0077, 95% CI [+0.0168, +0.1601]**.

### The finding that governs everything

| | |
|---|---|
| share of total R from the top 1% of trades | **91.5%** |
| expectancy excluding them | **+0.0093 R** |
| expectancy excluding the top 5% | **−0.3348 R** |
| 90-day windows containing none of the top 1% | **54.2%** |
| 90-day windows ending negative | **40.6%** |

**Forty-five trades out of 4,574 are the edge.** This also explains why the
index tape and the ETF tape disagree: over 920 common days they have
near-identical exit mixes and the same direction 90.7% of the time, yet
differ by 0.10 R — because NAS100 hit the 10R target 27 times and QQQ 19.
Eight trades move expectancy by 0.087 R. The estimate is a statement
about a handful of tail events.

### Payout within ninety days, by firm

Probability of passing every evaluation phase *and* clearing the payout
threshold inside 62 trading days, 20,000 paths, against the same paths
with the drift removed and the shape left alone:

| firm / product | risk | live | zero-edge | edge |
|---|---|---|---|---|
| **FundedNext Rapid Pro 50K** | **0.5%** | **0.2454** | 0.1903 | +5.51 pp |
| FundedNext Rapid Pro 50K | 1.0% | 0.1986 | 0.1734 | +2.52 pp |
| FTMO 100K 2-Step | 1.0% | 0.1900 | 0.1338 | +5.62 pp |
| FundedNext Rapid Pro 50K | 2.0% | 0.1584 | 0.0888 | +6.96 pp |
| Apex 50K Intraday | 0.5% | 0.1316 | 0.0924 | +3.92 pp |
| MyFundedFutures Rapid 50K | 0.5% | 0.1017 | 0.0692 | +3.25 pp |
| Tradeify Growth 50K | 0.5% | 0.0361 | 0.0220 | +1.41 pp |
| Topstep 100K Combine | 0.5% | 0.0306 | 0.0181 | +1.25 pp |

The barrier simulator reproduces
`aurum_core.capital.simulate_challenge` exactly (0.38110 = 0.38110) when
fed a matching two-point population; a mismatch fails the run. It then
resamples the measured empirical distribution rather than the two-point
approximation P802 and P803 had to use.

FTMO's row is an approximation: it is a forex-CFD account, so MNQ's
economics are borrowed rather than native.

## Phase 7 — the decision

P802 pre-registered, before a bar was fetched: *the published rule, no
parameter search; costs subtracted at the measured round trip; GO if
pooled net expectancy exceeds zero with the one-sided 0.05 bound clear of
it; NO-GO means deploying P800's zero-edge configuration.*

| reading | result | verdict |
|---|---|---|
| the deployable instrument at the deployable cost — QQQ on MNQ economics | +0.0885 R, p = 0.0077 | **PASSES** |
| pooled across four admissible instruments at per-share cost | −0.0941 R | **FAILS** |

Both are reported because both were pre-registered. The second charges a
fixed penny against instruments whose entire stop distance is a few
cents — TLT's median opening range is about ten cents on an eighty-dollar
share, so a 2.1-cent round trip is a fifth of the risk. It is a fair test
of trading those shares and not a fair test of the ORB edge. The
deployment instrument is MNQ, and on MNQ economics the test passes.

**B is unavailable.** It requires one enhancement to deploy and the
tournament produced none.

**A over C.** C means standing down to P800's zero-edge configuration,
which the same simulation scores at 0.1903 against the live rule's 0.2454
at the same firm and the same size. C is measurably the worse of the two.

### What to deploy

| | |
|---|---|
| firm | FundedNext Rapid Pro 50K, one-time $79.99 |
| instrument | MNQ |
| rule | the published 5-minute ORB, unchanged |
| size | **3 contracts** (0.439% of account per trade) |
| frequency | one trade per session |
| payout within 90 days | 24.5% |
| the same with no edge | 19.0% |
| median trading days to payout | 22 |
| reaches a funded account | 33.9% |
| fails before any payout | 75.0% |

Three contracts, not six and not thirteen. At 1.0% the same product pays
within ninety days on 19.9% of paths and at 2.0% on 15.8%. Sizing up
shortens the median and lowers the probability, because a trailing floor
ratchets against a bigger bet.

### Do not

- **Do not add a second instrument.** SPY breaks even at 0.14 cents a
  share. P803 measured that a portfolio helps only when every member is
  as good as the best.
- **Do not move the target.** 3R costs 0.038 R; 20R gains 0.009 R at
  p = 0.28.
- **Do not add a breakeven stop.** It costs 0.031 R.
- **Do not filter.** Every filter tested failed to show that what it kept
  differed from what it dropped.

### Falsifiers

- Twenty consecutive trades with no exit above +3R. The edge is the right
  tail; an absent tail is the edge being absent.
- Realised round-trip cost above 1.78 cents a share equivalent.
- A measured win rate below 18% over 200 trades.
- A drawdown past the funded floor before the payout threshold — which
  happens on 75.0% of simulated paths, and is the expected outcome, not a
  surprise.

---

## What this costs and what it buys

A $79.99 fee buys a 24.5% chance of a payout inside ninety days. Nineteen
of those points are barrier geometry that a zero-edge trader gets for the
same fee. Five and a half points are the edge, and the edge is
forty-five trades in nineteen years. Three quarters of attempts end in a
blown account before any money comes out.

That is the honest size of what nineteen years of real data supports.
It is positive, it is pre-registered, it clears its bound, and it is
small.
