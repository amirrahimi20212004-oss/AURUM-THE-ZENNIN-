# P802 — Proven Edge Acquisition Program

**Date:** 2026-09-26
**Question:** what proven strategy should Amir trade right now, on which market, through which prop firm, and why is it superior to every documented alternative?
**Scripts:** [`payoff.py`](../../../apps/core/scripts/research/p802/payoff.py), [`census.py`](../../../apps/core/scripts/research/p802/census.py), [`decision.py`](../../../apps/core/scripts/research/p802/decision.py)
**Raw output:** [`payoff.json`](payoff.json), [`census.json`](census.json), [`decision.json`](decision.json)
**Report:** [One Of Thirteen](https://claude.ai/artifact/V1b8TBmerC4tHUmhictF7F)
**Reverses:** [P800](../p800/00-external-edge-acquisition.md) and [P801](../p801/00-edge-regime-intelligence.md)'s "deploy now", on evidence neither had

> ## The answer
>
> **Strategy:** the **5-minute Opening Range Breakout**, exactly as
> published — Zarattini & Aziz (2023), SSRN 4416622. 24% win rate, +0.13 R
> per trade, ~1,795 trades on QQQ 2016–2023, Sharpe 1.13, max drawdown 22%.
>
> **Market:** MNQ, the CME Micro E-mini Nasdaq-100, US cash session, one
> trade per session. **Firm:** FundedNext Futures Rapid Pro 50K, $500 of
> fees, up to six attempts.
>
> **Why it is superior to every documented alternative:** it is the only
> one of thirteen that survives four screens applied in the order that
> matters — *executable as written*, *offered by a ranked firm*, *frequent
> enough*, *directional*. Not because it has the best evidence. It does
> not.
>
> ### But the decision is not to deploy it
>
> **DECISION: B — VALIDATE FIRST.**
>
> P800 and P801 both ended with "deploy, because validating costs the
> window". That was true of a 24-year regime study. **It stopped being
> true here.** The effect is ten times larger than anything P500 or P801
> was chasing, sample size scales with `1/Δ²`, and the test collapses onto
> data already on disk: the 13 held instruments at M105's measured
> effective N of 9.25 give **4,660 effective trades and 99.7% power**
> against the paper's own claimed effect.
>
> The dispute it settles is worth **0.2658** in payout probability —
> 0.7577 if the paper is right, 0.4919 if its replication's direction is.
> Two days of compute against a quarter of the answer.

---

## The test that came first, because it could have invalidated six milestones

Every milestone from P350 to P801 assumed a **1:2 payoff at a 33% win
rate**. That was a placeholder and was never anything else. The best
documented candidate here has a completely different shape: **24% of
trades win, average win 3.71 R**. Same expectancy, four shapes, 64
firings, P(payout) across a $500 fee budget:

| Shape | P(payout) at +0.13 R |
|---|---|
| grind 55% × 1.05R | 0.7725 |
| **placeholder 33% × 2R** | **0.7982** |
| ORB 24% × 3.71R | 0.7577 |
| lottery 10% × 10.3R | 0.6817 |

**Spread: 0.1165.** So shape matters — and the placeholder sits near the
top, so the prior work stands. That is worth knowing before building on
it.

### And the ranking inverts when the edge goes away

| Shape | +0.13 R | 0.00 R | −0.05 R | swing |
|---|---|---|---|---|
| grind 55% × 1.05R | 0.7725 | 0.4025 | 0.2155 | **+0.5570** |
| placeholder 33% × 2R | **0.7982** | 0.5448 | 0.4275 | +0.3707 |
| ORB 24% × 3.71R | 0.7577 | 0.5962 | 0.4919 | +0.2658 |
| lottery 10% × 10.3R | 0.6817 | **0.6330** | **0.5671** | **+0.1145** |

> With an edge you want to **march** to the target, so small frequent
> gains win. Without one you do not want to march anywhere — you want
> **luck**, and a high-R lottery ticket supplies more of it.

This reconciles P802 with P800, whose zero-edge figures looked
inconsistent until the shape was varied. It also carries a practical
consequence: **the swing across expectancy is +0.5570 for the grinder and
+0.1145 for the lottery**, so a high-R shape is the *robust* choice when
you do not know whether the edge is real — which is precisely Aurum's
position.

---

## Phase 4 — The minimum frequency, with an edge in it

P801 measured a 6-firing cut-off at *zero* edge. The brief asks what
minimum frequency supports a funded programme, which needs the edge in it.
At the ORB shape and +0.13 R:

| Trades/90d | Per month | Class | P(one attempt) | P(payout, $500) |
|---|---|---|---|---|
| 3 | 1.0 | LOW | 0.0000 | 0.0000 |
| 6 | 2.0 | LOW | 0.0867 | 0.4196 |
| **13** | **4.3** | **MEDIUM** | **0.1888** | **0.7151** |
| 21 | 7.0 | MEDIUM | 0.2173 | 0.7701 |
| 64 | 21.3 | HIGH | 0.2469 | 0.7577 |

**Minimum for a 50% chance of a payout: 13 trades in 90 days — 4.3 a
month, 53 a year.** A higher bar than P801's, because it asks for a
*payout across a fee budget* rather than a single evaluation pass.

---

## Phase 5 — Expectancy, where it is computable at all

Where a paper gives a win rate and an expectancy, the average win follows:
`W = (μ + 1 − w) / w`. Where it gives neither, the row says UNKNOWN.

| Strategy | Win | Avg win | Avg loss | Expectancy | Profit factor |
|---|---|---|---|---|---|
| **5-minute ORB on QQQ** | **24.00%** | **3.71 R** | 1.00 R | **+0.1300** | **1.171** |
| The other twelve | UNKNOWN | — | — | — | — |

> **Computable expectancy: 1 of 13.** The literature reports Sharpe ratios
> and alphas — *portfolio* properties — far more often than win rates and
> R multiples, which are what a prop account is sized on.

---

## Phases 1–3 — Thirteen strategies, with their rules

| # | Strategy | Evidence | Trades/yr | Why it is out |
|---|---|---|---|---|
| **1** | **5-minute ORB on QQQ** | MODERATE | 252 | **passes every screen** |
| 2 | Scheduled macro release expansion | STRONG | 85 | not executable; expectancy zero |
| 3 | Market intraday momentum | WEAK | 252 | no stop and no sizing rule given |
| 4 | Time-series momentum, 12-month | **STRONG** | 12 | 12 trades/yr below 53 |
| 5 | Currency carry, G10 | MODERATE | 12 | 12 trades/yr below 53 |
| 6 | Betting against beta | MODERATE | 12 | 12 trades/yr below 53 |
| 7 | Channel / Donchian breakout | WEAK | 12 | N unspecified; 12 trades/yr |
| 8 | Pre-FOMC drift | DEAD | 8 | published out-of-sample death |
| 9 | ORB on Stocks in Play | MODERATE | 5,040 | US equities; needs a 7,000-name screen |
| 10 | Overnight/intraday decomposition | MODERATE | 252 | a *modifier*, no entry rule of its own |
| 11 | Short-term reversal, weekly | WEAK | 52 | US equities; 52/yr below 53 |
| 12 | Cross-sectional momentum | **STRONG** | 12 | US equities; 12 trades/yr |
| 13 | Volatility risk premium | MODERATE | 12 | options; 12 trades/yr |

**The funnel, verified from the census data:** 13 registered → **8**
executable as written → **5** also offered by a ranked firm → **1** also
frequent enough and directional.

### The burden of proof, answered directly

The brief asked for a demonstration that documented strategies are
insufficient. **They are not insufficient in number or in quality.** Of
the four with the strongest evidence, one fires twelve times a year, one
is unavailable at every ranked firm, one has zero directional content, and
one is dead.

> **The census does not fail on quality. It fails on fit.**

### Two rankings that matter more than the order

**Rank 9 has the highest Sharpe in the census — 2.81 — and is
unreachable.** The Stocks-in-Play ORB (Zarattini, Barbon & Aziz 2024, SFI
24-98) needs a relative-volume screen across 7,000 names and a venue that
offers single-name US equities. Its reviewers also note the result
"depended heavily on stock selection rather than the breakout rule
itself": unfiltered it is **−0.02 R** below 100% relative volume and
**+0.38 R** above 3,000%.

**Rank 3 was P800's chosen survivor, and P802 downgrades it.** Gao et al.
(2018) specify no stop and no sizing rule. "Survives a screen" and "can be
executed" are different tests, and a prop account cannot be traded without
both.

---

## Phase 7 — The deployment packet

| | |
|---|---|
| **Strategy** | 5-minute Opening Range Breakout, exactly as published |
| **Instrument** | MNQ, $2 per index point |
| **Timeframe** | 5-minute bars, one trade per session |
| **Entry** | if MNQ rises (falls) in the first 5-minute bar of the US cash session, buy (sell) at the open of the second |
| **Exit** | liquidate at the session close if neither stop nor target is reached |
| **Stop** | the low (high) of that first 5-minute bar |
| **Stop width** | **not a choice** — the market sets it, typically 20–80 MNQ points |
| **Risk model** | 0.75% intended, 0.64% realised after contract rounding |
| **Sizing** | whole contracts only: `floor(risk$ / (stop points × $2))`, never rounded up |
| **Firm** | FundedNext Futures Rapid Pro 50K |
| **Capital** | $500 in fees, up to 6 attempts |
| **P(payout) if the paper is right** | **0.7577** |
| **P(payout) if the replication is right** | **0.4919** |

**The stop width is the ORB's defining awkwardness.** It *is* the opening
range, so the trader does not select it — and the cost follows from it:
0.1000 R at 10 points, 0.0500 at 20, 0.0250 at 40, 0.0125 at 80. Payout
probability runs from **0.6922 to 0.7990** across that range, which is why
measuring the real MNQ round trip ranks first among the remaining gaps.

---

## Phase 8 — The gap that closed

The ORB's per-trade variance is **4.044 R²** — arithmetic, from a 24% win
rate and a 3.71 R average win. It sizes every test:

| Test | Trades | Power vs +0.13 R | |
|---|---|---|---|
| QQQ alone, held bars, 2 years | 504 | 0.423 | underpowered |
| **All 13 held instruments, effective N 9.25** | **4,660** | **0.997** | **POWERED** |
| QQQ alone, 10 years (not held) | 2,520 | 0.945 | powered |

**Every milestone since P600 has ended with "validating costs the
window".** That was true of a 24-year regime study. It is not true here —
and the reason is the one P801 already identified: sample size scales with
`1/Δ²`, so a ten-times-larger effect collapses the test by a hundred.

**What remains missing, ranked by payout impact:**

1. **Measured round-trip cost on MNQ** — MISSING. Spans 0.6922–0.7990.
2. **Whether the ORB holds on the held universe** — **TESTABLE NOW**. Worth
   0.2658, and now the cheapest thing in the repository to resolve.
3. **CME futures bars for MNQ** — MISSING. The rule would be validated on
   QQQ and traded on MNQ; same index, different instrument.
4. **An independent peer-reviewed replication** — MISSING. The one located
   is not peer-reviewed and does not reproduce the paper in-sample.

---

## Phase 9 — One decision

**Option A — deploy immediately.** It was right in P800 and P801, when
validating cost the whole window. What made A correct stopped being true.
Deploying untested accepts a 0.2658 swing that two days of compute
resolves.

**Option C — continue research.** The burden of proof was set at
demonstrating that documented strategies are insufficient. One passes
every screen this milestone could construct. C would choose novel
discovery over an untested candidate — the exact error P800 and P801 were
written to stop.

> ### DECISION: OPTION B — VALIDATE FIRST
>
> **Pre-registered**, because a test designed after seeing its result is
> not a test:
>
> * **Rule:** exactly as published. **No parameter search** — the
>   reviewers named parameter search as the paper's own risk.
> * **Universe:** the 13 held instruments, reported per instrument *and*
>   pooled at the measured effective N of 9.25.
> * **Costs:** subtracted at the measured MNQ round trip, not at the zero
>   the paper assumes.
> * **GO** if the pooled net expectancy clears zero at a one-sided 0.05.
>   **NO-GO** otherwise — and NO-GO means deploying P800's zero-edge
>   configuration, not abandoning the window.
> * **Deadline 2026-09-29.** If the test is not done by then, abandon it
>   and deploy A.

---

## Standing of the claims

**MEASURED.** Payoff shape moves P(payout) by 0.1165 at a fixed
expectancy, and the ranking inverts between +0.13 R and −0.05 R. The
placeholder every prior milestone used sits near the top, so those
milestones' figures stand. 20,000 paths per cell.

**MEASURED.** The minimum frequency for a 50% payout chance at +0.13 R is
13 trades per 90 days.

**COUNTED.** One of thirteen strategies has a computable per-trade
expectancy; one of thirteen survives all four screens.

**ARITHMETIC.** The ORB's per-trade variance is 4.044 R², and the held
universe gives 99.7% power against the paper's claimed effect.

**RETRIEVED, NOT VERIFIED BY AURUM.** The ORB's 24% win rate, +0.13 R
expectancy, Sharpe 1.13 and 22% drawdown are the paper's figures. The
paper assumes **no bid-ask spread and no slippage**.

**DISPUTED, AND THE DISPUTE IS ITSELF FLAWED.** The one located
replication reports a full-sample Sharpe of −0.06 — but gets 0.16
**in-sample** where the paper reports 1.13, so it did not reproduce the
published result either. Its 11-month out-of-sample window is, in its own
authors' words, "not a verdict." Recorded as implementation sensitivity,
not refutation.

**STATED, NOT MEASURED.** The MNQ round trip ($2.00), the index level
(25,000) and the daily range (1.3%).

**UNCHANGED FROM P800.** The firm, the fee budget and the attempt count.
Nothing here moves them.
