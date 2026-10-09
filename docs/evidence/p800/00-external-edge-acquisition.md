# P800 — External Edge Acquisition & Prop-Firm Survival Intelligence

**Date:** 2026-09-24
**Question:** what should Amir trade tomorrow, where, and what is the probability of a first payout inside 90 days?
**Scripts:** [`census.py`](../../../apps/core/scripts/research/p800/census.py), [`firms.py`](../../../apps/core/scripts/research/p800/firms.py), [`survival.py`](../../../apps/core/scripts/research/p800/survival.py), [`blueprint.py`](../../../apps/core/scripts/research/p800/blueprint.py)
**Raw output:** [`census.json`](census.json), [`firms.json`](firms.json), [`survival.json`](survival.json), [`blueprint.json`](blueprint.json)
**Report:** [One Cell Of Fifteen](https://claude.ai/artifact/1nMK5mkyVWDaMtafb9Szjn)
**Supersedes:** [P700](../p700/00-capital-acquisition-reset.md)'s firm choice, on evidence P700 did not have

> ## The six answers
>
> **1. What should Amir trade tomorrow?** **MES**, the CME Micro E-mini
> S&P 500, **once a day**, on the session's opening-range direction. There
> is no validated signal behind it — the census returned two survivors from
> twelve families and both are graded WEAK. What is being deployed is a
> **risk process**, not an edge.
>
> **2. Which prop firm?** **FundedNext Futures Rapid Pro 50K.** One phase,
> $79.99 one time, a 6% target against a 4% end-of-day trailing limit that
> **locks at the starting balance**, no daily loss limit, and a **$250**
> first-payout threshold — the lowest gate found anywhere in the field.
>
> **3. What edge has the strongest evidence?** **Time-series momentum**
> (Moskowitz/Ooi/Pedersen 2012; Hurst/Ooi/Pedersen 2017 across 67 markets
> and 137 years). **And it cannot be used**: it fires three times in 90
> days, and the measured cut-off is six.
>
> **4. How should it be modified to survive?** It cannot be. The
> modifications that *are* measured belong to the risk process:
> **RATCHET** sizing (+0.0264, the best of ten rules tested), a **20-point
> hard stop**, and **one trade a day**.
>
> **5. Probability of first payout within 90 days?** **0.2383**, at zero
> edge, across the six attempts a $500 fee budget buys.
>
> **6. What evidence?** Everything below. 20,000 paths per cell, a
> simulator validated to reproduce `aurum_core.capital` to the path, and a
> firm registry retrieved 2026-09-24 with a per-firm evidence grade.

**The headline before the cross-checks was 0.7211.** Three corrections
took it to 0.2383, and each one is a finding rather than a haircut.

---

## The number moved three times, and the movements are the milestone

| Stage | P(payout, 90d) | What was added |
|---|---|---|
| Firm geometry alone | 0.9599 | calendar only — 24 attempts at maximum risk |
| + fee charged per attempt | **0.7211** | attempts cost money; the sweep stops gaming retries |
| + round-trip cost on MES | 0.5283 | `cost_r` at a 20-point stop is 0.0250 |
| + session coherence | **0.2383** | a 2R target must fit inside a session |

### Correction one: probability bought with someone else's money

The first firm table ranked on P(payout) counting only the calendar. It
chose **the largest bet in the grid at every firm** — because dying in four
days lets you start again twenty-four times, and twenty-four near-coin-flips
reach 0.9599. Those attempts cost **$1,920** to chase a $1,000 payout.

Charging the fee per attempt removes the free option, and every firm's
chosen sizing drops back to 0.0075–0.01. A probability that is only
reachable by spending more than the prize is not a strategy; it is an
unpriced call on the fee.

### Correction two: the stop sets the cost, not the risk

Risk per trade fixes the **dollars** at risk. The stop fixes how many
**contracts** carry them. The cost is the round trip times that many
contracts. So

```
cost_r  =  round-trip cost in price  ÷  stop distance in price
```

and a tighter stop does not reduce risk — it multiplies cost.

### Correction three: the simulator counts trades, not clock

`simulate_challenge` will happily price three trades a day whose targets are
each a two-day move. An 80-point MES stop implies a 160-point target — **2.4%
of the index against a daily range near 1.1%** — and it scored *best* on
cost precisely because it is unreachable.

**The two constraints almost exclude each other, and that is the finding.**

| t/day | stop | contracts | realised risk | cost_r | 2R ÷ index | usable |
|---|---|---|---|---|---|---|
| 1 | 5 | 15 | 0.75% | 0.1000 | 0.15% | — |
| 1 | 10 | 7 | 0.70% | 0.0500 | 0.30% | — |
| **1** | **20** | **3** | **0.60%** | **0.0250** | **0.60%** | **YES** |
| 1 | 40 | 1 | 0.40% | 0.0125 | 1.19% | — |
| 2 | 20 | 3 | 0.60% | 0.0250 | 0.60% | — |
| 3 | 20 | 3 | 0.60% | 0.0250 | 0.60% | — |
| 3 | 80 | 1 | 0.80% | 0.0063 | 2.39% | — |

**Exactly one cell of fifteen is both affordable and completable.** At three
trades a day a session affords a 12-point stop, and 12 points costs 0.042 R
— above P350's −0.027 R minimum viable edge. **Trade frequency was never a
free parameter**; it falls out of the tick, the spread and the daily range.

**And contract quantisation is a hole in the sizing grid, not a rounding
detail.** The 1-trade/40-point row wants 1.9 contracts, rounds to 1,
realised risk falls to 0.40%, and P(payout) collapses to 0.0573 — worse than
both neighbours.

---

## Phase 3 — Six firms, and the gate nobody had modelled

Between passing an evaluation and being paid sits a second barrier that no
milestone in this repository had ever priced, and it differs by an order of
magnitude:

| Firm | Product | Target | Drawdown | Style | Payout gate | Grade |
|---|---|---|---|---|---|---|
| FTMO | 100K 2-Step | 10% then 5% | 10% | **static** | 14 days, no profit threshold | PRIMARY_FULL |
| Topstep | 100K Combine | 6% | 3% | EOD trail, locks | 5 winning days of $150+ | PRIMARY_FULL |
| Apex | 50K Intraday | 6% | 4% | **intraday trail, UNLOCKED** | Safety Net **4.2%** + 5 days | SNIPPET_ONLY |
| MyFundedFutures | Rapid 50K | 6% | 4% | EOD trail, locks | **$2,100 buffer (4.2%)** | PRIMARY_FULL |
| **FundedNext** | **Rapid Pro 50K** | **6%** | **4%** | **EOD trail, locks** | **$250 (0.5%)** | **PRIMARY_FULL** |
| FundedNext | Flex 50K | 5% | 3% | EOD trail, locks | $250 (0.5%) | PRIMARY_FULL |
| Tradeify | Growth 50K | 6%¹ | 4% | EOD trail, locks | inferred 4.2% | UNVERIFIED |

¹ **Tradeify's profit target could not be located from any source.** 6% is
an assumption from the field convention and every Tradeify figure inherits
it. Direct retrieval from `help.tradeify.co` returns HTTP 403, as does
`apextraderfunding.com` — exactly as P401 found a year ago.

**Apex asks for 4.2% of the account after the evaluation** — 70% of the
evaluation target all over again — because only profit above `drawdown +
$100` is payable. A firm with an easy evaluation and a hard gate is slower
to first money than a firm with the reverse, and ranking on pass probability
alone gets that backwards.

### At a $500 fee budget and a common $1,000 payout

| Firm | risk | cost | attempts | P(one) | **P(any)** | fees | EV |
|---|---|---|---|---|---|---|---|
| **FundedNext Rapid Pro 50K** | 0.0075 | $80 | 6 | 0.1917 | **0.7211** | $301 | +420 |
| MyFundedFutures Rapid 50K | 0.0075 | $63 | 7 | 0.1040 | 0.5364 | $325 | **+689** |
| FundedNext Flex 50K | 0.0075 | $80 | 6 | 0.0947 | 0.4494 | $380 | +70 |
| Apex 50K Intraday | 0.0075 | $85 | 5 | 0.0854 | 0.3599 | $358 | +397 |
| Tradeify Growth 50K | 0.005 | $80 | 5 | 0.0795 | 0.3390 | $341 | +299 |
| Topstep 100K Combine | 0.005 | $99 | 5 | 0.0519 | 0.2338 | $446 | −212 |
| FTMO 100K 2-Step | — | $540 | **0** | — | **0.0000** | — | — |

**FTMO's zero is arithmetic, not judgement**: at a $500 budget it cannot
afford one attempt. At $1,000 it buys one and reaches 0.1791. And the
common-payout normalisation is structurally unkind to it — its fee is seven
times the futures firms', so it needs a large payout to carry, which is
exactly what P700 priced it at and found positive.

**What drives the gap is not the evaluation's difficulty.** One phase, at a
seventh of the price, resolving in days. Probability compounds across
attempts; a better single-shot pass probability does not.

---

## Phase 1 — Twelve documented families, and what disqualifies them

Every row carries a primary citation and, where one exists, the paper that
disputes it. **Eight of twelve carry a named published challenge.** Every
effect is cut to 42% of its published value first, per McLean & Pontiff
(2016), *Journal of Finance* 71(1):5-32.

| Family | Class | Source | Fires/90d | Why it is out |
|---|---|---|---|---|
| Time-series momentum | REPLICATED | MOP 2012; Hurst 2017 (67 mkts, 1880–2016) | 3 | frequency |
| Cross-sectional momentum | VERIFIED | Jegadeesh & Titman 1993 | 3 | frequency, not in futures |
| Currency carry | REPLICATED | Brunnermeier/Nagel/Pedersen 2009 | 3 | frequency |
| Betting against beta | REPLICATED | Frazzini & Pedersen 2014, JFE 111(1) | 3 | frequency; needs leverage |
| Volatility risk premium | REPLICATED | Bakshi & Kapadia 2003; Carr & Wu 2009 | 3 | frequency, not in futures |
| Short-term reversal | WEAK | Jegadeesh 1990, JF 45(3); Lehmann 1990 | 13 | equities only |
| Pre-FOMC drift | **DEAD** | Lucca & Moench 2015, JF 70(1) | 2 | Kurov et al. 2021: gone after 2016 |
| Release volatility expansion | VERIFIED | Aurum M108/M109 | 21 | **no direction** |
| **Market intraday momentum** | **WEAK** | **Gao/Han/Li/Zhou 2018, JFE 129(2)** | **64** | **survives** |
| **Day-of-week (Friday)** | **WEAK** | **Aurum M105** | **13** | **survives** |
| Turn-of-the-month | WEAK | no primary citation retrieved | 3 | frequency |
| Mean-reversion at 20d | WEAK | Aurum M105 | 3 | frequency |

### The frequency cut-off, measured rather than asserted

| Fires/90d | best risk | P(pass) | expired |
|---|---|---|---|
| 2 | 0.25% | 0.0000 | **1.000** |
| 3 | 1.0% | 0.0360 | 0.964 |
| **6** | **1.0%** | **0.1131** | 0.560 |
| 13 | 1.0% | 0.2197 | 0.149 |
| 21 | 1.0% | 0.2682 | 0.025 |
| 64 | 0.75% | 0.2999 | 0.002 |

**Below the cut-off the paths are not failing — they are UNRESOLVED when
the window shuts**, which is a different problem with a different remedy.

**The structural finding: the families with the best evidence have the worst
frequency, and the families with the best frequency have the worst
evidence.** Every VERIFIED or REPLICATED family in the census is
monthly-rebalanced. Both survivors are WEAK.

---

## Phase 2 — The Aurum audit, re-graded

| Class | Count | Which |
|---|---|---|
| SUPPORTED | 1 | M108/M109 release reaction |
| INCONCLUSIVE | 3 | M105 census, M107 information value, P500 TSMOM |
| UNSUPPORTED | 1 | M102 baselines — tested with power, nothing found |
| **INVALIDATED** | **1** | **M104 causal drivers** |

**M104 is INVALIDATED, and no previous milestone said so out loud.** Its
`survives_bonferroni` field is the parametric test; the placebo gate in the
same file then demoted both survivors — `regime_transition` to
REJECTED_BY_PLACEBO, `volatility_compression` to CANDIDATE at the floor of a
24-rotation test that needed 1,039. Every driver's lift is also **negative**:
they anti-predict their declared direction.

**Strongest evidence packet: the M108/M109 release reaction** — and it is a
volatility effect with signed excess of −0.05 to +0.82 bps against absolute
moves of 3.8 to 12.0 bps. The strongest thing Aurum owns is not a thing
Aurum can trade.

---

## Phases 4–5 — Survival optimisation, and a result that reverses the theory

**The simulator is validated before anything is reported.** With sizing set
to CONSTANT it must reproduce `aurum_core.capital.simulate_challenge` to the
path — same generator, same order. It does: **0.29735 against 0.29735**, and
a mismatch fails the run.

| Rule | P(pass) | fail | expire | mean DD | p95 DD | days | trades |
|---|---|---|---|---|---|---|---|
| CONSTANT 0.75% (control) | 0.2974 | 0.703 | 0.000 | 4.38% | 6.00% | 7 | 20 |
| **RATCHET → 0.38% past 70%** | **0.3238** | 0.676 | 0.000 | 4.36% | 6.00% | 8 | 23 |
| RATCHET → 0.38% past 50% | 0.2947 | 0.705 | 0.000 | 4.28% | 6.00% | 11 | 27 |
| THROTTLE → 0.38% at −2.0% | 0.2869 | 0.713 | 0.000 | 4.22% | 6.00% | 7 | 23 |
| CUSHION 20% of distance | 0.2511 | **0.000** | 0.749 | 4.18% | 5.60% | 7 | 152 |
| CUSHION 10% of distance | 0.1909 | **0.000** | **0.809** | 3.85% | **4.89%** | 21 | 170 |

*(p95 drawdown above 4% is not a breach: with a trailing floor locked at
the starting balance, a path can peak at +6% and give it all back without
touching the floor.)*

**CUSHION works exactly as the theory says and it is the worst rule in the
table.** Risking a fixed fraction of the distance to the floor makes the
floor unreachable in continuous time — and **0.000 of paths breach**,
confirming it. But **80.9% then expire against the clock**, and the pass
probability falls from 0.2974 to 0.1909.

> **When accounts are cheap and the window is short, protecting the account
> is the wrong objective.** The brief asked which modifications maximise
> payout probability rather than Sharpe; the answer is that the classic
> risk-of-ruin machinery optimises the wrong thing here.

The best rule is the opposite instinct: **RATCHET** — halve the risk once
past 70% of the target, **+0.0264**.

**A self-imposed daily stop is worth +0.0018 at best.** It is discipline
insurance, not an edge.

### Three of the brief's eight modifications are NOT TESTABLE in this model

Volatility targeting, regime filters and session filters all need a return
series whose volatility or regime varies. This model's trades are i.i.d., so
realised volatility is **constant by construction** and a volatility-targeting
rule would measure nothing but its own assumption. What would test them is
stated instead: M105's held 13-instrument universe for the first, M109's
existing 95-class event tiering for the second.

---

## Phase 6 — Absence, or no power? Answered from a measurement

P500 **measured** the held universe's minimum detectable effect at
**7.86%/yr** at 80% power. Power against anything smaller follows with no new
run:

| Planted effect | Power | Expected detections of 20 | Clears 4-of-20 |
|---|---|---|---|
| 1%/yr | 0.092 | 1.8 | NO |
| 2%/yr | 0.156 | 3.1 | NO |
| 3%/yr | 0.243 | 4.9 | NO |
| 5%/yr | 0.475 | 9.5 | yes |

> **The nulls are evidence of insufficient power, not of absence, at every
> effect size a real edge plausibly has.** At 3%/yr the existing test finds
> a planted effect under a quarter of the time.

**So why still run the synthetic experiment?** Not to learn the answer — the
table *is* the answer. To **check** it. The power model rests on P500's MDE
being right, and the experiment makes a prediction the model can fail: about
9 or 10 detections in 20 seeds at 5%, about 2 at 1%. A run that comes back
19 of 20 at 1% means the MDE is wrong and every power claim in this
repository with it.

**Design** (not implemented): the existing test unmodified; ≥20 seeds per
strength; strengths 1, 2, 3, 5 %/yr; `s = 0` as the negative control, and if
it detects above 0.15 the planting harness leaks and the whole run is
discarded rather than reinterpreted.

---

## Phase 7 — Value of information

| Question | Changes it? | In window? | Swing |
|---|---|---|---|
| **Real round-trip cost at the firm** | **YES** | **yes** | P(payout) 0.2802 → 0.6437 across the stop range, and it decides which of fifteen cells is usable; free to measure on a simulator account |
| Does intraday momentum hold on ES? | YES | **NO** | the only census survivor that is directional, in futures, and frequent enough — without it the plan has no signal |
| Pipeline blind, or no edge? | no | yes | answered in phase 6; the experiment checks the model, it does not change a deployment |
| Tradeify's profit targets | no | yes | ranks fifth of seven on figures that already assume it |
| More rotations on M105 | no | yes | P600 showed the z-scores are nowhere near the bar |

---

## Phase 8 — The blueprint

| | |
|---|---|
| **Strategy** | opening-range direction, **no validated edge**; assume zero until measured |
| **Market / instrument** | CME equity index futures, US session — **MES**, $5/point |
| **Firm** | **FundedNext Futures Rapid Pro 50K** |
| **Trades per day** | **1** — not a preference; the only frequency that works |
| **Stop** | **20 MES points**, both the minimum and the maximum |
| **Position size** | **3 contracts** (whole contracts, floored), realised risk **0.60%** |
| **Sizing modification** | RATCHET: halve past 70% of target (+0.0264) |
| **Daily risk limit** | stand down at −1.5% (worth +0.0018 — discipline, not edge) |
| **Drawdown limit** | the firm's: 4% EOD trailing, locking at start |
| **Attempts** | up to **6** |
| **Capital required** | **$500** in evaluation fees; none at risk |
| **Timeline** | 2026-09-24 → 2026-12-23 |
| **P(first payout)** | **0.2383** |

**Failure conditions, pre-registered:**

* measured round-trip cost pushes `cost_r` above 0.027 at a 20-point stop →
  **STOP**, the venue is not viable at any stop this account can size;
* the fee budget is exhausted → **STOP**, do not add capital;
* a funded account is reached → the plan **ends**; withdrawing at $250 and
  re-entering is the whole objective.

---

## Standing of the claims

**MEASURED.** At a $500 fee budget, a common $1,000 payout and zero edge,
FundedNext Rapid Pro 50K reaches 0.7211 across six attempts against FTMO's
0.0000 (which cannot afford one). 20,000 paths per cell.

**MEASURED.** The frequency cut-off is 6 firings per 90 days for a 10% pass
probability at the ranked firm's geometry.

**MEASURED.** RATCHET sizing is worth +0.0264; a cushion rule removes all
failures and costs 0.1065 of pass probability.

**MEASURED.** The survival simulator reproduces `aurum_core.capital`
exactly: 0.29735 against 0.29735.

**DERIVED FROM A MEASUREMENT.** The existing test recovers a 3%/yr planted
effect 24.3% of the time, from P500's measured 7.86%/yr MDE.

**STATED, NOT MEASURED.** The MES round-trip cost ($2.50), the index level
(6,700) and the daily range (1.1%). These decide the single usable cell, and
measuring the first is the highest-value action available.

**UNVERIFIED.** Tradeify's profit target — not located from any source.
Apex's entire rule set is snippet-only; direct retrieval 403s, as in P401.
MyFundedFutures' price is the floor of a promotional range. FundedNext's
minimum trading days were not located.

**ASSUMED.** Attempts are independent — optimistic if the trader is the
cause of failure. Failures are charged the mean first-phase resolve time —
optimistic for failures later in the chain. Both push 0.2383 down.
