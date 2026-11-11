# M-R2 — First Predictive Intelligence Experiment: Preregistration

**Status: FROZEN, NOT RUN.** Written 2026-11-11 before any 2010–2016 market data was bought or seen. The code
(`mr2.py`, `run_mr2.py`), the synthetic tests (`test_mr2.py`) and the power study (`power_sim.py`) are committed with
this file. Spend so far: $0.

**Question.** Do Aurum's point-in-time market observations improve next-session NQ forecasts and decisions over
simple baselines?

---

## 1. Data requirements and verified price

| Item | Value |
|---|---|
| Dataset | Databento `GLBX.MDP3` (CME Globex) |
| Schema | `ohlcv-1h` (hourly bars) |
| Symbols | `NQ.FUT`, `stype_in=parent`: every NQ outright contract (calendar spreads are dropped by the code) |
| Window | 2010-06-06 → 2017-01-01 (end exclusive). The dataset starts 2010-06-06 |
| **Quoted cost** | **$0.739** (74,571 records, 4.2 MB), free metadata quote, 2026-11-11 |
| Recommended cap | **$1.00** |

Why this product:
* **Hourly, not daily.** Databento daily bars close at 00:00 UTC, not at the 16:00 ET decision time. Hourly bars
  align with 16:00 ET in both winter and summer time.
* **All contracts, not a continuous series.** The continuous `NQ.c.0` keeps the expiring contract until expiry, when
  its volume has already collapsed (measured in 2017–2021: under 30% of normal volume in the last week). With every
  contract the code chooses the front contract itself, point in time, and computes every return within one contract,
  so no roll gap enters any feature or outcome.

Alternatives quoted (not recommended):

| Product | Cost |
|---|---|
| `NQ.c.0` hourly (continuous, calendar roll) | $0.391 |
| `NQ.v.0` hourly (continuous, volume roll) | $0.393 |
| `NQ.FUT` 1-minute | $9.05 |
| `NQ.c.0` 1-minute | $7.45 |

**Credits.** Databento's free metadata endpoints do not report account credit. Before purchase, please confirm in
the Databento portal that promotional credit covers $1.00 and that the monthly limit prevents out-of-pocket charges,
as for the Stage A purchase.

**Free calendar data** (dates only, fetched before any outcome, `calendar_2010_2016.json`):
* FOMC scheduled meetings from federalreserve.gov;
* Employment Situation and CPI release dates from ALFRED first vintages.

## 2. Historical independence audit

| Check | Result |
|---|---|
| Market data held from before 2017-04 | **None.** Held: LSE NASDAQ-100 1-min 2017-04→2026-11; CME NQ 1-min 2017-04→2021-12; order-book samples 2017–2021 |
| Registry rows (59) that used 2010–2016 data | **None** |
| Code or documents that touched 2010–2016 prices | **None.** Documents name 2010–2016 only as the planned discovery period |
| Overlap with the protected periods | None. VAL is 2022–2023 and the holdout 2024–2026; the loader refuses anything from 2017 onward |
| Earlier M-R1 proposals (MR1-P4, P5) | Planned for 2010–2016 but **not tested here**. After this run the period is no longer unused for daily NQ forecasting; any later test on it is recorded as such |
| Designer knowledge | The designer, and any language model, knows the broad 2010–2016 history (a strong rising market; the 2011 and 2015–16 sell-offs). Mitigation: everything is frozen before the data is bought; no tuning; M0 captures the drift; results are reported by year and condition |

**Conclusion.** 2010–2016 NQ is genuinely unused by Aurum. It can be used **once** for this experiment.

## 3. Forecast timing and execution assumptions

All times are New York (America/New_York; DST handled by the time-zone database).

| Item | Definition |
|---|---|
| Trading day d | 18:00 ET on the previous calendar day → 17:00 ET on day d |
| Front contract on d | The outright with the most volume over day d−1, among contracts expiring more than 3 calendar days after d. Known before d starts |
| **Decision time** | **16:00:01 ET on d**, using bars that ended by 16:00 ET |
| Entry | Open of the 16:00–17:00 ET bar of the front contract on d |
| Exit | Open of the 16:00–17:00 ET bar of the **same contract** on the next decision day |
| No observation | The next decision day is more than 4 calendar days away (long holidays); a bar is missing; early-close days with no 15:00/16:00 bar |
| Target | y = 1 if the exit price is above the entry price; ties (equal prices) are not scored |
| Label known | 17:00 ET on the exit day. Training at any refit uses only labels known by then |

**Costs**, per round trip in NQ points:

| Case | Spread | Slippage | Commission | Total |
|---|---|---|---|---|
| Base | half-spread ½ tick per fill | 1 tick per fill | $4.50 | **0.975 points** (about 2.6 bp at NQ ≈ 3,800) |
| Stress | half-spread ½ tick per fill | 2 ticks per fill | $5.50 | **1.525 points** (about 4.0 bp) |

**Assumptions that hourly bars cannot validate** (they are stated in the report):
* no bid/ask quotes;
* entry at the first trade after 16:00 ET may be slightly optimistic;
* liquidity in 16:00–17:00 ET is thinner than in regular hours;
* one contract; no market impact.

## 4. Features (all known at the decision time)

Daily return R_d = log(close of the 15:00 ET bar on d ÷ close of the same contract's 15:00 ET bar on d−1).
Realised variance RV_d = sum of squared hourly log returns of the front contract during day d up to 16:00 ET.

| Feature | Definition | Models |
|---|---|---|
| r1, r5, r20 | Sum of the last 1, 5, 20 daily returns | M1–M3 |
| lrv20 | log of √(mean of the last 20 RV) | M1–M3 |
| vr5_20 | log of √(mean RV over 5 ÷ mean RV over 20) | M1–M3 |
| dd252 | Drawdown of the cumulative return index from its 252-day high | M2–M3 |
| r252 | Sum of the last 252 daily returns | M2–M3 |
| vpct | Percentile of the 20-day volatility within its own trailing history (up to 504 days, at least 126) | M2–M3 |
| event_next | 1 if a scheduled FOMC statement, Employment Situation or CPI release falls after the decision and on or before the exit day | M2–M3 |

**Conditions** are NQ's own, defined objectively. **No intraday-gold regime thresholds are used.**
* c_highvol = vpct above 2/3.
* c_downtrend = r252 below 0.

**Reporting labels:**
* vol_state: low / normal / high, from vpct terciles;
* trend_state: up / down, from the sign of r252;
* drawdown_state: at least 10% below the 252-day high, or not;
* event_next.

Missing values are labelled **unclassified** and reported.

## 5. Frozen candidate models

Every model is refitted on an expanding window every 21 trading days. The first forecast is made after 378 labelled
training days. All models are scored on **the same days**: those on which every M3 input exists (about 1,000–1,070
days, late 2012 → end of 2016).

| Model | Definition |
|---|---|
| **M0** unconditional | P(up) = Beta(1, 1) posterior mean of the training labels. This is the governed `aurum_core.probability` convention |
| **M1** price only | L2-penalised logistic regression on r1, r5, r20, lrv20, vr5_20 (standardised on the training window) |
| **M2** price + conditions | M1 features plus dd252, r252, vpct and event_next |
| **M3** context-dependent relevance | M2 features plus c_highvol and c_downtrend, plus each of the 8 continuous M2 features multiplied by each context indicator. The weight of every feature can therefore differ in high-volatility and down-trend conditions |

Penalties are fixed, not tuned:
* λ = 0.05 for main effects;
* λ = 0.20 for the 16 context interactions, so dynamic weights must earn their place.

No language model, no complex machine learning, no hyper-parameter search.

**Decision rule** (all models, with abstention): trade in the forecast direction only if the expected move beats
the cost:

> |2p − 1| × √(2/π) × σ̂ × price > round-trip cost

* σ̂ is the standard deviation of the last 20 daily returns.
* Otherwise abstain.
* One-day holds. Each day is a separate round trip.

## 6. Statistical power and the minimum economically useful improvement

**Minimum useful improvement.**
* The decision rule breaks even after base costs at about **1.5 percentage points** of directional accuracy above 50%;
  after stress costs, about **2.4 points**. This uses a daily move of about 1% (mean absolute move about 0.85%) at
  2.6 bp and 4.0 bp cost.
* In probability terms that is a Brier-score gain over M0 of about **0.00125** (Brier skill 0.5%), which is used as
  the minimum useful improvement.
* A model must also beat M0's own policy, which in a rising market holds long most days.

**Power** (`power_sim.py`; synthetic). The setting matches the design: 1,067 scored days, expanding refits, five
features of which one carries signal. The test is one-sided at the first Holm step (α = 0.05/3), with
Newey–West-adjusted standard errors. 300 repetitions per row.

| True edge: SD of P(up) around 0.5 | Best possible accuracy | Accuracy the fitted model reaches | Power |
|---|---|---|---|
| 0.02 | 51.6% | 50.7% | 0–1% |
| **0.035 (about the economic minimum)** | **52.8%** | **51.7–51.8%** | **1–2%** |
| 0.05 | 54.0% | 52.9% | 5–6% |
| 0.065 | 55.2% | 54.2% | 24–25% |
| 0.08 | 56.4% | 55.5% | 52–54% |
| 0.10 | 58.0% | 57.1–57.3% | 82–89% |

Persistence of the features (none or 0.9) barely changes this.

**What this means.**
* 2010–2016 can detect only a **large** edge, about 57–58% directional accuracy.
* It has almost no power at the economically marginal edge.
* So a STOP excludes large edges only. It **cannot** show that a small but profitable edge is absent, and the report
  will say so.
* Dependence: intervals use a stationary block bootstrap (mean block 10 days, 5,000 draws), and the effective number
  of independent observations is reported for every loss difference.
* Condition-level results rest on few independent episodes (for example, only a handful of separate high-volatility
  spells). They are **descriptive only**.

## 7. Evaluation (computed once)

**Primary contrasts**, on the Brier score, one-sided, block bootstrap, with Holm across the three:
* **H1** M1 beats M0;
* **H2** M2 beats M1;
* **H3** M3 beats M2. This is the test of dynamic relevance.

**Also reported:**
* log loss, directional accuracy, calibration (recalibration slope and intercept, ECE), Brier skill vs M0;
* Diebold–Mariano as a check;
* each model's decision policy: net points per day and per trade, trades, abstentions, hit rate, drawdown, by year,
  at base and stress cost, and its difference from M0's policy;
* results by year and by condition (vol_state, trend_state, drawdown_state, event_next), including unclassified;
* **secondary, descriptive only:** magnitude (correlation of σ̂ with |r|), volatility (QLIKE of σ̂ vs an expanding
  standard deviation), and downside (coverage of a 5% normal quantile).

**Records.** Every prediction is written to a hash-chained, append-only log stamped at its decision time, before any
evaluation record. The M-R1 ledger is reused.

## 8. GO / STOP criteria (frozen)

| Verdict | Rule |
|---|---|
| **GO to confirmation** | A primary contrast passes at Holm p < 0.05, **and** that model's Brier gain over M0 is at least 0.00125, **and** its recalibration slope is between 0.5 and 1.5, **and** its decision policy beats M0's after **stress** costs (point estimate above 0) and is positive in at least 3 of the 4–5 years. For M2, the gain over M0 must also be positive. For M3, it must also beat M2 in at least 3 years |
| **INCONCLUSIVE** | A primary contrast passes, but the economic, calibration or year tests fail. No confirmation spend |
| **STOP** | No primary contrast passes |

* Dynamic relevance (M3) counts as useful only if H3 passes and M3 meets the GO conditions.
* **GO means only:** rerun the same frozen model unchanged on development data 2017–2021, then, with separate
  approval, once on VAL 2022–2023. Never the holdout.
* **STOP means:** preserve the negative result, record it in the registry and the knowledge base, and do not try
  variants on 2010–2016.

**Multiplicity ledger.** +3 primaries (MR2-H1, H2, H3); the ledger goes from 43 to 46 tested entries. GO uses the
within-study Holm test, because this is a discovery stage that still needs independent confirmation. The ledger-wide
adjusted p-values are reported for information.

## 9. Pre-run integrity checks done

* `test_mr2.py` — 12 synthetic tests pass:
  * contract expiry and the spread filter;
  * New York time and DST;
  * the front contract chosen from the previous day only;
  * no return spans two contracts;
  * the exit uses the same contract and is known only at the exit;
  * features are causal (changing later prices changes no earlier feature);
  * walk-forward never trains on unknown labels;
  * the frozen model specification;
  * the decision rule abstains below cost;
  * the statistics helpers;
  * the real run refuses without purchased data;
  * **a planted momentum edge is detected end to end.**
* A no-edge synthetic market run end to end (`out_synth/`) gives **STOP**, as it should.
* The power study above.
