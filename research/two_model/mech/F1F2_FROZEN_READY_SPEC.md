# F1/F2 Frozen-Ready Specification — order-flow information experiments (2026-11-09)

**Status: FROZEN-READY. Not frozen, not purchased.** This document answers the owner's ten final-gate requirements.
It becomes the frozen preregistration only when the owner approves it and it is committed together with the
analysis code, before any F1/F2 market data is downloaded.

So far no billable data has been downloaded and no new market outcome has been computed. Every number below comes
from one of three sources:
* **synthetic simulations** (`f1f2_power_sim.py`);
* **predictor-only or descriptive statistics** of data already held (`ofi_autocorr_check.py`, `data_audit.py`,
  `measurement_check.py`, `event_rate_check.py`);
* **free metadata quotes** (`f1f2_sample.py`).

It supersedes the F1/F2 sections of `POST_EX1_MECHANISM_DISCOVERY.md`. In particular, the claim that correlation
≥ 0.06 implies break-even is **withdrawn** (see §6).

**Objective:** find a stable, forward-looking order-flow signal whose *executable* net value can support an intraday
strategy. Predictive accuracy and net trading value are **separate endpoints**, and trading value is gated behind
predictive evidence.

---

## 1. Endpoints

| ID | Endpoint | Type | Family |
|---|---|---|---|
| **F1-P** | Partial slope of OFĨ₆₀(t) on the 60-s future vol-scaled mid change, beyond baseline B1 (§5) | Predictive, primary | Research ledger |
| **F1-E** | Net value of the preregistered executable rule built on the cross-fitted F1 forecast (§6) | Economic, primary | Gated behind F1-P |
| **F2a** | Mean signed 60-s mid change after a confirmed sweep (continuation vs reversal) | Predictive, primary | Research ledger |
| **F2b-P** | Partial slope of the post-sweep signed change on log replenishment ratio, beyond OFĨ₆₀ + B1 (§7) | Predictive, primary | Research ledger |
| **F2-E** | Net value of the preregistered executable F2 rule (§7.6) | Economic, primary | Gated behind F2a or F2b-P |
| S-* | Decay curve (h = 10, 30, 120, 300 s), OFĨ₁₀, queue imbalance QI, signed trade volume TSV, M1+ composite, event-time OFI, by-year and by-rv20 splits | Secondary, exploratory | Holm within secondaries; never decision-making |

---

## 2. Data, population and sampling (req. 5, 9, 10)

* **Source:**
  * Databento `GLBX.MDP3`, schema `mbp-1`, symbol `NQ.c.0`, `stype_in = continuous`;
  * window 09:30:00–16:00:00 America/New_York per session (DST-aware, `zoneinfo`).
* **Target population:** tradeable CME NQ **DEV** RTH sessions with rv20 known, i.e. N = 973 sessions in 2017-04 →
  2021-12. "Tradeable" means:
  * ≥ 380 RTH bars;
  * roll window (roll − 1 … roll + 8) excluded;
  * same-contract prior day;
  * not Databento-degraded.

  These are the sessions on which Aurum would trade. VAL 2022–2023 and holdout 2024–2026 are excluded and never
  requested.
* **Selection uses only information available before each session:**
  * calendar year;
  * rv20 = mean RTH 1-min realised volatility over the prior 20 sessions.

  No outcome of any sampled session (and no order-book data) is used.
* **Design:** the population is sorted by (year, rv20). Four independent systematic samples of 20 are drawn with
  random starts (seed 20261109): blocks **A, B1, B2, B3**. Each block is a proportional, implicitly stratified
  sample, so Stage A alone and every union of blocks are representative. A duplicate goes to the next unused
  session in sort order.

  | | Population | Block A | A + B1 |
  |---|---|---|---|
  | Year share 2017–2021 | .15 / .21 / .21 / .21 / .22 | .15 / .20 / .25 / .20 / .20 | .15 / .20 / .225 / .20 / .225 |
  | rv20 quartiles (×10⁻⁴) | 3.01 / 3.71 / 5.44 | 2.94 / 3.63 / 5.00 | 2.94 / 3.64 / 5.19 |

  Weekday shares match within sampling error (`f1f2_sample_quotes.json`).
* **Protected data:**
  * EX1, E1 and all earlier results and preregistrations are unchanged;
  * the ten E1-pilot `mbp-1` files dated 2022 or later stay unopened;
  * the 587 held DEV windows are used only for code tests, and are excluded from F1/F2 inference.

---

## 3. Clock, timestamps, book state, boundaries, rolls (req. 3)

**3.1 Causal clock.**
* All causal cutoffs use `ts_recv` (Databento capture time, ns UTC), as in E1 v1.3.1. `ts_event` is used for
  diagnostics only.
* **Predictors at decision time t** use records with `ts_recv < t` (strict).
* **Prices "prevailing at τ"**, used for targets and fills, come from the last valid state with `ts_recv ≤ τ`.
* Records are processed in file order, which is `ts_recv`-sorted (verified per file). Ties keep file order.

**3.2 Book states.**
* A *state* is the level-0 book after a record whose `flags` has **F_LAST (0x80)** set. Intermediate records
  inside an event batch are never states.
* A state is **valid** if:
  * bid_px_00 and ask_px_00 are defined (≠ UNDEF_PRICE);
  * ask > bid;
  * bid_sz_00 > 0 and ask_sz_00 > 0.
* Records with **F_BAD_TS_RECV (0x08)** are dropped.
* A record with **F_MAYBE_BAD_BOOK (0x04)**, or an action **R** (book clear), marks the interval from that record
  to the next valid state, + 5 s, as *invalid*.
* Mid = (bid + ask)/2; spread in ticks = (ask − bid)/0.25.

**3.3 Trades.**
* Records with action **T**:
  * side **B** = buy aggressor; side **A** = sell aggressor;
  * side **N** = unsigned, excluded from TSV. Its share is reported; > 1% of volume aborts the session.
* Action F records and non-trade actions never contribute to volume.

**3.4 Session boundaries.**
* No predictor uses any record before 09:30:00 ET. The first prediction is at 10:00:00 ET (a 30-min warm-up for
  normalisers and thresholds).
* Every target and exit must end by **15:59:00 ET**. No window crosses sessions.

**3.5 Contract rolls.**
* Sampled sessions are outside the roll window by construction.
* Each session's file must contain exactly **one `instrument_id`**, matching the DBN symbology mapping for
  `NQ.c.0` on that date. If not, the session is excluded and replaced by the next session of the same block's
  sort position. This substitution rule is fixed now.

**3.6 Gaps.** A prediction or event is excluded if any of these applies:
* no record arrives for > 5 s anywhere in [t − 300 s, exit time];
* the book is invalid at t, at the entry time or at the exit time;
* the window overlaps an invalid interval.

---

## 4. F1 variables (req. 3, 6)

**4.1 OFI, event-level (Cont–Kukanov–Stoikov).** For consecutive valid states n−1 → n (bid b, ask a, sizes qᵇ, qᵃ):

eₙ = 1{bₙ ≥ bₙ₋₁}·qᵇₙ − 1{bₙ ≤ bₙ₋₁}·qᵇₙ₋₁ − 1{aₙ ≤ aₙ₋₁}·qᵃₙ + 1{aₙ ≥ aₙ₋₁}·qᵃₙ₋₁

* eₙ is stamped at `ts_recv` of state n.
* The first state inside a window pairs with the last valid state before the window.
* A pair spanning an invalid interval contributes 0 and flags the window invalid.

**4.2 Clock-time aggregation (primary).**
* OFI_W(t) = Σ eₙ over states with t − W ≤ `ts_recv`ₙ < t.
* Normalisation: OFĨ_W(t) = OFI_W(t) / D̄(t), where D̄(t) = time-weighted mean of (qᵇ + qᵃ)/2 over [t − 1800 s, t).
* **Primary predictor: OFĨ₆₀(t).** Secondary: OFĨ₁₀(t); QI(t) = (qᵇ − qᵃ)/(qᵇ + qᵃ) of the last valid state
  before t; TSV₆₀(t)/D̄(t).
* *Event-time variant (secondary only):* OFI over the last 50 mid-price changes before t, normalised the same way.

**4.3 Prediction grid.**
* tⱼ = 10:00:00 + 10 s·j ET, for tⱼ ≤ 15:57:50: **2,148 decision times per session**.
* Targets therefore overlap six-fold, which is handled in §8.

**4.4 Target.**
* Latency L = 0.25 s; horizon h = 60 s (primary).
* y(t) = mid(t + L + h) − mid(t + L), in points. The target starts after the latency, so it is aligned with what
  could be executed.
* Vol scale: ŝ₆₀(t) = √6 × the SD of 10-s mid changes on the 10-s clock over [t − 1800 s, t).
* Test variable: ỹ(t) = clip(y(t)/ŝ₆₀(t), −8, +8).

**4.5 Baseline B1** (all known at t; meaningful lagged-return, volatility and time-of-day information):
* scaled lagged mid returns over [t−10, t), [t−60, t−10) and [t−300, t−60) (each ÷ ŝ₁₀·√length);
* log ŝ₆₀(t);
* spread(t) in ticks;
* log D̄(t);
* time-of-day dummies for six hourly bins (10–11 … 15–16);
* an intercept.

B1 is fitted by OLS. OFI must add information **beyond** these, because OFI is strongly associated with the
contemporaneous and lagged return.

---

## 5. F1 primary test (req. 7)

* **Primary horizon h = 60 s, fixed.** The other horizons are secondary and descriptive. No horizon is chosen after
  results.
* **Model complexity:** one predictor beyond B1 (OFĨ₆₀), with a prespecified **positive** sign. No tuning, no
  selection.
* **Statistic:** the pooled OLS partial slope β of OFĨ₆₀ in ỹ ~ B1 + OFĨ₆₀ over all sessions.
  * SE: session-clustered (CR1).
  * t-statistic referred to t(G − 1).
  * One-sided H₁: β > 0.
  * The partial correlation ρ is reported with a session-bootstrap 95% CI (B = 10,000, seed 11).
* **Why not Clark–West?** In synthetic nulls the cross-fitted Clark–West t was overdispersed (sd ≈ 1.35). Sessions
  in the same fold share estimation noise. The clustered slope t had sd 1.02–1.07, with rejection at nominal
  0.05 of 0.022–0.048 (`f1f2_power_sim.json`, `null_size`). Clark–West is kept as a secondary out-of-sample
  diagnostic.
* **Multiplicity (research history):**
  * the ledger holds 36 tested hypotheses (all recorded p ≥ 0.10);
  * F1-P, F2a and F2b-P are added, so m = 39;
  * Holm at FWER 0.05 makes the first step **p ≤ 0.05/39 = 0.00128**;
  * the economic endpoints are serially gated (F1-E is tested only if F1-P rejects, at the level at which F1-P
    rejected), so they need no extra α.
* **Two separate thresholds** (from the synthetic executable translation, §6.5):
  * **scientific detection target ρ_det = 0.03.** This is below economic break-even. The point is to establish
    whether *any* forward-looking OFI information exists and how it decays. Such information could be combined
    with other signals or with cheaper execution later, but it cannot justify trading on its own;
  * **economic thresholds:**
    * synthetic base-execution break-even ρ_BE ≈ 0.05 (net per trade −0.05 pt at ρ = 0.04, +0.15 at 0.06);
    * viability margin (E2: ≥ +0.25 pt per trade) needs **ρ ≈ 0.09**.

  The design must detect ρ_det, and **exclude ρ ≥ ρ_BE** when the truth is 0.

---

## 6. Forecast-to-trade translation (req. 1)

**The earlier claim is withdrawn.** With a Gaussian forecast and a cost threshold, any ρ > 0 is "break-even" at a
high enough entry threshold. What matters is the net value after bid/ask execution, fees, slippage, turnover and
estimation error. So the economic endpoint is evaluated directly with an executable rule, never inferred from ρ.

**6.1 Executable rule (preregistered, no tuning).**
1. **Forecast:** μ̂(t) = ŷ_M1(t) × ŝ₆₀(t), in points.
   * ŷ_M1 is the **cross-fitted** prediction of the F1 model (B1 + OFĨ₆₀).
   * Cross-fitting uses 5 folds by session; fold = rank of session date within the sample mod 5, so every fold
     spans all years.
   * A session's forecast never uses its own data.
2. **Expected cost:** ĉ(t) = half-spread(t) + mean half-spread over [t − 1800 s, t) + fee. The fee is $4.50 RT =
   0.225 pt.
3. **Trade iff |μ̂(t)| > ĉ(t).** The side is sign(μ̂). One NQ contract; one position at a time. The next decision
   is the first grid point after the exit fill.
4. **Entry:** a marketable 1-lot that arrives at t + L. It fills at the **ask (buy) or bid (sell) prevailing at
   t + L**, i.e. the live quote at arrival. If the book is invalid at t + L, the trade is skipped.
5. **Exit:** a marketable order sent at t + L + h arrives at t + 2L + h. It fills at the bid (long) or ask (short)
   prevailing then.
6. **Net per trade** = side × (exit fill − entry fill) − fee. It is reported decomposed into gross mid move,
   spread paid and fees.

**6.2 Stress execution.** L = 1.0 s; one extra adverse tick on **each** fill; fee $5.50.

**6.3 Reported quantities:**
* net and gross per trade;
* trades per session and fraction of decision times traded (turnover);
* net per session ($ and points);
* hit rate;
* per-year breakdown;
* session-bootstrap 95% CIs for net per trade and per day.

Top-of-book depth is ≥ 1 by validity, and a 1-lot is filled at the touch. Queue position and passive (maker)
execution are out of scope.

**6.4 Economic viability criterion (F1-E), all required:**
* **E1.** Base net per trade > 0, one-sided session-bootstrap p below the Holm level at which F1-P rejected.
* **E2.** Base point estimate ≥ +0.25 pt per trade (one tick of margin), and stress point estimate > 0.
* **E3.** ≥ 5 trades per session on average.
* **E4.** Net per session positive in ≥ 3 of the 5 years.

Only if all four hold is a strategy designed. That design is then confirmed on fresh, never-downloaded sessions
under a new freeze.

**6.5 Synthetic translation** (no market data; `f1f2_power_sim.json`, `trade_translation_G40`).

40 synthetic sessions, 30 replicates per cell. Forecasts are cross-fitted, so estimation error is included.
Spread is 1–2 ticks by year; fee $4.50. Stress = +1 tick on each fill and fee $5.50. Latency is not simulated
synthetically; it enters the real-data stress case.

| True partial ρ | 0 | 0.02 | 0.04 | 0.06 | 0.09 |
|---|---|---|---|---|---|
| Trades per session | 3.7 | 12.2 | 34.9 | 67.1 | 117.2 |
| **Base net pts / trade** | −0.58 | −0.36 | −0.05 | **+0.15** | **+0.28** |
| Base net pts / session (SD across replicates) | −2.1 (4.2) | −3.6 (4.2) | −1.7 (6.8) | +10.1 (7.9) | +32.5 (9.4) |
| Share of replicates with net/session > 0 | 0.27 | 0.17 | 0.33 | 0.83 | 1.00 |
| **Stress net pts / trade** | −1.13 | −0.91 | −0.60 | −0.40 | **−0.27** |

**What this shows:**
1. Predictive significance and trading value are far apart. ρ = 0.03 is reliably detectable (§8), yet its
   executable value is negative.
2. Under the preregistered rule, base execution breaks even only near ρ ≈ 0.05, and the +0.25 pt viability
   margin needs ρ ≈ 0.09.
3. **Even ρ = 0.09 loses money under stress execution.** Any F1-E pass therefore has to survive the real-data
   stress case (E2) before a strategy is considered.

These are model-based expectations under Gaussian-like assumptions, not market results.

---

## 7. F2 — sweeps and replenishment (req. 4)

Every quantity is computed from information available at its decision time. No fill ever uses a price from a state
superseded before the order's arrival.

**7.1 Seconds.** Second k = [T₀ + k, T₀ + k + 1) with T₀ = 09:30:00 ET.

**7.2 Sweep detection at the end of second k** (t = T₀ + k + 1; data with `ts_recv < t` only):
* Vᵇᵘʸₖ and Vˢᵉˡˡₖ = aggressor volume of T records in second k.
* Qₖ = the 99th percentile of one-sided aggressor volume per second over seconds [k − 1800, k), both sides pooled.
  It needs k ≥ 1800, so detection starts at 10:00:00.
* A **buy sweep** requires Vᵇᵘʸₖ ≥ Qₖ **and** ask(end of k) − ask(end of k − 1) ≥ 4 ticks, using prevailing
  asks. A sell sweep is symmetric on the bid. If both sides qualify, the second is skipped.
* The audit showed that ≥ 2-tick moves happen about 20 times per minute, which is why the definition is extreme by
  construction.

**7.3 Confirmation window (t, t_c], where t_c = t + 2 s.** Features at t_c use `ts_recv < t_c`:
* **RR** (replenishment ratio) = displayed size at best on the swept side at t_c ÷ displayed size at best on the
  same side in the pre-sweep state (end of second k − 1);
* **R2** = signed mid change over (t, t_c] ÷ displacement;
* displacement D in ticks; V/Q; spread(t_c); OFĨ₆₀(t_c); B1 at t_c.

**7.4 Decision and execution.**
* The decision is at t_c.
* Entry fills at t_c + L at the quote prevailing then.
* The target is the signed (by sweep direction; + = continuation) mid change y = mid(t_c + L + 60 s) −
  mid(t_c + L).
* Exit fills at t_c + 2L + 60 s.
* **No entry or target ever references a pre-sweep or intra-confirmation price.**
* **Refractory rule:** no new event is detected until t_c + 2L + 60 s.
* All §3.6 exclusions apply, and exit time ≤ 15:59:00.

**7.5 Tests.**
* **F2a:** mean of ỹ (vol-scaled, winsorised ±8) ≠ 0. Two-sided, session-clustered t(G − 1).
* **F2b-P:** partial slope of ỹ on standardised log RR in ỹ ~ B1 + OFĨ₆₀ + D + R2 + log RR. One-sided **negative**
  (more replenishment → less continuation, i.e. the absorption claim). CR1 session-clustered SE.
* Both enter the m = 39 ledger.

**7.6 Executable F2 rule (F2-E; gated behind F2a or F2b-P).**
* The cross-fitted forecast of the same model (5 session folds) × ŝ₆₀(t_c).
* Same cost threshold, fills, stress case and E1–E4 criteria as §6. E3 becomes ≥ 2 trades per session.

---

## 8. Power, dependence and null calibration (req. 2)

The simulation (`f1f2_power_sim.py`) is synthetic and calibrated without outcomes. It uses:
* 10-s steps over full RTH;
* volatility = year level (held-bar 1-min SD, 1.6–6.4 pts) × intraday U-shape × log-AR(1) clustering (half-life
  about 1 h, SD 0.4) × day-level dispersion (lognormal 0.25);
* Student-t(4) return innovations;
* OFI as AR(1) with φ = 0.05 (held-data 10-s OFI lag-1 autocorrelation = 0.001; sensitivity φ = 0.3);
* a contemporaneous price response to the **OFI innovation only** (κ = 0.5). This is an efficient-market null:
  persistent order flow alone creates no predictability. A first version that let returns load on the whole OFI
  produced spurious "null" predictability and was corrected before any use;
* spreads of 1 or 2 ticks with the held-window 2-tick share by year;
* session heterogeneity in the true slope: τ = 0 or 0.75.

The simulation runs the exact §4–§5 pipeline: overlapping 60-s targets on the 10-s grid, B1, CR1 clustering and
t(G − 1).

**Null calibration** (600 synthetic null replicates per cell):

| | G = 20, φ 0.05 | G = 20, φ 0.3 | G = 40, φ 0.05 | G = 40, φ 0.3 |
|---|---|---|---|---|
| Rejection at nominal 0.05 | 0.048 | 0.032 | 0.022 | 0.035 |
| Rejection at nominal 0.01 | 0.015 | 0.005 | 0.005 | 0.000 |
| Rejection at 0.00128 | 0.0017 | 0.0017 | 0 | 0 |
| SD of t | 1.07 | 1.06 | 1.02 | 1.05 |
| Design effect (deff) | 3.86 | 4.20 | 3.96 | 4.24 |
| Effective n per session (2,152 obs ÷ deff) | 558 | 513 | 543 | 508 |

The test is correctly sized or slightly conservative. The effective sample size is about 510–560 independent
observations per session, against 2,148 overlapping targets: the six-fold overlap is largely absorbed. Volatility
clustering and between-session variance enter through the clustered SE.

**Power at α = 0.00128, one-sided** (150 replicates per cell; τ = slope heterogeneity across sessions):

| True partial ρ | τ | G = 20 (Stage A) | G = 40 | G = 60 | G = 80 |
|---|---|---|---|---|---|
| 0.02 | 0 | 0.12 | 0.31 | 0.62 | 0.75 |
| 0.02 | 0.75 | 0.12 | 0.27 | 0.53 | 0.75 |
| **0.03 (ρ_det)** | 0 | 0.37 | 0.85 | 0.98 | 1.00 |
| **0.03 (ρ_det)** | 0.75 | 0.23 | 0.63 | **0.91** | 0.97 |
| 0.04 | 0 | 0.73 | 1.00 | 1.00 | 1.00 |
| 0.04 | 0.75 | 0.45 | 0.90 | 1.00 | 1.00 |
| 0.06 | 0 | 0.98 | 1.00 | 1.00 | 1.00 |
| 0.06 | 0.75 | 0.79 | 0.99 | 1.00 | 1.00 |

Calibration of the injected effect to the realised partial ρ is linear (b 0.01/0.02/0.03 → ρ 0.006/0.018/0.030).
**Exclusion power under the truth ρ = 0:** with SE(ρ) ≈ √(deff/n) ≈ 0.0068 (G = 40) or 0.0056 (G = 60), the 95%
upper bound is about 0.011–0.014. That is far below ρ_BE = 0.05, so a true null excludes the economically relevant
region with high confidence at G ≥ 40.

**F2 power** (`f2_power_sim.json`): This is a coarser event-level cluster simulation:
* post-sweep σ = 1.5 × unconditional;
* round-trip cost + 1 tick at sweep times;
* session random effect SD 0.3σ₆₀;
* α = 0.00128.

The F2a mean test is two-sided; F2b is one-sided.

| | G = 20 | G = 40 | G = 60 | G = 80 |
|---|---|---|---|---|
| F2a, effect = 1 × cost, 150 events/session | 0.07 | 0.43 | 0.77 | 0.92 |
| F2a, effect = 1 × cost, 50 / 300 events/session | 0.10 / 0.10 | 0.35 / 0.47 | 0.64 / 0.73 | 0.80 / 0.89 |
| F2b, quintile spread = 0.5 × cost, 150 events/session | 0.39 | 0.80 | 0.99 | 1.00 |
| F2b, quintile spread = 0.5 × cost, 50 events/session | 0.07 | 0.27 | 0.49 | 0.64 |

Null rejection is ≤ 0.007 in every cell.

F2a is the weakest endpoint. Between-session variation in post-sweep drift dominates, so it needs G ≥ 60–80 for
cost-sized effects. Stage A's measured event counts feed the same sample-size rule. For F2, "inconclusive" is
reported whenever the 95% CI still contains ± cost.

**Implication:**
* 40 sessions detect ρ ≥ 0.04 with ≥ 90% power, and ρ_det = 0.03 with 63–85% power.
* 60 sessions reach ≥ 91% at ρ_det even with heterogeneity, and give F2a about 0.64–0.77 power at cost-sized
  effects.
* 20 sessions (Stage A) have only 23–37% power at ρ_det and ≤ 0.10 for F2a. **Stage A is therefore not an
  efficacy stage** (§9).

---

## 9. Stage A = feasibility and measurement pilot (req. 8)

Stage A is block A: 20 sessions. It **makes no efficacy or futility decision.** It never computes F1-P, F2a, F2b-P
or any trading P&L, and its sessions are reused in the final analysis. As a blinded internal pilot, it does not
inflate α.

Stage A outputs:
1. **Integrity:**
   * files present and `ts_recv`-sorted;
   * flag counts (F_LAST, F_BAD_TS_RECV, F_MAYBE_BAD_BOOK, R actions);
   * gap counts;
   * single `instrument_id`;
   * share of unsigned trades;
   * valid-prediction coverage.
2. **Measurement validity (positive controls, known relations, not ledger hypotheses):**
   * **PC1:** the contemporaneous regression of Δmid over [t − 60, t) on OFĨ₆₀ must have slope > 0 and R² ≥ 0.20
     (Cont–Kukanov–Stoikov). This checks the sign convention and the construction.
   * **PC2:** QI at t must predict the direction of the **next** mid change (event time, no latency), with
     clustered logistic t > 5 (Gould & Bonart).

   If either fails, the measurement is invalid and Aurum stops and reports before Stage B.
3. **Blinded nuisance parameters** for the sample-size rule:
   * the autocorrelation functions of the B1 residual of ỹ and of the B1 residual of OFĨ₆₀, computed **separately**,
     never their cross-product;
   * deff̂ = 1 + 2 Σ_{ℓ=1}^{60} ρ_ỹ(ℓ)·ρ_o(ℓ);
   * the between-session SD of ŝ₆₀;
   * F2 event counts per session;
   * spread at decision times.
4. **Execution feasibility:** book validity at t + L and t + 2L + h; the spread distribution at decision times;
   fill coverage.

**Sample-size rule (fixed now).** N_total is the smallest N in {40, 60, 80} whose simulated power at ρ_det = 0.03
is ≥ 0.80. The simulation is re-run with Stage A's deff̂ and conservative heterogeneity τ = 0.75. With the current
synthetic deff ≈ 4, that rule gives **N = 60**. If deff̂ exceeds the synthetic value, N = 80. Blocks are purchased in
order: B1, then B2, then B3, each under its own approval and cap.

**Scope of any conclusion.**
* A final F1 null **closes only** the hypothesis "linear top-of-book OFI predicts 60-s NQ mid changes enough to
  pay for aggressive execution". It requires the 95% upper bound of ρ < ρ_BE = 0.05. A bound below ρ_det = 0.03
  additionally supports "no detectable 60-s OFI information". If the bound is ≥ 0.05, the result is reported as
  **inconclusive**.
* A null never closes:
  * passive or maker execution;
  * multi-level depth (`mbp-10`);
  * cross-asset OFI (ES → NQ);
  * non-linear models;
  * the E1 failed-auction-specific hypothesis.

  Each of these would need its own preregistration.
* The secondary decay curve is descriptive only.

---

## 10. Negative and positive controls (req. 6)

Each negative control keeps the temporal dependence and breaks only the alignment.

| Control | Construction | Preserves |
|---|---|---|
| **NC1 cross-session clock-aligned swap** | The predictor series of session s is replaced by that of a session π(s) from the same year (200 random derangements); the primary t is recomputed | The predictor's autocorrelation, intraday seasonality and volatility-timing pattern |
| **NC2 within-session circular shift** | The predictor series is shifted by U{30, …, 120} min within the session (200 draws) | Autocorrelation, persistence |
| **NC3 (F2)** | Event clock-times from π(s) applied to session s; RR swapped across sessions at matched times | Event clustering, time-of-day profile |
| **PC1, PC2** | §9 | Measurement validity |

The negative controls are sanity checks: their rejection rate at the primary level must not exceed nominal. If it
does, the primary result is flagged and not acted on. Inference remains the preregistered CR1 test.

---

## 11. Research history (req. 9)

* The ledger is preserved: 36 prior hypotheses (A, B, N1, V2, E1 A1/A2, EX1 × 10) + 3 new = 39.
* EX1 (`9961f71`, `75833b1`) and E1 (`9ba33f2`, Stage-1 results) are unchanged.
* E1 Stage 2 remains a separate owner decision. F1/F2 results do not change E1's frozen rules.

---

## 12. Stage A purchase manifest, fresh quote, cap (req. 10)

* **Manifest:** `STAGE_A_MANIFEST.csv`, 20 sessions, SHA-256 `2ab461fb9e2fdded0a12270068df8b55acb5d9803005a483eff539016802a2a2`.
  The sessions are 2017-06-06, 2017-10-06, 2017-08-18, 2018-01-04, 2018-08-21, 2018-05-16, 2018-04-09,
  2019-12-27, 2019-07-15, 2019-10-01, 2019-08-13, 2019-01-16, 2020-12-22, 2020-07-21, 2020-11-20, 2020-04-20,
  2021-06-24, 2021-09-29, 2021-10-25 and 2021-02-01. The window is 09:30–16:00 ET (13:30/14:30 → 20:00/21:00 UTC).
* **Fresh official quote** (2026-11-09 03:42 UTC, `get_cost` per window): **$5.90**, 3.52 GB. The largest single
  session is $0.55.
* **Projections** (same quote run):

  | Blocks | Cumulative quote |
  |---|---|
  | A + B1 (40 sessions) | $12.67 |
  | A + B1 + B2 (60) | $20.18 |
  | All four blocks (80) | $26.83 |

* **Recommended Stage A cap: $6.20** = quote + 5% headroom for interrupted-stream re-billing, hard-capped with
  cumulative worst-case accounting (E1 fetcher pattern).
* **Conditions before download:**
  1. the owner approves this specification and the $6.20 cap;
  2. the spec and analysis code are committed (freeze);
  3. a fresh re-quote of the exact manifest is ≤ $6.20;
  4. the owner confirms unexpired credit and that the monthly limit is ≥ prior usage + cap;
  5. an `APPROVAL.json` naming the manifest SHA-256, DEV-only.

**No data has been downloaded and no new market outcome has been computed.**

---

## 13. Freeze addendum — executable implementation (2026-11-09, before any F1/F2 download)

The specification above is frozen together with the following code. These details are fixed now and will not be
changed using Stage A outcomes.

**Code:**
* `f1f2.py`: book states, OFI, features, B1, targets, sweeps.
* `f1f2_final.py`: the primary statistics, cross-fitting, executable rule and negative controls.
  * It is **locked**: with `provenance="market"` it raises PermissionError unless an owner-approved
    `FINAL_UNLOCK.json` (scope `f1f2_full_study_primary_analysis`) exists.
  * That file does not exist.
* `stage_a.py`: measurement only. It does not import `f1f2_final`; it asserts that its output has no efficacy or
  P&L keys.
* `fetch_stage_a.py`: the gated, cap-safe fetch of the 20-session manifest.
* `test_f1f2.py`: 22 synthetic tests (book reconstruction, OFI, receive/exchange clocks, causal prefix invariance
  for F1 and F2, gaps/flags/truncation, roll rejection, PC1/PC2 and negative controls, session boundaries/DST,
  cross-fitting and the clustered SE, null size, execution fills/non-overlap/stress, the Stage A lock, the fetch
  gate and the sample-size rule).

**Fixed implementation details:**
* **Trade records** count for TSV and F2 volume whatever their flags. They are book states only if F_LAST is set.
* **PC2 sample:** QI in the state immediately after each mid change, predicting the direction of the next mid
  change. At most 20,000 evenly spaced observations per session.
* **Blinded design-effect estimator:** deff̂ = 1 + 2 Σ_{ℓ=1}^{60} ρ_ỹ(ℓ)·ρ_o(ℓ), using session-averaged
  autocorrelations of the B1 residuals of ỹ and OFĨ₆₀, computed separately. On synthetic null sessions it gives
  **4.05** (5 replicates: 4.03–4.07), consistent with the clustered deff of 3.9–4.2.
* **Sample-size rule:**
  1. Compute r = deff̂ / 4.05.
  2. F1 power at N = the frozen τ = 0.75, ρ = 0.03 power curve evaluated at N/r: {20: 0.23, 40: 0.63, 60: 0.91,
     80: 0.97}, linearly interpolated.
  3. F2b power = the frozen table, interpolated in the measured events per session (clamped to 50–300).
  4. N_total = the smallest of {40, 60, 80} with both powers ≥ 0.80; otherwise 80, flagged "not adequate".
* **Stage A PASS criteria (measurement feasibility), all required:**
  * ≥ 18 of 20 sessions decode with one instrument, `ts_recv`-sorted, and with records matching the official
    record count;
  * the median valid-prediction share is ≥ 0.80;
  * the unsigned trade-volume share is ≤ 1% in every session used;
  * PC1 passes (slope > 0, pooled R² ≥ 0.20);
  * PC2 passes (clustered t > 5);
  * the book is valid at entry and exit for ≥ 95% of grid points;
  * F2 averages ≥ 20 valid events per session.

  Otherwise FAIL, reported with the reasons.
