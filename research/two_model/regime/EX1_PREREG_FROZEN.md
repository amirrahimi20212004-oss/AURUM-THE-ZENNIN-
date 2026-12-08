# EX1 Preregistration — FROZEN (2026-11-09, before any EX1 outcome)

Supersedes `PREREG_DRAFT_EX1.md` by applying the owner's ten required corrections. The implementation
(`regime/ex1.py`, `regime/test_ex1.py`) is committed with this file. **EX1 is exploratory.** Its only possible
consequence is a recommendation to buy the 2022–2023 confirmation bars ($2.56) for **one** preregistered
confirmation of **one** frozen survivor. No result from EX1 is evidence of an edge.

## 1. Data, calendar, timing (correction 1)

* CME `GLBX.MDP3` `ohlcv-1m` `NQ.c.0`, DEV 2017-04-02 → 2021-12-31 (held). Bars are converted from UTC to
  America/New_York with DST-aware conversion (`zoneinfo` / pandas `tz_convert`). RTH = the 09:30–15:59 ET 1m grid (390 bars).
* Calendar:
  * Exchange holidays have no session.
  * Early-close days (< 380 RTH bars, e.g. the day after Thanksgiving, Christmas Eve) are excluded.
  * Roll window (roll − 1 … roll + 8 calendar days around the second-Thursday roll date), cross-contract prior day,
    and Databento-degraded days are excluded (frozen in E1).
  * Scheduled macro-event days (FOMC/CPI) are **not** excluded: no event calendar is in the repository (stated
    limitation).
* Executable timing: a signal at the close of bar j is entered at the **open of bar j+1** with 1 tick adverse slippage.
  The prior-session close is the close of the 15:59 bar (= 16:00 ET).

| Strategy | Economic rationale | Decision | Entry | Exit |
|---|---|---|---|---|
| S1 ORB continuation | Information arrival at the open; a break of the opening range starts directional order flow (volatility clustering) | closes of bars 10:00–13:59 (index 30–269) | next bar open | stop at OR midpoint (stop-market); else open of 15:55 bar |
| S2 Intraday momentum | Gao, Han, Li & Zhou (2018, JFE): the first half-hour return (prior 16:00 close → 10:00) predicts the last half-hour; Baltussen et al. (2021): hedging-demand channel, stronger in high volatility | 10:00 (close of 09:59 bar) | open of 15:30 bar (index 360) | open of 15:59 bar (index 389; ≈ market-on-close), no stop |
| S3 VWAP reversion | Liquidity provision around the session's volume-weighted fair value; inventory mean reversion inside balanced auctions | closes of bars 11:00–14:59 (index 90–329) | next bar open | target = VWAP as of the prior bar's close (limit, through-fill by 1 tick); stop entry ± 0.25 RNG; else 15:55 open. ≤ 2 trades/day, one at a time |
| S4 Gap fade | Overnight gaps partly reverse as liquidity returns at the cash open | 09:31 (close of the 09:30 bar) | open of the 09:31 bar (index 1) | target = prior 16:00 close (through-fill); stop entry ∓ 0.5·\|gap\|; else open of the 12:00 bar (index 150) |

RNG = prior-20-session median RTH range (lagged; known at the open). Eligibility:
* S2: sign(C₀₉:₅₉ − prior close) ≠ 0.
* S4: \|gap\| ≥ 0.25 RNG.

## 2. Fixed cost model (corrections 2, 3)

* Commission $4.50 per NQ round trip = 0.225 pt.
* 1 tick (0.25) adverse on entry; 1 tick on stop-market and time exits; +1 tick if the exit bar's range ≥ 3× the
  median of the prior 20 one-minute ranges.
* Gap-through stops fill at the bar open; limits fill only on a 1-tick trade-through.
* Pessimistic intrabar ordering: stop before target in the same bar.
* **Risk unit R:**
  * S1: \|entry − OR mid\|;
  * S3: 0.25 RNG;
  * S4: 0.5·\|gap\|;
  * S2: entry price × rv20 × √30 (one expected σ over the 30-minute hold).
* **Minimum economically meaningful effect (fixed, both required): net ≥ +2.0 NQ points per trade AND net ≥ +0.05 R
  per trade.** This is absolute net expectancy after the cost model, never "better than a baseline".

## 3. Validation design (corrections 4, 8)

* **Outer folds (expanding, annual):**
  * Fold 1: train 2017-04 → 2018-12, test 2019.
  * Fold 2: train → 2019-12, test 2020.
  * Fold 3: train → 2020-12, test 2021.
* 1-session embargo: the last training session is dropped. OOS = 2019 ∪ 2020 ∪ 2021.
* **Inner validation (nested, training data only):** within each outer training set, the inner train is all years
  except the last, and the inner validation is the last training year. Hyperparameters (ridge λ ∈ {1, 10, 100, 1000},
  abstention multiplier k ∈ {0, 0.5, 1}) maximise inner-validation total R. Then the model is refit on the full outer
  training set.
* Every tercile threshold, scaler (standardisation), ridge fit, strategy-selection rule and abstention threshold is
  computed from training data only. Test days are classified with training thresholds.
* 2022–2023 (VAL) is reserved for one confirmation of a frozen EX1 survivor. 2024–2026 (holdout) stays locked.

## 4. Candidates

* **U1–U4:** S1–S4 unconditional.
* **H1–H4** (one prespecified condition per strategy):
  * H1 = S2 on rv20 ≥ training 2/3-quantile;
  * H2 = S1 on or_width ≤ training 1/3-quantile;
  * H3 = S3 on 0 ≤ open_vs_va ≤ 1;
  * H4 = S4 on rv20 ≤ training 2/3-quantile.
* **P-CELL, P-RIDGE: portfolio-level adaptive policies (correction 5).** One NQ contract maximum at any time.
  1. **09:31 sub-decision:** take S4 or not (open-time features only).
  2. **10:00 decision:** choose one of S1/S2/S3 or no trade.
  3. **Overlap rule:** if S4 is open, S1 and S3 signals are evaluated only after S4's exit bar (no overlapping
     positions); S2 (15:30) never overlaps S4 (exit ≤ 12:00).
  4. **Switching and costs:** every trade pays the full cost model, and there is no netting across strategies.
     No-trade is always available.

  The two policies differ only in the model:
  * P-CELL: training mean and SE of day-R per (strategy, rv20 tercile). Choose argmax(mean − k·SE) if it exceeds
    0.05 R, else abstain.
  * P-RIDGE: per strategy, ridge regression of day-R on the standardised decision-time features. S4 uses the 8
    open-time features; S1–S3 use all 12 numeric features. Choose argmax(pred − k·σ_pred) if it exceeds 0.05 R,
    else abstain.

## 5. Baselines and placebos (correction 7: temporal structure preserved)

* **No-trade:** 0.
* **Best-in-training:** the unconditional strategy with the highest training mean R, traded every test day.
* **Feature-shift placebo** (conditionals and policies):
  * The whole pipeline is re-run with the feature/regime series circularly shifted against the outcome series by a
    random offset of 60–(N−60) sessions (200 offsets).
  * This preserves each series' autocorrelation and regime persistence, and breaks only their alignment.
* **Action-shift placebo** (policies):
  * The policy's own OOS action sequence is circularly shifted within each test year (200 offsets), with each shifted
    action re-evaluated on the day it lands on.
  * This preserves trade frequency, strategy mix and switching persistence.
* **p_placebo** = (1 + #{placebo OOS mean ≥ observed}) / 201.

## 6. Inference and multiple testing (correction 6)

* Day-block bootstrap over OOS sessions (B = 10,000, seed 11) of the mean daily net points. The one-sided p is for
  mean > 0. 95% percentile CIs are reported for per-trade and per-day means.
* **Research-history multiplicity:** Holm at familywise α = 0.05 over **all outcome hypotheses Aurum has tested**:
  * 26 prior: A1–A4, B-A/B-B/B-Bt/B-E/B-F, N1 × 9, V2 × 6, E1 A1/A2 interim, using their recorded p-values;
  * plus the 10 EX1 candidates.

  m = 36.

## 7. Pass rule (all required) and decision

A candidate passes only if all of the following hold:
1. OOS net mean **≥ +2.0 pts and ≥ +0.05 R per trade**.
2. **Positive** OOS net mean in **≥ 2 of 3** test years.
3. **Holm-adjusted p < 0.05** over the 36-hypothesis research history.
4. For conditionals and policies, **feature-shift p_placebo < 0.05**; for policies also **action-shift
   p_placebo < 0.05**.

* **PROCEED** (recommend the $2.56 VAL purchase) only if at least one candidate passes. If several pass, the one with
  the smallest Holm-adjusted p is the single survivor (tie → higher OOS R).
* **STOP** otherwise.

No parameter, rule, threshold or candidate is changed after EX1 outcomes are seen. E1 is a separate experiment:
BV2-VA is excluded, and E1 Stage-1 findings are not used to select EX1 strategies (correction 9). No purchase; no
validation or holdout outcome access (correction 10).

## 8. Implementation details fixed at freeze (before any EX1 outcome; `ex1.py`)

These close every remaining degree of freedom. They were written before any EX1 P&L was computed. Pre-freeze checks
used only calendar counts and random synthetic outcomes.

* **Sample:** tradeable DEV sessions (≥ 380 RTH bars, outside the roll window, same-contract prior day, not degraded)
  are kept only if two further conditions hold:
  * the immediately preceding exchange RTH date in the raw data is the previous full session, so the prior 16:00
    close exists. This excludes the day after an early close, a short session or a CME-open equity holiday;
  * RNG and rv20 are known.

  Counts (structure only): 1,207 raw RTH dates, 44 short/early-close dropped, 992 tradeable, 24 dropped for an
  incomplete prior session. **Sample = 968** (2017: 147, 2018: 207, 2019: 204, 2020: 201, 2021: 209). Fold train sizes
  after the embargo are 353 / 557 / 758. DST check: the first RTH bar is 14:30 UTC in January and 13:30 UTC in July,
  both 09:30 ET.
* **Limit orders:**
  * A limit already traded through (≥ 1 tick) at a bar's open fills at that open. This mirrors gap-through stops and
    covers a gap or VWAP target crossed before entry.
  * Otherwise a limit fills at its price on a 1-tick trade-through.
  * The S3 target resting during bar j is VWAP as of the close of bar j−1.
* **S1 R floor:** R = max(|entry − OR mid|, 1 tick), a numerical guard only.
* **S3 sequencing:** after an exit in bar x, the next signal may form at the close of bar x (flat by then). There are
  at most 2 trades, and signal closes are limited to bars 90–329.
* **Day-R:** the sum over the day's trades of net pts / R. A strategy with no signal on a day contributes 0.
* **Policy training rows:**
  * S2 and S4 models use eligible days only, because eligibility is known at decision time.
  * S1 and S3 models use all training days, with no-signal days counted as 0 R, and their standalone (not post-S4)
    outcomes.
* **P-CELL cells:** a cell with fewer than 2 training days is unusable.
* **P-RIDGE model:**
  * standardisation uses the training-row mean and SD; a NaN after standardisation is set to 0 (the training mean);
  * the intercept is unpenalised;
  * σ_pred = √(s²/n + xᵀ A⁻¹XᵀX A⁻¹ x), where A = XᵀX + λI and s² = RSS/(n − p − 1).
* **Inner validation:**
  * the inner train also drops its last session (embargo);
  * total R = the sum of executed day-R over the inner-validation year;
  * ties go to the first grid point (λ ascending, then k ascending).
* **Best-in-training:** the unconditional strategy with the highest training net R per trade, chosen per fold.
* **Bootstrap:** day-block resampling of all OOS sessions, with no-trade days counted as 0. The one-sided p for mean
  daily net points > 0 is null-recentred: p = (1 + #{m*_b − m̂ ≥ m̂}) / (B + 1). Per-trade means are ratio-of-sums.
* **Placebo statistic:** OOS net points per trade. A placebo run with zero trades counts as 0.
  * Feature-shift placebo: F_shift[i] = F[(i − offset) mod N] over the 968-session sample, offset ~ U{60, …, N−60},
    seed 12. Outcomes and eligibility (gap ≥ 0.25 RNG, momentum sign ≠ 0) stay aligned with the true days. The whole
    pipeline is re-run, including thresholds, fits and inner selection.
  * Action-shift placebo: within each test year, the 09:31 S4 action sequence is rolled among S4-eligible days, and
    the 10:00 action sequence is rolled over all days. Offsets are independent and ~ U{1, …, n−1}. Any shifted S2
    action that lands on an ineligible day is a no-trade.
* **Year stability:** net **points** per trade > 0 with ≥ 1 trade in the year.
* **Prior p-values (26):** the DEV `p_ctrl` of A1–A4, B-A, B-B, B-Bt, B-E, B-F, their N1 versions and the 6 V2 tests
  (`results/*.json`), plus E1 A1/A2 one-sided p = Φ(−z) from `e1/stage1_results.json`.
