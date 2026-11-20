# OIMSI-E1: First Contact with an IV Wall — Reversal vs Continuation (DESIGN-ONLY PROPOSAL)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner review item 3: "Prepare a separate design-only proposal … Keep this independent from E0 … Do not access additional data or execute the experiment" |
| Status | **PROPOSAL. Not preregistered, not frozen, not authorised.** No data accessed; no purchase; nothing run |
| Independence from E0 | E1 uses **CME NQ / ES options on the same underlying futures** (no QQQ proxy), a different issue time and a different question. The 107 E0 dates are **excluded** from every E1 sample, because their walls and paths were viewed in E0. E0's containment figures are used only as a disclosed feasibility input (expected touch frequency), never to choose a parameter |
| Creator's claim under test (owner AR-10) | "The proposed trading method takes reversals around these boundaries." Treated as a claim requiring investigation, not a fact |

## 1. IV-wall calculation (exact; frozen at preregistration)

| Element | Definition |
|---|---|
| Underlying | Front NQ (or ES) future under the frozen calendar-front roll rule (`research/joint/jdata.py`). Roll windows excluded (`research/forecasting/mmf_data.py` `roll_window`) |
| Option set | CME options on that future, including weeklies, expiring at or after today's 16:00 ET settlement. **Expiry used: the nearest expiry whose last trading time is ≥ 16:00 ET today** |
| Issue time | **09:45 ET** (after the opening auction noise; one fixed time; no recalculation in the primary) |
| Quotes | Two-sided BBO with `ts_recv` ≤ 09:45:00 ET. For each strike, the last quote in 09:40–09:45. A strike counts only if two-sided and with a spread ≤ 25% of mid |
| Forward | Put–call parity on the three most liquid strikes nearest the money (median) |
| Total implied variance to expiry, v_E | **Model-free (VIX-style) strip** over strikes within ±10% of the forward. At least 5 OTM strikes per side, otherwise the date is NOT_ASSESSABLE |
| Variance for the window (09:45 → 16:00) | If the expiry is today: v_W = v_E. Otherwise v_W = v_E × s, where s = the as-of share of an expiry-horizon's variance that falls in 09:45–16:00 today. s is estimated from the trailing 60 eligible sessions' realised intraday and overnight variance profile, using only data before today |
| Walls | U = F·exp(+k √v_W), L = F·exp(−k √v_W). **Primary k = 1** (the "expected move" convention). Secondary k = 1.645 (predeclared, not tuned) |
| Secondary scale (creator's HV blend) | σ_blend² = ½ v_W + ½ v_HV, where v_HV = the as-of realised 09:45–16:00 variance averaged over the trailing 20 sessions |
| Labels | Forward and IV: PROXY. Walls: PROXY. Touches: OBSERVED events of PROXY levels |

## 2. First-contact definition

| Element | Definition |
|---|---|
| Bars | 1-minute futures bars, RTH; a bar's information is available at its end + 1 s |
| Search window | Bars starting 09:46 … 15:29 (a contact needs at least 30 minutes of horizon) |
| First contact | The first bar with high ≥ U **or** low ≤ L. **One event per session: the first side touched.** If one bar touches both walls, the event is AMBIGUOUS and excluded (counted) |
| Contact time τ | End of the contact bar |
| Reference price P_ref | The **open of the bar after τ** (causal; no use of the contact bar's close for entry) |
| EM | Expected-move unit: EM = U − F for an upper contact, F − L for a lower contact (log-symmetric, so nearly equal) |

## 3. Outcomes (fade direction = back toward F)

| Outcome | Definition |
|---|---|
| Horizon H | **60 minutes after τ**, or 15:59, whichever is earlier (frozen) |
| Reversal | The price reaches P_ref − R (upper contact; + R for lower) **before** P_ref + R, within H, with R = **0.25 EM** (first passage on 1-minute highs / lows; if both are hit in one bar, the outcome is AMBIGUOUS_BAR and resolved pessimistically as continuation in the cost analysis, reported separately) |
| Continuation | The opposite barrier first |
| Neither | Censored at H. The terminal return over H is reported |
| MFE | Maximum excursion in the fade direction from P_ref over H, in EM units |
| MAE | Maximum excursion against the fade direction from P_ref over H, in EM units |
| Time to resolution | Minutes from τ to the first barrier (censored at H) |
| False reversal | A reversal followed, within the remaining horizon, by a close beyond the wall by ≥ R |

## 4. Null, controls and primary test

* **Martingale benchmark.** With symmetric barriers at ±R and no drift, P(reversal) = 0.5 for a continuous
  martingale. Discreteness and microstructure can move this, so the **primary comparison is against matched
  placebos**, not against 0.5.
* **Placebo P1 (primary control).** Levels at the **same σ-distance using non-option volatility**: frozen MMF / HAR
  09:45–16:00 forecasts (`research/forecasting`), or the as-of v_HV above. Same first-contact, outcome and horizon
  rules.
* **Placebo P2.** Time-shifted contacts: the same wall distance applied to a randomly drawn eligible session (seeded).
* **Primary test (one; Holm with the other primaries of family MECH-OPT).**
  * Statistic: the difference in reversal probability, IV wall minus P1, pooled over NQ and ES with instrument fixed
    effects.
  * Inference: a paired / matched-session conditional logit; week-block bootstrap (B = 10,000; seed fixed at
    preregistration).
  * Two-sided: reversal **or** continuation excess are both reportable. **No direction is assumed.**
* **Incremental value (secondary).** An out-of-sample (expanding-window) log-score comparison of a reversal model with
  baseline covariates, against the same model plus an IV-wall indicator. Baseline covariates: distance in σ, time of
  day, as-of realised volatility, overnight gap, session trend at τ, session-level state.

## 5. Market-state conditioning (descriptive unless preregistered)

**Strata:**
* session-level states from `research/market_intelligence/mr1/conditions.py` (vol_state as-of tercile, long_trend,
  governed regime);
* time of contact (09:46–11:00 / 11:00–14:00 / 14:00–15:29);
* expiry day vs not;
* FOMC / CPI days;
* side (upper / lower).

**Rules:**
* SUI-2 intraday states are **not** used until decisions B1–B4.
* Cells with fewer than 100 events are NOT_ASSESSABLE.
* Strata never select a variant.

## 6. Transaction-cost treatment (secondary; no profitability claim)

* **Fade simulation:**
  * entry at P_ref ± (1 tick + half the typical spread);
  * exit at the first barrier or at the H close, with the same cost;
  * fees NQ / ES $4.50 RT (research/two_model conventions);
  * stress: +1 tick per side.
* AMBIGUOUS_BAR outcomes are resolved against the trade.
* **Reported:** gross and net expectancy in EM units and USD per contract, with bootstrap intervals. **A positive net
  figure is not permission to trade (GR-22).**

## 7. Sample requirements

* **Events.** With E0's descriptive touch rate as a rough guide (~45–50% of days touch a ±1σ wall), each instrument
  gives about 110–120 first contacts per year. **E0 is a different instrument and window, so this is an estimate.**
* **Power** (two-sided α = 0.05, power 0.8):

  | Effect | Events per arm | Approximate years |
  |---|---|---|
  | 5 percentage points (0.50 → 0.55) | ≈ 1,560 | ≈ 7 instrument-years per arm; NQ + ES pooled ≈ 6–7 calendar years |
  | 10 points | ≈ 390 | ≈ 2 calendar years pooled |

  NQ and ES contacts are highly correlated on the same day, so the effective pooled n is **below** the sum. The
  preregistration must use a session-clustered power calculation.
* **Minimum to run:** 1,000 primary events after exclusions, otherwise INCONCLUSIVE.

## 8. Out-of-sample requirements

| Stage | Data | Role |
|---|---|---|
| Development / exploratory | 2013–2021 CME NQ / ES options and futures, excluding the E0 dates and 2022+ | **EXPLORATORY.** NQ futures outcomes 2010–2021 are already explored, and ES CME outcomes have not been studied, but ES on LSE 2017–21 was used (XI-PSP). No confirmation claim |
| Confirmation | **Forward-independent only** (GR-31 / GR-32 draft) | The frozen definition runs on a preregistered forward window of ≥ 250 sessions per instrument, with anchored records. 2022+ history is protected and never used |

The forward stage needs a live options and futures feed, hosting, anchoring authorisation, and, if any record is a
prediction, GMI-3. **None is authorised.**

## 9. Data needs and cost (not purchased; quotes from `research/oimsi/quotes/`)

| Need | Source | Note |
|---|---|---|
| Option definitions 2013–2021 (to select near-money strikes) | Databento GLBX `definition` | Quoted: NQ $26.08, ES $53.25 |
| 09:40–09:45 near-money quotes per day | GLBX `bbo-1m` for the selected instruments only | Not quotable before the definitions exist. Expected small (a single 5-minute snapshot per day; compare Stage 0's QQQ snapshot cost of $0.0229 for 169 days) |
| NQ 1-min futures | Held (2010–2021) | Explored |
| ES 1-min futures (CME) | GLBX `ohlcv-1m` (not held) | Purchase. LSE ES is barred by the standing constraint |

## 10. Anti-tuning and explicit non-goals

* Every element in §1–§4 is fixed at preregistration before any option or outcome data are read. One run.
* No grid over k, R, H, the issue time, the expiry or the strikes. Secondary variants are listed and cannot be
  promoted.
* **Not a trading rule. No NQ / ES predictive-value claim from the exploratory stage.** No dealer-exposure
  component (that is H2 / H3, separate).
