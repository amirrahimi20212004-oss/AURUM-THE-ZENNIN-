# P816 — Deployment readiness and capital acquisition intelligence

**The mission was to find every blocker between the current evidence and
a live funded account. The first one found invalidates twelve
milestones of funded-account analysis.**

---

## 0. The finding that reframes everything

P800 verified seven prop firms. Their instrument classes are recorded in
`docs/evidence/p800/firms.json` and were never read against the research
universe until now:

| firm | product | instrument class |
|---|---|---|
| FTMO | 100K 2-Step | **FOREX_CFD** |
| Topstep | 100K Combine | **CME_FUTURES** |
| Apex | 50K Intraday | **CME_FUTURES** |
| MyFundedFutures | Rapid 50K | **CME_FUTURES** |
| FundedNext | Rapid Pro 50K | **CME_FUTURES** |
| FundedNext | Flex 50K | **CME_FUTURES** |
| Tradeify | Growth 50K | **CME_FUTURES** |

**None of them trade US equity ETFs.**

P804 through P815 studied QQQ, SPY, DIA, IWM, TQQQ, SOXL, SMH, XLF, XLE,
EEM, GLD, SLV, GDX, TLT and HYG. Not one of those fifteen instruments
can be held in any of the seven accounts. Every pass probability, every
payout probability, every drawdown-survival figure in P813, P814 and
P815 priced a strategy on instruments the account cannot buy.

This is a **FATAL** blocker by the brief's own classification, and it is
the kind that only a deployment audit catches: each milestone was
internally correct and the join between them was never checked.

The rest of this document is written after fixing it. The edge was
re-measured on the universe the firms actually offer, and the answer is
better than the one it replaces.

---

## 1. Phase 1 — the deployment blocker audit

Probability is the chance the blocker invalidates deployment as
currently conceived. Cost is engineering time at one full-time
equivalent. Expected deployment value is the rank ordering the brief
asks for: impact × probability, discounted by cost.

### FATAL

| # | blocker | category | P(invalidates) | impact if it occurs | cost to resolve | status |
|---|---|---|---|---|---|---|
| F1 | **The research universe is untradeable at every firm** | governance / data | was 1.00 | all funded-account work void | 3 days | **RESOLVED in §5** — re-measured on futures, CFDs and FX; the edge transfers and strengthens |
| F2 | **No execution path to a CME futures account exists** | software | 0.95 | cannot place a single order | 3–6 weeks | **OPEN** — `aurum_core.execution` has a venue Protocol, a fault-injecting `RecordingVenue`, and one real adapter (OANDA v20, FX/CFD). There is no Tradovate, Rithmic, NinjaTrader or CME-facing adapter at all |
| F3 | **The entry cost has never been measured** | data / execution | 0.35 | the whole edge is inside the error bar | 1 week + a data purchase | **PARTLY MITIGATED** — §6 shows the deployable config survives 3× the assumed cost, which F3 could not do on equities |

### MAJOR

| # | blocker | category | P | impact | cost | note |
|---|---|---|---|---|---|---|
| M1 | Live validation takes 6.7 months at 80% power | operational | 0.60 | capital idle, thesis unconfirmed | none — it is a fact about variance | §3. Universe expansion cuts it from 22 months to 6.7 |
| M2 | Entry slippage of 1¢ exceeds the entire ETF-baseline expectancy | execution | 0.40 | edge halves | 1 week to measure | §6. On the deployable config 1¢-equivalent costs 18% of the edge, not 100% |
| M3 | One-bar execution delay costs a third of the edge | software | 0.45 | −0.041 R per trade | 2 weeks (event-driven fills, not polling) | §6, the largest single friction on the best config |
| M4 | Firm rules not modelled: consistency caps, news restrictions, scaling plans | prop-firm | 0.50 | payout probability overstated | 1 week of reading terms | `firms.json` records `consistency_cap: null` for FTMO — unverified, not absent |
| M5 | Instrument ranking has a three-year half-life | overfitting | 0.30 | the chosen instruments decay | continuous | P815 measured lag-5 Spearman at +0.009 |
| M6 | The 2016–2026 transfer window contains no pre-2016 regime | overfitting | 0.35 | untested in a 2008-style crisis | none available — the vendor's futures history starts 2016 | stated, not solved |

### MINOR

| # | blocker | category | P | note |
|---|---|---|---|---|
| m1 | Data outages | infrastructure | 0.15 | measured: losing 15% of sessions moves payout by −0.001. Genuinely immaterial |
| m2 | Gapped stop fills | execution | 0.05 | measured at −0.0002 R. P814 found the same on the five-minute rule |
| m3 | Partial fills | execution | 0.10 | affects the equity path, not R; sizing is already fractional |
| m4 | Psychological adherence | human | 0.40 | real, and **not measurable here**. Listed so it is not silently priced at zero |

### COSMETIC

Reporting, dashboards, trade journals. None gate a payout.

**Ranked by expected deployment value: F2, M3, F3, M4, M1.** F2 is first
because nothing else can be tested until an order can be placed.

---

## 2. Phase 2 — evidence gap analysis

| assumption | supporting evidence | missing evidence | confidence | consequence if false |
|---|---|---|---|---|
| The weekday effect is real | P815: cleared family-wise at p = 0.00025; **independently replicated on 16 futures/CFD/FX instruments at t = +5.58**, a different asset class and a different era | a live sample | **high** | the single largest filter is worthless; payout falls to roughly the no-filter case |
| The untouched-prev-close effect is real | P815 t = +8.20; transfer t = +3.89, effect size within 1% of the ETF figure | live sample | **high** | −0.03 R per trade; the candidate stays positive but thinner |
| Instrument ranking persists | P815 Spearman +0.275, p = 0.00033; the small-cap index ranks first in **both** universes independently (IWM, then US2000/USD) | beyond three years | **medium** | the chosen six decay; re-rank annually |
| Low-volatility regime helps | P815 t = +2.83; transfer t = +2.09 but **early-period difference is −0.008** | why it is unstable | **low** | already excluded from the deployable candidate |
| Prior-day-inside helps | P815 t = +3.74, 17 of 19 years | — | **refuted on transfer**: +0.0044, t = +0.20 | none — dropped |
| OR-width filter helps | P815 t = +3.15 | — | **weak on transfer**: t = +1.77, early −0.009 | dropped from the deployable candidate |
| The cost model is accurate | breakeven measured; sensitivity run to 3× | the actual quoted spread at 10:00 Eastern | **low but survivable** | at 3× assumed cost the config still nets +0.004 R and pays out 0.227 |
| The payout model is realistic | two-stage, 428 start dates, real firm parameters | consistency caps, news rules, scaling plans | **medium** | payout overstated by an unknown amount; M4 |
| Execution is prompt | — | **nothing. No live fill has ever been observed** | **none** | M3: a one-bar delay costs a third of the edge |

**Two assumptions could still overturn the decision**: the unmeasured
entry cost (F3) and the unmodelled firm rules (M4). Everything else is
either confirmed twice or already removed from the candidate.

---

## 3. Phase 3 — live validation design

The deployable configuration produces **7.96 trades per trading day**
across 13 instruments, against 1.32 per day for the 3-ETF candidate.
That difference is the whole of the validation-speed problem.

| purpose | trades | trading days | calendar |
|---|---|---|---|
| detect the measured mean at 80% power | 1,121 | 141 | **6.7 months** |
| detect it at 90% power | 1,501 | 189 | 9.0 months |
| detect half the measured mean at 80% | 4,484 | 563 | 27 months |

Full confirmation is too slow to gate a decision on. **Refutation is
not**, and refutation is what a deployment needs:

| trades | standard error | P(observing ≤ 0 if the thesis is true) | trading days |
|---|---|---|---|
| 50 | 0.166 R | 27.7% | 7 |
| 100 | 0.117 R | 20.1% | 13 |
| 200 | 0.083 R | 11.8% | 26 |
| **400** | **0.059 R** | **4.7%** | **51** |

### The recommended experiment

> **400 trades over 51 trading days (about ten weeks) on a paper or
> demo account, 13 cross-asset instruments, no Monday or Wednesday,
> opening range not touching yesterday's close, 1% risk per day split
> across the day's signals.**
>
> **Kill criterion: cumulative R ≤ 0 at 400 trades.** If the thesis is
> true this happens 4.7% of the time, so the test discards a real edge
> once in twenty-one and catches a dead one most of the time.
>
> **Primary metric: realised R against the backtest's +0.0981.
> Secondary: realised fill slippage against the level, which is the
> measurement F3 needs and which no amount of historical bars can
> provide.**

Capital at risk: zero on demo. The experiment's real cost is ten weeks
and the execution stack F2 requires — which has to be built regardless.

---

## 4. Phase 4 — payout optimisation

P(payout) = P(pass the evaluation) × P(reach the withdrawal gate).
Modelled over 428 start dates, both stages, seven firms.

### The decomposition is where the firms separate

On the ETF candidate at 0.5% risk:

| firm | P(pass) | P(gate given pass) | P(payout) |
|---|---|---|---|
| FundedNext | 0.184 | **0.812** | **0.150** |
| Topstep | 0.152 | 0.712 | 0.108 |
| FTMO | 0.101 | 0.795 | 0.081 |
| Apex | **0.184** | **0.438** | 0.081 |
| MyFundedFutures | 0.184 | 0.438 | 0.081 |
| Tradeify | 0.184 | 0.438 | 0.081 |

Apex, MyFundedFutures and Tradeify pass as often as FundedNext and
convert **little more than half as often**. Their trailing drawdown
follows the account up during the funded stage and takes it out before
the withdrawal threshold. A single-stage model — which is what every
prior milestone used — cannot see this and ranks all four the same.

### Which levers actually move payout

| lever | range tested | effect on payout | verdict |
|---|---|---|---|
| **risk size** | 0.25% → 2.0% | 0.023 → **0.151** at 1.5%, then falls | **the strongest lever by far**; optimum near 1.5% |
| **universe: cross-asset** | 1 → 13 instruments | 0.354 → **0.424** | helps, on *uncorrelated* instruments |
| **universe: equity ETFs** | 1 → 15 instruments | 0.134 → **0.001** | **destroys it** |
| **state filter** | none → both | 0.188 → 0.424 | helps at every universe size |
| **trades per day** | 1 / 2 / all | 0.105 / 0.069 / 0.098 | non-monotone, weak |

**Risk size dominates everything.** Moving from 0.25% to 1.5% multiplies
payout probability by 6.5 while every state finding in P815 put together
moves it by about 2×. A deployment that agonises over filters and
defaults to a timid risk fraction has optimised the wrong variable.

---

## 5. Phase 5 — universe expansion, and the contradiction it resolves

### The equity arm cannot be run

The data vendor serves **3 of 45** additional liquid US equity ETFs
(VTI, VOO, SQQQ; the other 42 return HTTP 404). The brief's question as
literally posed — 25% of 60 equities against 100% of 15 — is
unanswerable with this data source, and that is itself a MAJOR data
blocker for any equity-based plan.

### On the equity universe that does exist, expansion is actively harmful

Sizing a fixed daily risk budget split across the day's signals:

| instruments | no filter | ~60% | ~45% | ~25% | ~15% |
|---|---|---|---|---|---|
| 1 | 0.134 | 0.118 | 0.095 | **0.190** | 0.062 |
| 3 | 0.057 | 0.117 | 0.146 | 0.230 | **0.313** |
| 5 | 0.017 | 0.051 | 0.082 | 0.139 | 0.199 |
| 10 | 0.009 | 0.029 | 0.023 | 0.076 | 0.159 |
| 15 | **0.001** | 0.019 | 0.012 | 0.043 | 0.061 |

Two things fall out, and the second corrects P815.

**More correlated instruments destroy payout probability.** Fifteen
equity ETFs averaged together have almost no daily variance, and an
evaluation is a *target-reaching* problem: without variance the account
never arrives and expires. Payout falls a hundredfold from one
instrument to fifteen.

**Selectivity helps at every universe size.** P815 concluded the
opposite. P815 was wrong, and the reason is a sizing convention: it took
one trade per day at full risk, so a filter removed whole trading days
and with them the attempts. Under a daily risk budget a filtered day
still trades, at higher quality. **P815's "most important finding in the
entire program" is an artefact of its own position-sizing assumption.**

### On the tradeable universe, expansion helps

Cross-asset instruments genuinely diversify where equity ETFs do not:

| instruments | no filter | no Mon/Wed | untouched | both |
|---|---|---|---|---|
| 3 | 0.354 | 0.313 | 0.377 | 0.362 |
| 6 | 0.331 | 0.393 | 0.351 | **0.404** |
| 13 | 0.188 | 0.355 | 0.309 | **0.424** |
| CME futures only (4) | 0.177 | — | — | **0.386** |

**Thirteen cross-asset instruments with both filters gives the highest
payout probability (0.424) *and* 7.96 trades per day.** The frequency
that makes validation possible and the payout probability that makes
deployment worthwhile arrive together, which they never did on
equities.

---

## 6. Phase 6 — execution realism

Every scenario re-walks the tape, because a friction changes which
trades happen and not only what they pay.

On the full ETF universe, against research assumptions:

| scenario | Δ gross R | Δ net R |
|---|---|---|
| entry slip 1¢ | **−0.0418** | −0.0294 |
| entry slip 2¢ | −0.0757 | −0.0557 |
| stop slip 1¢ | −0.0199 | −0.0199 |
| stop slip 2¢ | −0.0398 | −0.0398 |
| honest gapped stops | **−0.0002** | −0.0002 |
| one bar late | −0.0145 | −0.0178 |
| outage, 15% of sessions | −0.0004 | −0.0005 |

One cent of entry slippage costs **more than the entire baseline
expectancy of +0.0293**. That is the ETF programme's epitaph.

On the deployable configuration the same frictions are survivable:

| scenario | gross R | net | breakeven | payout @1% |
|---|---|---|---|---|
| research assumptions | +0.1253 | +0.0768 | 5.42¢ | 0.326 |
| **one bar late** | **+0.0845** | +0.0334 | 3.47¢ | **0.202** |
| entry slip 1¢ | +0.1030 | +0.0566 | 4.66¢ | 0.279 |
| entry slip 2¢ | +0.0845 | +0.0400 | 3.98¢ | 0.237 |
| outage 15% | +0.1286 | +0.0802 | 5.58¢ | 0.315 |
| **realistic combined** | **+0.1165** | **+0.0711** | 5.38¢ | **0.333** |
| pessimistic combined | +0.0070 | −0.0336 | 0.36¢ | 0.150 |

**Execution latency, not slippage, is the dominant risk.** A one-bar
delay costs 33% of the gross edge; a cent of slippage costs 18%. This is
a direct engineering requirement: fills must be event-driven, not
polled.

### Cost sensitivity, on the deployable candidate

| assumed cost × | net R | payout @1% | 90-day payout |
|---|---|---|---|
| 0.5 | +0.0824 | 0.484 | 0.310 |
| **1.0** | **+0.0668** | **0.424** | **0.254** |
| 2.0 | +0.0354 | 0.299 | 0.204 |
| 3.0 | +0.0041 | 0.227 | 0.150 |

**The deployable configuration survives the cost assumption being wrong
by a factor of three.** No equity configuration in five milestones could
survive it being wrong by a factor of 1.5. That single fact is the
strongest argument for the universe change.

### What no tape can answer

The quoted spread at the breakout instant, queue position of a resting
stop, and platform-specific failure modes. The first two are bracketed
by the slippage sweep; the third requires an order log that does not yet
exist.

---

## 7. Phase 7 — prop firm ranking, measured

On the deployable candidate, ranked by 90-day payout probability:

| firm | product | class | risk | P(pass) | P(payout) | **P(payout ≤90d)** | fee |
|---|---|---|---|---|---|---|---|
| **FundedNext** | Flex 50K | CME futures | 1.0% | 0.449 | 0.426 | **0.383** | $80 |
| FundedNext | Rapid Pro 50K | CME futures | 1.5% | 0.471 | 0.368 | 0.373 | $80 |
| FundedNext | Flex 50K | CME futures | 1.5% | 0.419 | 0.353 | 0.354 | $80 |
| Topstep | 100K Combine | CME futures | 1.0% | 0.449 | 0.390 | 0.280 | $99 |
| FTMO | 100K 2-Step | FX/CFD | 1.5% | 0.632 | **0.588** | 0.241 | $540 |
| MyFundedFutures | Rapid 50K | CME futures | 1.5% | 0.471 | 0.301 | 0.183 | $63 |
| Apex | 50K Intraday | CME futures | 1.5% | 0.456 | 0.294 | 0.180 | $85 |

**FTMO has the highest payout probability of any firm (0.588) and ranks
fifth on ninety days**, because a two-step evaluation cannot be
completed and withdrawn from inside a quarter. Firm choice is a choice
about *time*, not only about odds.

**FundedNext Flex at 1% risk is the recommended venue**: the highest
90-day payout probability, the second-lowest fee, and the highest
gate-conversion rate measured in Phase 4.

A caveat that matters: the expected-value model prices only the *first*
withdrawal. A funded account that survives keeps paying, so a high
payout probability is worth more than this table shows, and FTMO's
ranking is the most understated.

---

## 8. The transfer test — does the edge exist where it can be traded?

16 instruments, 2016–2026, **29,260 trades**. The rule, the feature
layer and the causal boundary are P815's, unchanged.

| | ETF universe (2008–2026) | **tradeable universe (2016–2026)** |
|---|---|---|
| trades | 57,483 | 29,260 |
| gross expectancy | +0.0279 (t = 6.13) | **+0.0485 (t = 7.24)** |
| breakeven | 0.89 bps | **1.61 bps** |
| win rate | 44.3% | 43.9% |

### The findings, re-tested independently

| finding | ETF difference | **transfer difference** | t | early | late |
|---|---|---|---|---|---|
| Tue/Thu/Fri vs Mon/Wed | +0.0519 | **+0.0764** | **+5.58** | +0.038 | **+0.105** |
| prev close untouched | +0.0568 | **+0.0565** | **+3.89** | +0.035 | +0.073 |
| low volatility regime | +0.0296 | +0.0327 | +2.09 | −0.008 | +0.060 |
| OR below 80th percentile | +0.0326 | +0.0267 | +1.77 | −0.009 | +0.054 |
| prior day inside | +0.0561 | **+0.0044** | +0.20 | +0.012 | −0.000 |

**Two findings replicate on a different asset class, in a different era,
with different microstructure — and the weekday effect is 47% larger
and still growing.** One is refuted outright. Two are weak.

The instrument ranking replicates in the most satisfying way available:
the top instrument in the equity universe was **IWM**, the small-cap
index. The top instrument here is **US2000/USD** at 5.91 bps — the same
exposure, a different wrapper, ranked first independently.

| instrument | class | n | gross R | t | breakeven bps |
|---|---|---|---|---|---|
| US2000/USD | index CFD | 2,352 | +0.1034 | +4.62 | **5.91** |
| NATGAS/USD | energy | 1,295 | +0.0516 | +1.46 | 5.31 |
| NAS100/USD | index CFD | 2,400 | +0.0803 | +3.56 | 3.80 |
| **NQ.F** | **CME future** | 2,295 | +0.0675 | +2.97 | **3.33** |
| XAU/USD | metal | 2,387 | +0.0669 | +2.88 | 1.84 |
| **ES.F** | **CME future** | 2,367 | +0.0397 | +1.63 | 1.19 |
| USD/JPY | FX | 2,579 | +0.0171 | +0.73 | 0.19 |

Against a round-turn cost of roughly 0.75 bps on a CME future, NQ.F's
3.33 bps breakeven is a 4.4× margin. The equivalent figure for the best
ETF was 1.3×.

---

## 9. Phase 8 — the go/no-go checklist

Every item is measurable and every threshold was written before the
final numbers were read.

| # | criterion | threshold | measured | verdict |
|---|---|---|---|---|
| 1 | Universe is tradeable at the target firm | binary | 13 cross-asset instruments, CME + CFD | **PASS** |
| 2 | Gross expectancy positive out of sample | t ≥ 3 | +0.0981, t = +9.48 | **PASS** |
| 3 | Edge replicates on instruments not used to find it | t ≥ 3 | weekday t = +5.58, untouched t = +3.89 | **PASS** |
| 4 | Breakeven exceeds assumed cost | ≥ 2× | 3.27 bps vs ~0.9 bps blended = 3.6× | **PASS** |
| 5 | Survives cost being wrong | ≥ 2× assumed | positive at 3× | **PASS** |
| 6 | Survives realistic execution friction | net > 0 | +0.0711 | **PASS** |
| 7 | Payout probability beats the no-strategy baseline | > 0.20 | 0.424 at 1% risk | **PASS** |
| 8 | Order can be placed at the target firm | binary | **no CME adapter exists** | **FAIL** |
| 9 | Entry cost measured, not assumed | binary | **never measured** | **FAIL** |
| 10 | Firm rules fully modelled | binary | consistency caps and news rules unverified | **FAIL** |
| 11 | A live fill has been observed | binary | **never** | **FAIL** |
| 12 | Refutation experiment completed | 400 trades | not started | **FAIL** |

**Seven of twelve pass. All five failures are engineering and
measurement, not evidence.**

### Verdict: **CONDITIONAL GO**

Conditional on items 8–12, in that order. The evidence is no longer the
binding constraint; the absence of an execution path is.

---

## 10. The ten final outputs

**1. Complete deployment blocker map** — §1. Three FATAL (one resolved
here), six MAJOR, four MINOR. Ranked: F2 (no CME execution path), M3
(execution latency), F3 (unmeasured entry cost), M4 (unmodelled firm
rules), M1 (validation duration).

**2. Highest-value remaining research question** — *Not* a research
question. It is: **what is the actual fill slippage on a resting stop
order in NQ.F and US2000/USD at 10:00 Eastern?** It is the only quantity
that can still move the decision, it cannot be obtained from any
historical bar, and ten weeks of demo trading produces it as a
by-product of item 12.

**3. Highest-risk unresolved assumption** — That execution is prompt. A
one-bar delay removes 33% of the edge, it is the largest measured
friction, and it is the only one with **no** supporting evidence
whatsoever: not a single live fill has ever been observed by this
programme.

**4. Smallest live validation experiment** — 400 trades, 51 trading
days, 13 cross-asset instruments, no Monday or Wednesday, opening range
not touching yesterday's close, 1% daily risk split across signals,
demo account. Kill if cumulative R ≤ 0 (4.7% false-kill rate).

**5. Fastest path to first payout** — FundedNext Flex 50K, CME futures,
1% risk, the 13-instrument both-filter configuration. Modelled 90-day
payout probability **0.383**, $80 fee, median 17–20 trading days to the
gate among successful runs. Gated entirely on F2.

**6. Fastest path to statistically credible deployment** — Run item 4 in
parallel with building F2, not after it. The demo experiment needs the
same order path a live account does, so the ten weeks of validation and
the three-to-six weeks of engineering overlap almost completely. Total:
**about three months to a credible decision**, against 6.7 months for
full 80%-power confirmation, which should not be waited for.

**7. Exact recommendation for P817** — **Build the CME execution
adapter and run the 400-trade refutation experiment on demo. No further
alpha research.** Specifically: a Tradovate or Rithmic adapter behind
the existing `VenueAdapter` Protocol, tested against `RecordingVenue`'s
fault injection; event-driven fills, because M3 prices polling at a
third of the edge; a fill log recording requested level against achieved
price on every entry, which is the measurement in output 2. P817 is an
engineering milestone.

**8. P(current evidence survives live trading) ≈ 0.40**

Derived rather than asserted:

| factor | estimate | grounds |
|---|---|---|
| the state effect is real, not noise | 0.90 | cleared family-wise at p = 0.00025 **and** independently replicated on 16 instruments in another asset class at t = +5.58 |
| the effect is not materially inflated | 0.75 | P814 measured walk-forward at ~60% of in-sample; but the transfer came in *larger*, which argues against heavy inflation |
| execution does not consume it | 0.80 | measured: realistic friction leaves 93%; survives 3× assumed cost |
| no unmodelled killer (spread, queue, platform) | 0.75 | the one genuinely unmeasured quantity |
| **product** | **≈ 0.40** | |

**9. P(current evidence survives funded-account deployment) ≈ 0.28**

0.40 × ~0.70 for the barrier-specific risks not in the evidence: firm
rules not modelled (M4), adherence under a live drawdown limit (m4), and
the three-year decay of the instrument ranking (M5).

**10. P(at least one payout within 90 days) ≈ 0.05**

Two components, and the second dominates:

* **Conditional on being live and trading from day one:** 0.40 ×
  0.383 + 0.60 × ~0.12 ≈ **0.22**. The second term is the chance a
  strategy with no edge still crosses the barrier on variance alone,
  which is not small and should never be modelled as zero.
* **P(live and trading within the first two weeks of the ninety):** ≈
  **0.20**. No CME adapter exists, F2 is a three-to-six week build, and
  the honest experiment runs on demo first.

0.22 × 0.20 ≈ **0.05**.

This is the number the brief most wants and it is the one most likely to
disappoint. It is low almost entirely because of **software that does
not exist**, not because of evidence that does not hold. The evidence
has never looked better; the account has never been reachable.

---

## 11. What P816 changed

1. **Found that twelve milestones of funded-account analysis priced
   instruments no target firm offers**, and fixed it.
2. **Corrected P815's headline finding.** "Increasing expectancy
   decreases payout probability" is an artefact of one-trade-per-day
   sizing. Under a daily risk budget, selectivity helps at every
   universe size.
3. **Replicated the two strongest state findings** on a different asset
   class, a different era and different microstructure — the first
   genuinely independent confirmation this programme has produced.
4. **Produced the first configuration that is positive after realistic
   friction and robust to a 3× cost error**: 13 cross-asset instruments,
   no Monday or Wednesday, opening range not touching yesterday's close.
   Gross +0.0981 (t = +9.48), 3.27 bps breakeven, 0.424 payout
   probability.
5. **Moved the binding constraint from evidence to engineering.**

---

## Appendix

**Published report:** <https://claude.ai/artifact/HVhJcKMMgz5xKC3wA4FPHB>

**Machine-readable:** `atlas.json` — every scenario, grid, ladder and
ranking above.

**Code:** `apps/core/scripts/research/p816/` — `universe.py` (the
expansion list and what the vendor actually serves), `execution.py`
(seven frictions, each re-walking the tape). The rule, feature layer and
payout model are P815's `orb30.py`, `state.py`, `conditional.py` and
`funded.py`, reused unchanged so the transfer test is a test of the
market and not of a reimplementation.
