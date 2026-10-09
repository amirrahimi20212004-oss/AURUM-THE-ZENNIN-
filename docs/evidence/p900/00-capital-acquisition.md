# P900 — Capital Acquisition Optimisation

**Objective:** maximise the probability of a first funded payout. Not
return, not Sharpe, not CAGR.

**Inputs admitted:** only findings from P800–P834 that survived
validation and audit. Every number below is either measured in this
milestone on those inputs, or is an assumption that is named as one.

---

## The answer first

**No ORB configuration in P800–P834 has a validated edge.** P834's
verdict was A: the evidence-grade population returns +0.00140 R per
trade, day-clustered t +0.36. Under this brief's rules 1–4, every
instrument-, timeframe-, session- and regime-level "edge" is excluded:
the ones that cleared the family-wise null failed transfer, the ones
that transferred missed the null, and the 1- and 5-minute ranges were
look-ahead.

**So what is optimised here is a risk process on a zero-edge trade, not
a strategy.** That is not a dead end. P825 established that a driftless
series clears a symmetric challenge 25–40% of the time, and a prop
account's loss is capped at its fee. The probability of a first payout
is therefore governed by firm geometry, sizing, contract granularity,
friction and the clock — all of which *are* measured.

| | |
|---|---|
| Firm | FundedNext Futures Rapid Pro 50K (P800, PRIMARY_FULL grade) |
| Instrument | MES — CME Micro E-mini S&P 500 |
| Rule | 30-minute opening range, resting stop entry, stop 1.5×OR, target 1.0R, exit 15:55 ET |
| Risk per trade | **2.0% of starting balance** (median 5 contracts, realised 1.79%) |
| Trades per day | **1** |
| Budget | **$500** fees (6 attempts at $79.99) |
| **P(first payout in 90 days)** | **0.64** if the funded consistency rule is absent; **0.37** at a 50% cap; **0.31** at a 40% cap |
| Range across edge scenarios | ±0.02 around each figure |

The consistency-rule percentage on FundedNext's funded account is the
largest unresolved input. It moves the answer by a factor of two and
it is a published rule nobody has looked up.

---

## Part 1 — Current evidence audit

### What is validated, and what is not

| Question | Validated answer | Milestone | Statistic | Confidence | Weakness |
|---|---|---|---|---|---|
| ORB configuration with strongest evidence | **None has an edge.** 15/30/60-min ranges are *measurable*; 1- and 5-min ranges are look-ahead | P834 | pooled +0.00140 R, t +0.36; ladder after controls +0.009 / −0.002 / −0.001 / +0.003 / +0.005 | High that no edge is shown | A small edge (<0.008 R) cannot be excluded |
| Instrument with strongest evidence | **None validated.** SOXL cleared the null but failed transfer and is not tradeable at any target firm | P834, P816 | SOXL/60 t +3.81, holdout −0.003 | High | — |
| Instrument to *use* | **MES** — chosen on validated cost and granularity, not edge | P831, P834, P800 | ES spread 0.330 bp (measured, 1-s tape); 99.6% of sessions sizeable at 2% | High | Micro commission is ASSUMED ($1.00 RT) |
| Timeframe | **30-minute range.** Chosen on granularity and payoff shape, not edge | P834, this study | 58.5% of trades resolve at ±1R vs 19.8% for US2000/60 | High | 60-min has lower friction but resolves too slowly |
| Session | **US cash open, 09:30 ET.** The only session P834 tested after the resolution correction | P834 | — | Medium | Other sessions untested post-correction |
| Volatility regime | **None.** No regime cell cleared; day-of-week (no mechanism) reached \|t\| 2.86 | P834 | best regime t +2.24 vs ceiling +3.06 | High | Macro-event calendar unavailable (P804) |
| Execution model | **Resting stop-market at the range level, bracket anchored to the fill, no delay, no limit variants** | P832, P833 | no order type beats the resting stop per attempt; waiting never helps; stop exit 0.3107 bp/trade | High | Queue position unavailable |
| Entry slippage | **Half-spread, already inside the spread charge.** No separate charge | P832 | P831 double-counted 0.2938 bp | High | — |
| Bar convention | **Never use a range one bar long on its own tape** | P834 | +0.034 R look-ahead at 5m-on-5m, +0.027 R at 1m-on-1m | High | — |
| Firm rules | FundedNext Rapid Pro 50K: 6% target, 4% EOD trailing locking at start, no daily limit, $250 first payout, $79.99 | P800 (retrieved 2026-09-24) | PRIMARY_FULL | Medium | Consistency % on funded **not located**; min days assumed 1; max position not verified; 14 days old |

### Unresolved assumptions, ranked by how much they move the answer

1. **FundedNext funded-account consistency cap.** Absent → 0.64; 50% →
   0.37; 40% → 0.31. *Factor of two. Resolvable by reading the rules
   page.*
2. **The gross edge.** Set to 0, ±0.0077 R (P834's population 95%
   interval). Moves the answer ±0.02. *Not resolvable quickly; this is
   what P800–P834 spent its time on.*
3. **Micro commission.** $1.00 round turn assumed = 0.0054 R at the
   median stop. Inside the edge band above.
4. **Max position size at FundedNext 50K.** 2% risk needs 5–7 MES on a
   typical day. Unverified.
5. **Firm rules have not been re-checked since 2026-09-24.**
6. **Time from evaluation pass to funded account activation**, modelled
   as zero.

---

## Part 2 — Challenge pass probability at the four requested risk levels

**Model.** 2,556 ES 30-minute ORB sessions rebuilt from the tape, each
with its measured R, stop width and **intraday adverse excursion**.
Gross mean removed; scenario edge added back; friction charged per
session from P831's measured spread plus P833's stop exit plus the
assumed commission. Whole MES contracts at today's price (6,979). One
trade a day. FundedNext Rapid Pro 50K rules. 3,000 paths per cell.

**Why the adverse excursion matters.** A first version of this
simulator let only losing days breach intraday. ES 30-minute *winners*
have a median adverse excursion of 0.31 R and 46% reach 0.33 R — so an
account one loss from its floor is breached on nearly half its winning
days too. Measuring it cut the 3%-risk payout probability from 0.762 to
0.617 and moved the optimum from "as large as possible" to 2.0–2.5%.

### Per attempt (no time limit)

| Risk | Sizeable sessions | Realised risk | Pass eval | **First payout** | Breach max DD (eval) | Breach (funded) | Survive* |
|---|---|---|---|---|---|---|---|
| 0.25% | 26.8% | 0.20% | 0.138 | **0.102** | 0.609 | 0.013 | 0.378 |
| 0.50% | 71.6% | 0.38% | 0.131 | **0.108** | 0.869 | 0.023 | 0.108 |
| 0.75% | 89.0% | 0.60% | 0.190 | **0.150** | 0.810 | 0.040 | 0.150 |
| 1.00% | 96.0% | 0.82% | 0.199 | **0.159** | 0.801 | 0.040 | 0.159 |

*Survive = not breached in either stage. At 0.25%, 25% of attempts
neither pass nor fail inside 2,000 sessions because the account can
only be sized on one day in four.*

**Daily drawdown violation: 0.000 at every level.** FundedNext Rapid
Pro has no daily loss limit; at FTMO's 5% daily limit, one trade a day
at ≤1% cannot reach it.

### Inside 90 days (64 trading days), one account

| Risk | edge −0.0077 | **edge 0** | edge +0.0077 |
|---|---|---|---|
| 0.25% | 0.000 | **0.000** | 0.000 |
| 0.50% | 0.001 | **0.001** | 0.001 |
| 0.75% | 0.038 | **0.043** | 0.048 |
| 1.00% | 0.106 | **0.119** | 0.133 |

**At the four requested levels, a single account almost never pays out
inside 90 days.** At 0.25–0.50% a 6% target is ~16–30 net wins away
with a one-contract granularity; the clock runs out first.

### FTMO, for comparison

FTMO's 100K 2-Step (10% then 5%, 10% static, 5% daily, 10-day payout
gate) on the cheapest measured CFD cells — US500 at 30 min, US2000 at
60 min — gives **0.000 to 0.003** inside 64 trading days at every risk
up to 1%. Two phases plus a payout gate need more ORB trades than 90
days contain. FTMO is excluded on the clock, before its $540 fee is
considered.

---

## Part 3 — Capital acquisition optimisation

Measured on the MAE model, $500 fee budget, 64 trading days, restarts
allowed.

### Risk per trade

| Risk | cap absent | cap 50% | cap 40% | median day to payout (cap absent) |
|---|---|---|---|---|
| 0.75% | 0.048 | 0.027 | 0.020 | 49 |
| 1.00% | 0.176 | 0.095 | 0.082 | 42 |
| 1.50% | 0.497 | 0.282 | 0.230 | 34 |
| **2.00%** | **0.639** | **0.374** | **0.306** | **25** |
| 2.50% | 0.660 | 0.366 | 0.314 | 18 |
| 3.00% | 0.617 | 0.314 | 0.265 | 15 |

*(edge 0. Low/high edge scenarios move each cell by 0.01–0.03 and never
change the ranking.)*

**Optimal risk: 2.0% of the starting balance.** It is within 0.021 of
the best cell in all nine cap × edge scenarios tested, and it is the
outright best in all three 50%-cap scenarios. 2.5% is marginally
higher with no cap or a 40% cap (by 0.009–0.021); 3% is worse everywhere because the
measured adverse excursion breaches accounts one loss from the floor.

*How it increases payout probability:* with no edge, per-attempt
probability is nearly flat in risk above 1% (0.15–0.17). What risk buys
is **speed**: at 2% a failed attempt lasts a median 7 sessions and a
successful one 12, so the full six-attempt budget fits inside 90 days; at 0.5% one attempt does not finish.

### Daily stop
**One trade a day makes a daily stop redundant**: the worst day is one
full stop (≈1.8%) plus a measured stop-exit gap of 0.31 bp. FundedNext
has no daily limit to protect.

### Weekly and monthly stops
| Rule at 2% | cap absent | cap 40% |
|---|---|---|
| constant (control) | 0.632 | 0.300 |
| weekly stop at −2R | 0.630 | 0.300 |
| monthly stop at −4R | 0.632 | 0.300 |

**Neither does anything.** At 2% risk the 4% trailing floor ends an
account after about two net losses, before any weekly or monthly limit
can trigger. **Do not use them**; they add rules without probability.

### RATCHET (P800's best rule) — does not transfer
| | cap absent | cap 40% |
|---|---|---|
| constant | 0.632 | 0.300 |
| ratchet: halve risk past 70% of target | 0.637 | **0.237** |

P800 measured +0.026 for RATCHET on a 2R Bernoulli trade at 0.75%. On
the measured 1R ORB trade at 2% it is +0.005 with no cap and **−0.063**
under a 40% cap. **Not adopted.**

### Maximum drawdown utilisation
**Use all of it.** The rule "abandon an account once a full stop would
reach the floor, buy the next" was tested: 0.423 vs 0.632 (cap absent),
0.152 vs 0.300 (cap 40%). A related "size down to fit the floor" rule
(measured before the adverse-excursion correction) removes all
breaches and collapses probability to 0.167, reproducing P800's
CUSHION finding: **protecting the account is the wrong objective
when accounts are cheap and the window is short.**

### Trades per day
**One.** For equal variance per day, k trades of size s/√k cost √k
times the friction of one trade of size s, and ORB's instruments share
the session (P831 measured a design effect of 3.15). A second
instrument would also need MNQ or MGC, which cannot be sized below 1%
at 50K ($492 and $352 per contract at the median stop).

### Conditions to skip trading
**None validated.** No regime, volatility, event or day-of-week filter
survived P834. Skip only for operational reasons: no data, no
connection, platform halt, or a session the firm prohibits. Do not
delay for "confirmation": P832 measured that waiting never helps.

### Challenge management
* Trade every session from the first day; the evaluation's minimum is
  one day.
* On breach, buy the next account the same day. Speed of restart is
  where the probability comes from.
* On pass, move to the funded account and trade identically.

---

## Part 4 — Account stacking

**Identical execution, 2% risk, edge 0, unlimited restarts inside 64
trading days.**

| Structure | P(≥1 payout), cap absent | cap 40% | Mean fees | P(complete failure), cap absent | Median day to 1st payout |
|---|---|---|---|---|---|
| **A — 1 account** | **0.703** | **0.326** | $372 | 0.297 | 28 |
| B — 3 accounts, same start | 0.703 | 0.326 | $1,115 | 0.297 | 28 |
| C — 5 accounts, same start | 0.703 | 0.326 | $1,859 | 0.297 | 28 |
| D — 10 accounts, same start | 0.703 | 0.326 | $3,718 | 0.297 | 28 |
| 3 accounts, starts 5 days apart | 0.720 | 0.341 | $1,077 | 0.280 | 26 |
| 5 accounts, starts 5 days apart | 0.732 | 0.349 | $1,720 | 0.268 | 26 |
| 10 accounts, starts 5 days apart | 0.753 | 0.367 | $2,959 | 0.247 | 27 |

**Identical execution on identical accounts is one account bought N
times.** Every account takes the same trade on the same day, passes on
the same day and dies on the same day. P(≥1 payout) is exactly
unchanged; fees and the payout *size* multiply by N.

Staggering starts decorrelates them slightly — each account meets the
same sessions at a different distance from its barriers — and buys
+0.017 (N=3) to +0.050 (N=10) for 3–8× the fees.

**Capital acquisition speed** is the one thing synchronised stacking
genuinely improves: conditional on success, N accounts pay N× as much
on the same day. Probability does not move.

**Operational risks of stacking:** one execution fault hits all N
accounts at once; firms prohibit or limit copy-trading and identical
positions across accounts (unverified at FundedNext); N× the
contracts at the open.

**Optimal structure: one account at a time, restarted immediately on
failure.** Stack only for size *after* a first payout has proved the
firm pays and the rules were read correctly.

---

## Part 5 — Deployment playbook

### Pre-market (before 09:30 ET)
1. Confirm the account's balance, its trailing floor and the distance
   between them.
2. Confirm data feed and order routing are live; if either is not, do
   not trade today.
3. **Once, before the first purchase:** read FundedNext's current Rapid
   Pro rules page and record the funded consistency %, max position,
   min trading days and payout rules. If any differs materially from
   P800's registry, **re-run `p900/sim.py` before trading.**
4. No market filter. No news filter. None is validated.

### Entry
1. Opening range = high and low of 09:30–10:00 ET on MES (six 5-minute
   bars).
2. At 10:00:00 place **two resting stop-market orders**: a buy stop at
   the range high and a sell stop at the range low (OCO), exactly as
   P834's engine trades them — triggered by the first trade at or
   beyond the level, filled at the level or the bar's open if it
   gapped through. The first to fill is the trade; cancel the other.
3. No entry after 15:55 ET. At most one trade per session.

### Risk
1. Stop: 1.5 × range width from the fill, in the opposite direction.
2. Target: 1.0 × the stop distance from the fill.
3. Size: **floor($1,000 ÷ dollar risk of one MES)** contracts, where
   dollar risk = stop distance in points × $5. Computed on the
   *starting* balance, not the running one.
4. If that floors to zero (0.4% of sessions), do not trade.
5. Bracket placed at fill time, anchored to the fill price.

### Execution
1. Resting stop-market entry. No limit, stop-limit or marketable-limit
   variants (P832: none beats the resting stop per attempt).
2. Expected slippage: half the spread on entry (already in the cost
   model); 0.31 bp on the stop exit (P833).
3. **Missed fill / platform failure:** if the entry was not placed by
   10:00:05, do not chase — skip the session. P832 measured that
   waiting never helps.
4. Flatten any open position at 15:55 ET.

### Daily governance
* One trade. Done for the day after it closes.
* **Escalate (stop trading, investigate) if:** a fill is more than 2
  ticks from the stop level; a stop exit is more than 4 ticks through;
  the platform shows a balance or floor different from the account's
  own record; any rule warning from the firm.

### Challenge governance
* **When to stop:** the $500 fee budget is spent, or a firm rule is
  found to differ from what was simulated.
* **When to restart:** immediately on a breach, same rules, next
  session.
* **When to scale:** only after a first payout has actually arrived.
  Then consider 2–3 staggered accounts for payout size, not
  probability.

### Payout governance
* **Withdraw at the first eligible moment** — $250 profit and whatever
  the consistency rule requires. The objective is the first payout, and
  every day it is not claimed is a day it can be lost.
* After the first payout: reinvest into Aurum per P200/P200X; treat
  the funded account as a fresh evaluation of the next payout.

---

## Part 6 — Brutal reality check

**If I had to maximise P(funded payout within 90 days) on P800–P834's
validated evidence:**

| | |
|---|---|
| **Instrument** | MES, 30-minute opening range, 09:30 ET session |
| **Account** | One FundedNext Futures Rapid Pro 50K at a time; $500 budget = up to 6 attempts |
| **Risk** | 2% of starting balance; median 5 contracts; one trade a day |
| **Daily rules** | Two resting stops at 10:00, OCO, 1.5×OR stop, 1R target, flat at 15:55. Nothing else. |
| **First action** | Read the funded consistency rule before spending anything |

**Expected path.** Each attempt resolves fast: a failure in a median
7 sessions, a payout in a median 12. ~23% of attempts pass the evaluation; ~77% breach the
4% trailing floor. Expected fees spent: ~$320. Median day of the first
payout among successful runs: day 25. **P(at least one payout in 90
days) ≈ 0.64 if no consistency rule binds, ≈ 0.31–0.37 if one does.**
**P(nothing in 90 days) ≈ 0.36–0.69.**

**What the payout is.** Profit from a coin flip at favourable barrier
geometry, paid for with fees. It is not evidence of an edge and should
not be treated as one. The expected value of the next payout after the
first is governed by the same zero-edge arithmetic.

**Biggest risk.** The consistency rule. A first payout made in one or
two winning days at 2% risk is exactly what a consistency rule is
written to block, and its percentage has not been located. Second
biggest: the firm's rules differing in any way from a registry
retrieved fourteen days ago.

---

## Reproduction

```
apps/core/scripts/research/p900/sim.py      the simulator
apps/core/scripts/research/p900/answers.py  every figure above
docs/evidence/p900/p900_atlas.json          all raw outputs
```
Inputs: `p834/grid.py` trades (ES.F 30-minute, rebuilt with measured
adverse excursion), P831's spread atlas, P833's stop-exit cost, P800's
firm registry.
