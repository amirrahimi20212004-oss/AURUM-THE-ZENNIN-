# Volatility-to-Edge Discovery: Ranked Feasibility Report (2026-11-12)

**Authority.** Owner message "AURUM — VOLATILITY-TO-EDGE DISCOVERY". Design only, $0.

**Nothing new was analysed.** No new historical outcome analysis, no purchase, no protected data, no trading. The
evidence used is:
* results already in the registry (`two_model/EXPERIMENT_REGISTRY.csv`), the conditions ledger, the EX1 and S1-tail
  reports, and the MMF audit;
* free Databento metadata (availability, record counts and cost quotes only) in `options_data_audit.json`.

## 0. The governing constraint: a magnitude forecast is not an edge

**Optional stopping.** For a price path with no drift (a martingale), every entry and exit rule built from stops,
targets, breakouts and time exits has an **expected gross payoff of zero**, *whatever the volatility*. Knowing that
today's move will be large changes the **variance** of a trade's payoff, not its **mean**. That is why S1 is convex
yet earns about zero on average: L1 and the S1-tail decomposition show +50.9 pts per large-move morning, cancelled by
−2.6 on every other morning.

**What a volatility forecast can produce value through.** Only three channels, each a separate falsifiable claim:

| Channel | Requirement | Which route uses it |
|---|---|---|
| **C-NM: non-martingale dynamics that vary with forecast volatility** | Trend persistence or mean reversion whose *strength* depends on the forecast (e.g. breakouts persist on high-information days, reversion works on quiet days) | Routes 1 and 2 |
| **C-VRP: a mispriced price of volatility** | The traded instrument's price (implied variance) differs from the forecast, and the forecast is *more accurate than the market's* after spreads | Route 3 |
| **C-COST: costs and constraints scale differently from risk** | Fixed per-contract costs and integer contracts matter more on some days | All routes. Second-order: costs are 2–5% of R for S1 |

**What must be measured separately for every route:** **M** magnitude (|move|), **D** direction (hit rate),
**P** trade success probability (win, or target before stop), and **E** net expected payoff (R and $, after costs).
* Magnitude skill is already established (MMF).
* Any route claiming value must show **E**. It must also show the mechanism's predicted pattern in D or P (C-NM), or
  in the premium-versus-forecast gap (C-VRP).

## 1. Ranked summary

| Rank | Route | Mechanism | Prior plausibility | Power for an economic effect | Data and cost | Verdict |
|---|---|---|---|---|---|---|
| **1** | **Direct volatility trading: 10:00 same-day-expiry options against the MMF T2 forecast** | C-VRP; the forecast maps to payoff with **no directional assumption**, and the horizon matches exactly (10:00 → 16:00 expiry) | Low to moderate: implied volatility usually contains most time-series information, and market makers see the same opening data | Stage 0 needs no outcomes and decides on its own. Stage 1: power 0.49–0.76 for a VRP of 10% of premium; conditional splits underpowered | QQQ (OPRA cbbo-1m from 2013-04) and NQ options (GLBX bbo-1m from 2010-06). Stage 0 sample **≈ $1–3**, needs approval | **Recommended next step: Stage 0 only, outcome-blind** |
| 2 | Cross-strategy information-intensity test (S1 breakout against S3 VWAP reversion, opposite predicted signs) | C-NM | Low: related DEV conditions failed (EX1 H2/H3, C1, C1-EXPL); the EX1 adaptive selector had no survivor | Correlations: MDE ρ 0.056–0.085. Economic gains: power 0.12–0.39 for 0.05–0.10 R | $0 on 2012-11 → 2016 (strategy outcomes unseen; MMF forecasts exist). DEV needs the c.0 adapter | Deferred. Only as a $0 mechanism test if Route 1 fails and the owner wants it |
| 3 | S1 gating by MMF | C-NM (breakouts more real on high-information days) | **Low, with contrary DEV evidence:** the closest condition (S1 with narrow OR, H2) gave −0.71 pts against +1.61 unconditional | Half-split MDE 0.25–0.26 R against S1's unconditional +0.027 R; power 0.12 at 0.05 R. Payoff rests on about 35–50 effective large-move episodes per window | $0 | **NO-GO as a stand-alone experiment** (subsumed by Route 2) |
| — | Forecast-conditioned strategy selector | — | **Insufficient evidence**: no component strategy has positive net expectancy, and the regime selector failed (EX1) | — | — | **Not proposed** |

## 2. Route 1: direct volatility trading (C-VRP)

**Economic mechanism.**
* A short at-the-money straddle sold at 10:00 and expiring at 16:00 pays premium − |S₁₆:₀₀ − K|.
* Its expectation is the premium minus E|move|, so its sign is set by implied against expected realised variance:
  the variance risk premium (VRP).
* MMF gives E|move| ≈ √(2/π)·σ̂ from the T2 forecast. Value requires two things: a VRP exists after spreads, and/or
  MMF identifies days when implied is too high or too low.
* **No directional assumption** is needed. This is the only route where magnitude skill maps directly to payoff.

**Data audit** (free metadata, `options_data_audit.json`; nothing purchased)

| Item | NQ options on futures (CME) | QQQ options (OPRA) |
|---|---|---|
| Dataset / schema | `GLBX.MDP3` `NQ.OPT` (parent); `bbo-1m` from **2010-06-06**; `definition` from 2010-06 | `OPRA.PILLAR` `QQQ.OPT`; `cbbo-1m` and `definition` from **2013-04-01** (`cmbp-1` only from 2023-03-28) |
| Full-chain cost, one week | bbo-1m $9.62 (7.2 M records, 2019) | cbbo-1m $2.15 (14.5 M records, 2023) |
| 10:00 ± 2 min window, whole chain, one day | $0.03–0.09 (21k–65k records, 2012–2021) | about $0.004–0.02 (estimated; to quote) |
| Definitions, one day | $0.002–0.004 | about $0.01 |
| Two-step plan | definitions → select same-day-expiry strikes within ±3% of the 10:00 price → quotes for those instruments only. About **$0.005/day** | the same. About **$0.005–0.01/day** |
| Same-day expiries | Weekly Friday expiries, and others by year: **to verify from definitions**. Exercise into the quarterly future; expiry time to verify (expected 15:00 CT = 16:00 ET) | Friday weeklies across 2013–2021; daily expiries only from late 2022 (to verify). American style, physically settled in shares; expiry at 16:00 ET |
| Alignment with MMF T2 (10:00 → 16:00) | Exact if expiry is 16:00 ET. Underlying = quarterly future (the MMF front is the same contract outside roll windows) | Very close: QQQ tracks the Nasdaq-100. There is a basis between QQQ and NQ (dividends, carry over 6 h are negligible) and an extra 16:00 settlement step |
| Liquidity, a priori | Thin; wide spreads likely | Deep; penny increments near the money |
| Licensing | Databento historical licence: internal research use, no redistribution or display. CME non-display terms **to verify** before purchase | OPRA historical: Databento licence plus OPRA terms (professional/non-professional status) **to verify** |
| Storage | Raw quotes stay in `/home/user/aurum_data`, never committed | same |

**Fees and constraints (to fix in the spec).**
* Sell at the bid and buy at the ask. No mid fills.
* Exchange, clearing and broker fees per contract (NQ options about $1–2.5 round turn; QQQ about $0.5–1.3), to verify.
* Integer contracts.
* NQ in-the-money expiry becomes a futures position, closed at settlement with futures slippage of 0.725 / 1.3 pts.
* QQQ assignment and pin risk at 16:00.
* Margin for short options (SPAN / Reg-T) for capital efficiency.
* Strategies are defined-risk (iron fly with wings ±2σ̂) to cap the tail. Unlimited-risk short straddles are reported
  only as a descriptive reference.

**Stage 0: economic-necessity screen.** Outcome-blind: no realised move, P&L or settlement is used.

**Sample.** All same-day-expiry Fridays 2012-11 → 2016-12 with frozen MMF forecasts, about 210 days. QQQ is primary;
NQ is reported if quotes exist. Measured at 10:00:
1. **Availability:** days with a same-day expiry and two-sided quotes on the ATM call and put.
2. **Cost:** round-trip half-spread of the ATM straddle and iron fly as a share of premium, plus fees.
3. **Ex-ante gap:** the distribution of log(implied variance 10:00 → 16:00 / MMF T2 forecast), with implied variance
   from the ATM straddle (Brenner–Subrahmanyam) and, where strikes allow, a model-free strip.
4. **Break-even.** Using MMF's **already measured** forecast-error distribution (2010–2016 audit, no new outcomes):
   the expected straddle edge from a frozen rule (sell when implied/forecast ≥ 1, else none) against the round-trip
   cost.

**Stage 0 GO to Stage 1** requires all of:
* ≥ 150 usable days;
* median round-trip cost ≤ 6% of premium;
* the model-based expected edge of the frozen rule ≥ 1.5 × cost.

Otherwise **NO-GO for Route 1** (outcome-blind).

**Stage 1** (later, separately approved).

**Hypotheses (falsifiable):**

| ID | Hypothesis | Test |
|---|---|---|
| H-V1, encompassing | MMF adds information about 10:00 → 16:00 realised variance beyond implied variance | Regress log RV on log IV and log MMF; coefficient on MMF > 0 (HAC); QLIKE of the combination against IV alone |
| H-V2, economic | The frozen defined-risk short-volatility rule, conditioned on MMF, has net expectancy > 0 *and* above (a) unconditional selling every day, (b) the same rule conditioned on EWMA, (c) a matched-frequency random selection of the same number of days | Session bootstrap |

**Magnitude, direction, success probability and payoff for Route 1:**
* Magnitude: IV and MMF against |move|.
* Direction: not applicable (delta-neutral at entry).
* Success probability: P(|move| < premium).
* Payoff: net of the bid/ask.

**Power.**

| Sample | MDE for a mean edge (share of premium, 80%, α 0.05) | Power at a 10% VRP | MDE for conditional splits |
|---|---|---|---|
| 2012-11 → 2016 (about 210 Fridays) | 0.154 | 0.49 | 0.31 |
| DEV (about 240) | 0.144 | 0.53 | 0.29 |
| Pooled (450) | 0.105 | 0.76 | — |
| VAL 2022–2023 with daily expiries (about 500, if available) | 0.10 | 0.80 | — |

* **Effective episodes.** Short-volatility tails come from about 6% of days: roughly 13–15 large-loss days per window.
  Tail risk (ES, worst day) will be very imprecise, which is why defined-risk structures are required.
* **Independence.** Option outcomes have **never been examined** on any period, so DEV is fresh for this question.
  2012–2016 MMF forecasts are frozen and out of sample; VAL 2022–2023 is the confirmation window (owner unlock;
  futures $3.79 plus options about $3–5).

**Risks.**
* Implied volatility is efficient: market makers price the opening information too. This is the most likely failure.
* Spreads exceed the edge.
* Short-volatility tails (2015-08, 2018-02, 2020-03) dominate small samples.
* Licensing terms.
* Expiry-time and contract-spec mismatches.
* QQQ/NQ basis.

## 3. Route 2: cross-strategy conditioning (C-NM)

**Candidate families and status** (registry preserved):

| Family | Type | Status | Eligible here? |
|---|---|---|---|
| EX1 S1 ORB | breakout, long-gamma-like | no edge (+1.61 pts, p 0.27); conditions NOT_SUPPORTED | yes (as a component) |
| EX1 S3 VWAP reversion | mean reversion, short-gamma-like | negative (−2.68 pts); H3 negative | yes (as a component) |
| EX1 S2 intraday momentum | momentum (15:30 → close) | negative; H1 (high rv20) +2.98, Holm 1.0 | descriptive only |
| EX1 S4 gap fade | reversion, 09:31 entry, **before** the MMF 10:00 origin | — | **no** (timing) |
| A1–A4, N1-* (sweep/reclaim, breakout) | reversion/breakout | REJECTED at G1 | low prior; not proposed |
| B-*, BV2-* (failed auction) | reversion | REJECTED; C2-b plausible but not economic | low prior; not proposed |
| ONZ-* | breakout/retest | **CLOSED by owner, no further variants** | **excluded** |
| SDZ | zones | no incremental edge | not proposed |
| AP-H08/H09 (FOMC/announcement) | event-driven | inconclusive | **no**: event-day volatility is scheduled and implied, and MMF has no event input |

**Mechanism (one joint hypothesis, not a selector).** *Information intensity*: on days when the 10:00 forecast is
high relative to the opening range, information is still arriving.
* **G** = σ̂(10:00 → 16:00)·P / (OR half-width): the expected rest-of-day move in units of S1's stop.
* Prediction: breakouts persist, so **S1 net R rises with G**. Reversion fails, so **S3 net R falls with G**.
* The opposite signs are what make it falsifiable. A volatility-level artefact would move both the same way.

**Hypothesis H-X1.** The combined statistic Z = (z_S1 − z_S3)/√2 > 0, where each z is the rank correlation of
per-morning net R (no trade = 0, all eligible mornings) with G.

**Arms.**
* G from MMF M4, from EWMA M2, and from rv20 alone.
* A matched-frequency filter: the same share of days kept, at random, with 1,000 draws.
* A circular-shift null.

**Fixed rule.** Kept days are those with G ≥ the trailing-252-session median: a fixed quantile, with no grid and no
threshold fitting.

**Magnitude, direction, success probability and payoff for Route 2:**
* Magnitude: |move| against G (known to be positive).
* Direction: S1 hit rate against G.
* Success probability: S1 stop-before-15:55 rate; S3 target-before-stop rate.
* Payoff: net R and $ per morning.

**Data.** 2012-11 → 2016-12 at $0: the engine grid and MMF forecasts exist, and S1/S3 outcomes there have **never
been computed**. About 850 S1 and 1,000 S3 mornings.

**Power.**
* MDE ρ = 0.085 per strategy and 0.056 combined.
* For economic size: half-split MDE 0.26 R; power 0.12 at 0.05 R and 0.24 at 0.10 R (S1, n 850).
* Effective episodes: about 35–50 large-move mornings, clustered in volatility regimes.

**Validation.**
* DEV (2017–2021) cannot confirm: every component feature was already scanned on these strategies.
* 2010–2016 is previously used, but its strategy outcomes are unseen.
* VAL 2022–2023 would be the independent confirmation.

**Risks.**
* Contrary DEV evidence on related conditions (H2, H3, C1).
* The effect is detectable only as a correlation, not at economic size.
* The selector it might motivate already failed in EX1.

## 4. Route 3: S1 gating (C-NM, single strategy)

**Hypothesis H-S1.** S1 net R per eligible morning increases with G; a fixed median gate raises net R per morning.

**What it is not.** It is not "MMF predicts large moves", which is already shown and does not imply E > 0.

**Why NO-GO.**
* **Power.** About 0.12 at an economically meaningful 0.05 R (n 850): the test is hopelessly underpowered.
* **Prior.** The closest DEV condition (narrow OR) went the wrong way.
* **Redundancy.** Route 2 contains this test as one half of a stronger, sign-coherent mechanism test.
* **Payoff concentration.** About 6% of mornings, so roughly 35–50 effective episodes per window.

## 5. Common requirements (every route)

* **Point in time.** Only frozen walk-forward forecasts with origin 10:00 (MMF M4/M5, EWMA M2), never realised
  volatility.
* **Fixed rules.**
  * Original entries and exits are preserved.
  * Thresholds are fixed quantiles of trailing ex-ante values, or no threshold (rank tests).
  * No P&L-optimised threshold.
* **Whole population.** Every eligible session counts, with no-trade sessions as 0. Metrics are per morning, not only
  per trade.
* **Costs.**
  * Futures: 0.725 / 1.3 pts per NQ round turn, plus integer MNQ/NQ contracts.
  * Options: pay the spread, pay fees, and model settlement and exercise.
* **Baselines.**
  * Ungated strategy.
  * No trade.
  * EWMA-conditioned.
  * rv20-only.
  * Matched-frequency random selection.
  * Circular shift.
* **Multiplicity.** Each route is its own family with Holm inside it. **Separate familywise corrections do not control
  the overall false-discovery probability across MMF, M-R2, U-MMF and these routes.**
* **Evidence labels.**
  * DEV = development only.
  * 2010–2016 = previously used: forecasts evaluated, strategy and option outcomes unseen.
  * VAL 2022–2023 = independent confirmation, owner unlock required.
  * Holdout 2024–2026 = locked.

## 6. Recommendation

**One next experiment: Route 1, Stage 0, the outcome-blind options economic-necessity screen.**

**Why this one.**
* It has the only mechanism in which a magnitude forecast maps directly to payoff without a directional assumption.
* It is decided **without looking at any outcome**: availability, spreads, and the ex-ante IV/forecast gap, with a
  break-even computed from MMF's already measured errors. If spreads or availability fail, the route ends
  definitively for about $1–3.
* It is the cheapest decisive step available.

**Its prior is modest:** implied volatility is often efficient.

**Cost and approval.**
* **≈ $1–3 Databento** (QQQ definitions plus 10:00 quotes for about 210 Fridays; NQ options as a cross-check).
* Purchase approval, a re-quote, a licence check, and a frozen Stage 0 spec with hashes are all needed first.
* Nothing is bought or run until approved.

**If Stage 0 fails.**
* Record a NO-GO for direct volatility trading.
* Close the volatility-to-edge question with MMF classified as "forecasting skill; no economic route found".
* Route 2 remains available only as a $0 mechanism test on 2012–2016, and it would probably detect only correlations,
  not economic gains.

**Not recommended.**
* S1 gating (NO-GO).
* Any forecast-conditioned strategy selector: there is not enough evidence to justify testing one.
