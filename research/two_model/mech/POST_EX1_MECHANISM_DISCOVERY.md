# Post-EX1 Mechanism Discovery — failure analysis, mechanism inventory, information-first design (2026-11-09)

**Superseded for F1/F2 by `F1F2_FROZEN_READY_SPEC.md` (the "ρ ≥ 0.06 ⇒ break-even" claim is withdrawn).**

**Status: DESIGN ONLY — no outcome-based experiment has been run; awaiting owner approval.**

This review ran no outcome tests, downloaded nothing billable, and opened no 2022–2023 or 2024–2026 data. Ten
E1-pilot files dated 2022 or later were counted by filename and never opened. EX1 and E1 results and
preregistrations are unchanged.

New evidence produced here comes from data already held (CME DEV `ohlcv-1m` and 587 DEV `mbp-1` windows) and is
non-predictive by construction: return scales, spreads, depth, event rates and measurement agreement. Files:
`data_audit.py/.json`, `measurement_check.py/.json`, `event_rate_check.py/.json`, and
`quote_pilot.py`, `pilot_session_quotes.csv`, `pilot_quote_summary.json` (official free quotes, metadata endpoints
only).

---

## Phase 1 — Failure analysis

The record covers 36 tested outcome hypotheses (A, B, N1, V2, E1, EX1) plus control experiments L1, P2, X1, P8 and
OF-F0. Each candidate cause is classified as demonstrated or hypothesis, with the evidence.

| Cause | Verdict | Evidence |
|---|---|---|
| **Weak or absent predictive signal** | **DEMONSTRATED — primary cause** | See below |
| **Entry/exit construction** | **DEMONSTRATED not to be the cause** of failure (the brackets cannot create edge); one open hypothesis | See below |
| **Transaction costs** | **DEMONSTRATED contributor, not the cause.** They are the binding hurdle for any future signal | See below |
| **Regime instability** | **Partly demonstrated** (non-stationarity is real); "edges exist but are regime-specific" is a **hypothesis** | See below |
| **Inadequate statistical power** | **DEMONSTRATED limitation of the testing design** | See below |
| **Data quality / measurement** | **DEMONSTRATED for the LSE phase, but not the cause.** Remaining limits are mechanism-specific | See below |

**Weak or absent predictive signal**
* At zero cost, every Model A/B variant has expectancy ≈ 0 or below. The best is A3 at +0.025 R [−0.08, +0.12].
* Hit rates P(+1R) are 0.42–0.51, matching the driftless coin-flip benchmark (L1: random entries give
  P(+1R) = 0.4995, gross −0.0005 R).
* No variant beats matched random-entry controls (DEV p_ctrl 0.25–1.0).
* EX1 gross per-trade means range from −2.0 to +3.7 pts, with every CI spanning 0.
* The E1 absorption effect is Δ = −0.04 / +0.02 R.

**Entry/exit construction**
* L1 proves the trader's brackets are zero-EV for a driftless price, so exits can only redistribute outcomes.
* Exit variants (stop 20/30, target 1R) never change the sign.
* Intrabar-ordering ambiguity is ≤ 1% of trades, and +1-bar latency makes no difference.
* **Hypothesis (not demonstrated):** Model B entries that fade 60-min extremes on 5m rejection bars were
  *significantly worse than random* on DEV (B-A −0.132 R vs control −0.062, p_ctrl ≈ 1.0). That would suggest
  mild short-horizon continuation. It did not replicate on VAL (p_ctrl 0.55).

**Transaction costs**
* Costs per trade are about 0.02–0.06 R for A/B and 0.64–0.75 pts in EX1. Removing them entirely still gives no
  positive edge (X1).
* The cost model is not distorting results. In held 2020–21 windows the time-weighted spread averages 1.74–1.81
  ticks, so an aggressive round trip costs about spread + commission ≈ 0.66–0.68 pts. Aurum charges 2 ticks +
  commission = 0.725 pts, which is about right and slightly conservative.

**Regime instability**
* NQ's 1-min σ rose from 1.6 pts (2017) to 6.4 pts (2020–21).
* Median top-of-book size fell from 11 to 2–3 contracts, and the share of 1-tick spreads fell from 83% to about 30%.
* Year signs flip (e.g. EX1 U2: +3.4 pts in 2020, −7.3 in 2021; H4's effect sits almost entirely in 2020's 29
  trades).
* Rescaling (N1) and regime conditioning (EX1 H1–H4, P-CELL, P-RIDGE) did not rescue any rule.

**Inadequate statistical power**
* Strategy-level tests turn hundreds of trades into one very noisy P&L number:
  * Model A CI half-widths are ±0.06–0.15 R;
  * EX1 per-trade CIs are ±2.5–7 pts;
  * E1 Stage 1 CIs are ±0.4–0.5 R.
* The research-history Holm hurdle is now p ≤ 0.05/37 ≈ 0.0014.
* So "not shown" does **not** equal "absent" for U1, U4, H1, H4, A3 and A4. B-family, U2, U3 and H3, by contrast,
  are significantly negative or tightly bounded.

**Data quality / measurement**
* A/B/N1/V2 ran on an LSE vendor tape:
  * 69% of CME prints;
  * 9.5% of minutes differ by > 1 tick;
  * signal Jaccard 0.74 against CME;
  * tick-test signing agrees only 77% with the exchange.
* The CME rebuild reproduced the negative BV2-VA baseline (−0.138 R), and EX1 on CME also failed.
* Remaining limits: no historical options open interest (A5, B-C, O1–O3 untestable); MBP-1 cannot separate
  iceberg refreshes; 1-minute execution bars; no macro-event calendar.

**Diagnosis.** The demonstrated primary cause is that the rule-based setups carry no information about future
price direction beyond a coin flip. The process failure is that Aurum tested **strategies before establishing
predictive information**. Each test bundled a hypothesised signal with an arbitrary trading wrapper, so it measured
one noisy P&L number over a few hundred trades. That design can only detect very large effects. Every redesign also
added to the multiplicity burden. Costs then set a hard bar that any surviving signal must clear.

**Process correction adopted below:**
1. Measure predictive content first, as a forecasting quantity with many observations, against an explicit
   baseline, with positive and negative controls.
2. Translate it into a cost-relative economic threshold.
3. Only then design a trading rule.

---

## Phase 2 — Mechanism inventory

The criterion is that a mechanism must predict a *future* quantity. A large contemporaneous correlation (e.g. order
flow imbalance versus same-interval price change) is used **only** as a measurement-validity positive control, never
as evidence of predictability.

| # | Mechanism | Economic rationale and empirical support | Predictive (not contemporaneous) evidence | Plausible at a horizon we can trade (≥ 10–60 s) | Rank |
|---|---|---|---|---|---|
| M1 | **Order-flow imbalance and persistence** | Inventory/information models; OFI explains contemporaneous price changes (Cont, Kukanov & Stoikov 2014) | Yes but short-lived: deep OFI forecasts peak at about two average price changes, then decay (Kolm, Turiel & Westray 2023, *Math. Finance* 33(4)). Lagged cross-asset OFI improves forecasts but decays rapidly (Cont, Cucuringu & Zhang 2023, *Quant. Finance* 23(10)) | **Unknown for NQ at 60 s — the key open question.** Persistent order flow does **not** imply predictable prices: market-order signs are long-memory, yet prices stay diffusive because liquidity providers offset them (Bouchaud, Gefen, Potters & Wyart 2004, *Quant. Finance* 4(2)) | **1** |
| M2 | **Liquidity depletion and replenishment (resilience)** | Transient vs permanent impact (propagator model; Obizhaeva & Wang 2013, resilience; Large 2007, LOB resiliency) | Transient impact implies partial reversal after sweeps; the speed of refill should separate informed from uninformed flow. This is the general form of the trader's "absorption" claim, which E1 tested only at failed-auction levels | Possible at 10–60 s; the size versus cost is unknown | **2** |
| M3 | **Volatility compression and expansion** | Volatility clustering and mean reversion (HAR, Corsi 2009); intraday periodicity (Andersen & Bollerslev 1997) | **Strong:** future realised volatility is highly predictable. The open question is whether "compression" adds anything beyond HAR plus time of day | Yes for volatility; **no direct directional EV.** It informs risk and stop scaling only (no options data) | **3** |
| M5 | **Short-horizon price impact (λ, impact asymmetry)** | Kyle λ; square-root impact law | Impact is contemporaneous by definition. Its predictive parts (transient decay; λ as an illiquidity/volatility predictor) are covered by the M1 horizon curve, F2a and M3 | Covered inside F1/F2 | 4 (folded in) |
| M4 | **Intraday continuation and reversal** | Gao, Han, Li & Zhou 2018; Baltussen et al. 2021; Heston, Korajczyk & Sadka 2010 (same-slot periodicity) | Documented for index futures and ETFs, but EX1 found S2 net −1.75 pts (CI upper +0.89) on our DEV years | DEV bars are already mined by EX1, so any new DEV test is exploratory and confirmation needs VAL bars (not authorised) | 5 (deferred) |

Citations for M1 and the Bouchaud paper were re-checked this session against publisher/arXiv abstracts. The others
come from the earlier OPTIONS_ORDERFLOW and ADAPTIVE_REGIME reviews or are standard references, and were not
re-verified today.

**Ranking rule:** predictive (not contemporaneous) support × plausibility at a horizon we can trade × information
value for Aurum's open questions ÷ data cost.

* M1 and M2 rank top because they decide the entire order-flow branch: the trader's Model B, E1 Stage 2/3 and any
  future `mbp-10` spend. They share one purchase.
* M3 is free and nearly certain to "work", but has little P&L value.
* M4 is deferred because Aurum's DEV data has already been used for it.

---

## Phase 3 — Information-first experiments

### Common rules

* **Prediction-time stamping:**
  * every predictor uses only `ts_recv` < t (the causal clock fixed in E1 v1.3.1);
  * targets use the mid-price strictly after t;
  * each experiment has a prefix-invariance test.
* **Targets** are mid-price changes (no bid-ask bounce), vol-scaled for testing by σ̂_t (RV of the prior 30 min,
  known at t) and reported in points for economics.
* **Economic threshold — break-even predictive correlation:** for a forecast with correlation ρ to the
  horizon-h mid change (σ_h), the top-decile conditional move is ≈ 1.755·ρ·σ_h. Aggressive round-trip cost is
  c = $4.50 commission + mean spread ≈ 0.52–0.68 pts. Hence **ρ_BE(h) = c / (1.755 σ_h)**.

  At h = 60 s:

  | | 2017 | 2018 | 2019 | 2020 | 2021 |
  |---|---|---|---|---|---|
  | σ_60s (pts) | 1.61 | 3.91 | 2.90 | 6.43 | 6.38 |
  | Time-weighted spread (ticks) | 1.17 | 1.40 | 1.22 | 1.81 | 1.74 |
  | c (pts) | 0.52 | 0.57 | 0.53 | 0.68 | 0.66 |
  | **ρ_BE** | 0.18 | 0.084 | 0.10 | **0.060** | **0.059** |

  **Design threshold: ρ_BE = 0.06** (the most favourable years). "Useful" means ≥ 1.5·ρ_BE ≈ 0.09. An effect below
  ρ_BE cannot pay for aggressive execution in any year.
* **Inference across the research history:** each new primary hypothesis enters the 36-hypothesis Holm ledger.
  With all prior p ≥ 0.10, the first step requires p ≤ 0.05/(36 + k), where k = new primaries (k = 3 for F1 + F2:
  p ≤ 0.00128, one-sided z ≥ 3.02). Power is computed at that level.
* **Estimation-first reporting:** every result is reported as a CI against ρ_BE, so a null can **exclude** the
  economically useful region instead of merely "not detecting".
* **Dependence:**
  * targets are non-overlapping;
  * inference uses session-cluster bootstrap (sessions are independent draws spread over 5 years);
  * within-session dependence (volatility clustering, intraday seasonality) is absorbed by the design effect
    `deff`, which Stage A estimates.
* **Controls in every experiment:**
  * positive control (an effect known to exist, e.g. OFI at 1 s; contemporaneous OFI–return R²);
  * negative control (predictor shifted to a random other session at the same clock time);
  * a baseline model the signal must beat.

### F1 — Order-flow imbalance horizon-decay curve (M1) — **recommended first experiment**

* **Known at t:**
  * OFI over [t−60 s, t) and [t−10 s, t), normalised by mean top-of-book depth (Cont–Kukanov–Stoikov,
    event-level from `mbp-1`);
  * aggressor-signed volume over [t−60 s, t);
  * queue imbalance (b−a)/(b+a) at t;
  * the past 60-s mid return;
  * σ̂_t; time of day.
* **Predicted:** the mid change over (t, t+h].
* **Horizons:** primary h = 60 s; secondary curve h ∈ {1, 10, 30, 300} s.
* **Prediction times:** every 60 s, 09:35–15:54 ET, so 380 non-overlapping primary targets per session.
* **Primary hypothesis H-F1:** the partial correlation of OFI₆₀ with the 60-s future vol-scaled mid change,
  controlling for the past 60-s return and time of day, is > 0. It is a fixed predictor with a prespecified sign
  and no fitting.
* **Baselines:**
  * B0 martingale (0);
  * B1 = past-return AR(1) + time-of-day mean. OFI must add beyond B1, because OFI is strongly correlated with the
    past return.
* **Secondary (exploratory, Holm within F1):** a cross-fitted ridge composite of all predictors (5-fold by
  session) versus B1, OOS R² (Campbell–Thompson). Plus the decay curve.
* **Controls:**
  * positive: h = 1 s queue-imbalance / OFI prediction must be clearly > 0 (literature: strong at about one price
    change), and contemporaneous OFI–Δmid R² must be large. If either fails, the pipeline is invalid and no
    conclusion is drawn;
  * negative: a cross-session shifted predictor.
* **Minimum useful improvement:** partial ρ ≥ ρ_BE = 0.06 (break-even); "useful" ≥ 0.09.
* **Trading implication:**
  * if ρ₆₀ < 0.06 with a tight CI, no aggressive order-flow strategy at ≥ 1 minute can pay costs on NQ. That closes
    the absorption/order-flow branch at Aurum's horizons;
  * if ρ₆₀ ≥ 0.09, design a cost-explicit rule and confirm it on fresh sessions;
  * passive execution (maker) is out of scope: it requires queue-position modelling.
* **Power:**

  | | deff 2 | deff 4 |
  |---|---|---|
  | 40 sessions: n = 15,200 targets, SE(ρ) = √(deff/n) | 0.0115 | 0.0162 |
  | 40 sessions: 80%-power MDE at z = 3.02 (3.86·SE) | **0.044** | **0.063** |
  | 40 sessions: power at ρ = 0.06 | 0.99 | 0.75 |
  | 40 sessions: true ρ = 0, upper 95% bound | 0.019 → ρ_BE excluded | 0.027 → ρ_BE excluded |
  | Stage A (20 sessions): MDE | 0.063 | 0.088 |

  For comparison, EX1 could not detect per-trade effects below about 4–9 pts. ρ = 0.06 corresponds to about 0.7 pt
  per top-decile prediction in 2020–21.
* **Prior and expected result:** the literature puts the forecast peak near two price changes. NQ has many mid
  changes per minute, so ρ₆₀ is expected around 0–0.03. P(ρ₆₀ ≥ 0.06) ≈ 0.1–0.15 (subjective).
* **Staging:**
  * Stage A = the first 20 sessions (4 per year), with a **non-binding futility** check: stop if the upper 90%
    bound of ρ₆₀ < 0.03. There is no interim efficacy look, so α is not inflated;
  * Stage B = all 40 sessions.

### F2 — Liquidity depletion and replenishment (M2); same data as F1, $0 extra

* **Event at t_e:**
  * one-second aggressor volume on one side is ≥ the 99th percentile of 1-s aggressor volume over the previous
    30 min of the same session (a causal threshold);
  * the best price on that side moves ≥ 4 ticks;
  * at most one event per 60 s.

  The audit shows that "≥ 2-tick sweeps" happen about 20 times per minute in thin books, so a fixed-tick definition
  is meaningless.
* **Known at t_e + 2 s:**
  * sweep size and displacement;
  * replenishment ratio = displayed size on the swept side at t_e + 2 s ÷ pre-sweep top size;
  * spread recovery;
  * OFI₆₀ (the F1 baseline).
* **Predicted:** the signed mid change over (t_e + 2 s, t_e + 62 s] (+ = continuation).
* **Primary hypotheses:**
  * **H-F2a:** mean signed change ≠ 0 (transient-impact reversal versus continuation);
  * **H-F2b:** the signed change decreases with the replenishment ratio (absorption → reversal), incremental to
    OFI₆₀.
* **Baseline:**
  * for H-F2a: 0;
  * for H-F2b: the unconditional event mean plus OFI₆₀.
* **Minimum useful effect:** |mean| or the top-versus-bottom replenishment-quintile difference ≥ c ≈ 0.6 pts.
* **Power:** the event count is estimated in Stage A (expected hundreds per session at the 99th-percentile
  threshold). With ≥ 4,000 events, a cluster SE of about σ₆₀·√(deff/n) ≈ 0.1–0.15 pts (2020–21 σ) puts the 0.6-pt
  threshold at ≥ 4 SE.
* **Trading implication:** this directly tests the general form of the trader's absorption mechanism on a
  representative sample.
  * If F1 and F2 both exclude break-even effects, recommend closing E1 (its futility stop is non-binding, so no α
    cost) and the order-flow branch.
  * If F2b is positive, it gives a specified, cost-relative follow-up.

### F3 — Volatility compression → future realised volatility (M3); $0, held bars (optional companion)

* **Known at t** (every 30 min, 10:00–15:00):
  * HAR inputs (prior-day, prior-week and last-30-min RV);
  * a diurnal profile fitted on training years;
  * compression measures (last-30-min range ÷ same-slot 20-day median; NR-type contraction).
* **Predicted:** log RV over (t, t+30 min].
* **Baseline:** HAR-intraday. Compression must add beyond it.
* **Metric:** OOS QLIKE, Diebold–Mariano test with session blocks, using EX1's walk-forward folds.
* **Minimum useful improvement:** ≥ 2% QLIKE reduction.
* **Trading implication:** risk and stop scaling only; no directional EV. This makes it a positive control for the
  forecasting framework.
* **Power:** about 600 OOS sessions × 10 slots. Even 1% QLIKE differences are resolvable.

### F4 — Intraday continuation/reversal (M4): deferred

It would be exploratory on mined DEV bars, and confirmation needs VAL bars ($2.56), which are not authorised. Not
proposed now.

---

## Phase 4 — Databento feasibility

| Held data | Content | Usable for |
|---|---|---|
| CME `ohlcv-1m` DEV 2017-04 → 2021-12 | 1,163 sessions | F3; return scales; F1/F2 calendar and σ̂ |
| CME `mbp-1` DEV windows | 587 files, 1.31 GB, 8,031 minutes (2.08% of DEV RTH), 4.9 M trades | Measurement validation, code tests, F1 positive-control plumbing |
| CME `mbp-1` 2022–2023 windows (E1 pilot) | 10 files | **Not opened** (VAL era) |

**Is a representative sample necessary for F1/F2? Yes.** The held windows are:
1. **Event-selected:** chosen on price location near the prior value area (BV2-VA signals), which is directly
   relevant to the order-flow relation being tested;
2. **Time-skewed:** 44% start 09:00–10:59 ET, against 23% for uniform RTH;
3. **Short:** median 8 minutes, which truncates 60–300 s horizons and day-level variation.

They suffice for pipeline validation, but inference on them would be selection-biased.

**Which schema? `mbp-1`.** The zero-cost measurement check on 587 held windows (no outcomes) shows the cheaper
schemas cannot reproduce the event-level OFI:

| Correlation with event-level OFI | 10 s | 60 s |
|---|---|---|
| 1-s snapshot OFI (`bbo-1s`) | 0.70 | 0.67 |
| Aggressor-signed volume (`trades`) | 0.62 | 0.60 |

Using a proxy would attenuate ρ by about one third and confound OFI with queue churn. `mbp-1` contains trades with
aggressor side, BBO sizes and every top-of-book event, so it serves F1 and F2 both. `mbp-10` (depth beyond the touch)
is not needed for these hypotheses.

**Official free quotes** (`pilot_session_quotes.csv`):
* metadata endpoints only;
* `NQ.c.0`, `GLBX.MDP3`, full RTH 09:30–16:00 ET per session, DST-aware;
* sessions drawn by a fixed seed (2026), year-stratified, from tradeable DEV sessions, before any outcome.

| Design | Sessions | `mbp-1` | `trades` | `bbo-1s` |
|---|---|---|---|---|
| **Stage A** | 20 (4/yr) | **$6.53** (3.9 GB) | $5.08 | $0.63 |
| **Stage B (cumulative)** | 40 (8/yr) | **$12.69** (7.6 GB) | $9.74 | $1.27 |
| Maximum (not proposed) | 60 | $20.33 | $15.42 | $1.91 |

`mbp-1` costs $0.17 (2017) to $0.50 (2021) per session; the largest single session is $0.79. Seven of the 40
sessions overlap held windows (595 minutes). Requesting only the gaps would save about 4% (≈ $0.5). The exact figure
comes from re-quoting at approval.

---

## Phase 5 — Research discipline

* EX1 (`9961f71`, `75833b1`) and E1 (frozen `9ba33f2`; Stage-1 results) are unchanged. EX1's failed candidates are
  not reopened.
* No 2022–2023 or 2024–2026 access. The F1/F2 sample is DEV-only.
* The research-history ledger becomes m = 39 when F1 and F2 are preregistered. F3, if approved, adds 1.
* No strategy optimisation: F1 and F2 use fixed, literature-defined predictors with prespecified signs and
  horizons. The only fitted object is the secondary composite, which is cross-fitted by session.
* Any positive exploratory finding must be confirmed on **fresh** sessions (unsampled DEV sessions, never
  downloaded) under a new freeze before any strategy is designed.

---

## Deliverables

### Ranked plan

| Rank | Experiment | Mechanism | Data | Cost | Decision it informs |
|---|---|---|---|---|---|
| **1** | **F1** OFI horizon-decay | M1 | `mbp-1`, 40 random DEV sessions | **$12.69** (Stage A $6.53) | Whether order flow has predictive value at tradeable horizons |
| 2 | F2 depletion/replenishment | M2 (+ M5) | Same purchase | $0 extra | Whether the general absorption mechanism exists; fate of E1 |
| 3 | F3 volatility compression | M3 | Held bars | $0 | Risk scaling; framework positive control |
| — | F4 continuation/reversal | M4 | Needs VAL bars | Not now | Deferred |

### Recommended first experiment: F1, with F2 preregistered on the same data

### Expected information value

* **If null (prior ≈ 85–90%):** the 40-session CI should exclude ρ ≥ 0.06 (and the F2 effects ≥ 0.6 pt). That would
  justify closing the order-flow branch and stopping E1. It avoids E1 Stage 2 ($15.55 quoted) and Stage 3, plus any
  further order-book spend, so the experiment roughly pays for itself in avoided spend and redirects effort.
* **If positive (≈ 10–15%):** Aurum gets its first cost-relative predictive signal, with known decay, on a
  representative sample. That is the prerequisite for any viable strategy.
* **Either way:** the result is decisive. Unlike previous tests, it is powered for break-even-sized effects, not
  only large ones.

### Maximum required data budget

**$13.35** = Stage B official quote $12.69 + 5% interrupted-stream headroom, hard-capped. Stage A alone is capped at
$6.86.

Conditions before any download:
1. owner approval of the frozen F1/F2 preregistration and this exact cap;
2. a fresh official re-quote ≤ cap;
3. the owner confirms remaining credit and that the monthly limit is ≥ prior usage + cap. The previous worst case
   was ≤ $19.10 spent;
4. a gated fetcher (as in E1): an approval file with the window-file SHA-256, DEV-only, cumulative worst-case
   accounting.

**Nothing is downloaded and no outcome is computed until you approve.**
