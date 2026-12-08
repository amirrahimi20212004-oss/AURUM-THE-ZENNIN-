# Aurum Academic Research Engine — Reproduction and Validation Protocol (2026-11-11)

**Status: DESIGN ONLY.** This applies to every claim classified reproducible. It reuses Aurum's existing engines,
preregistration practice and multiplicity ledger.

## 1. From text to executable rules
1. Write deterministic rules from the extraction record. Each line of code cites the extraction field it implements.
2. Write **specification tests** that check the code against the paper's own statements:
   * timing (an input is used only after its stated availability);
   * the signal on hand-built cases;
   * entry and exit times;
   * sizing;
   * the sign convention.
3. Write **leakage tests** reused from Aurum's suites:
   * prefix invariance;
   * future perturbation;
   * a fill only after the information cutoff;
   * no return spanning a contract roll.
4. Run a **synthetic no-edge test**: on a market with no edge by construction, gross expectancy must be zero within
   sampling error. This catches look-ahead in the simulator.
5. Run a **planted-edge test**: the pipeline must find an edge deliberately inserted in synthetic data.

## 2. Point-in-time reconstruction
* Every input is loaded through the M-R1 bitemporal store or an equivalent causal grid, with its availability time.
* Macro data use first-release vintages (ALFRED). Calendars use schedules known in advance; disrupted schedules are
  flagged uncertain, as in M-R2.
* Contract data use point-in-time front-contract selection and same-contract returns, as in M-R2 v1.1.

## 3. Execution realism (defaults; per-paper overrides only where the paper's market requires them)

| Item | Default |
|---|---|
| Commission | $4.50 per round trip per NQ contract (stress $6.00); other markets use their own exchange fee schedules |
| Spread and slippage | 1 tick per fill at liquid times; 2 ticks stress; more for thin sessions (e.g. after the 16:15 halt) |
| Fills | Only after the information cutoff, only in open sessions; stop checked before target within a bar |
| Financing | Futures: none beyond margin. Cash-equity and ETF replications: financing at the risk-free rate plus a spread, and borrow costs for shorts |
| Rolls | Point-in-time front contract; never hold into expiry week |
| Capacity | Share of traded volume in the entry interval; flag above 1% |
| Prop-firm compatibility | Overnight holding, news rules, trailing drawdown. Only *verified* rules are used; unverified ones are reported as unknown |

Every departure from the paper's own cost or execution assumptions is a recorded deviation, and the paper's
assumption is also run as a sensitivity.

## 4. Stages of evidence (each needs its own preregistration)

| Stage | Data | Purpose | Counts as independent validation? |
|---|---|---|---|
| **R0 Original-period replication** | The paper's own market and period, if obtainable | Did we implement it correctly? Do we get the published numbers within tolerance? | **No.** It tests implementation only |
| **R1 Development** | Aurum's explored 2017–2021 NQ (or other held data) | Does the effect appear in data Aurum holds? | **No.** The data is explored, and related hypotheses may already have used it |
| **R2 Post-publication** | Data after the paper's first public date that the paper did not use | Did the effect survive publication? | **Only if** Aurum has not used that period for a related mechanism. Otherwise development evidence |
| **R3 Independent validation** | A period and/or market that neither the paper nor any Aurum test of the same mechanism family has touched | The claim's real test | **Yes** |

Rules for R3:
* **A later period is not presumed clean.** It must be checked against the ledger, which records which periods every
  test used, and against other papers in the same family that used it.
* **Protected data has a budget.** VAL (2022–2023) is used at most once per *batch* of frozen strategies, with Holm
  across the batch. The holdout (2024–2026) is opened only for a final frozen candidate, by explicit owner unlock.
  This preserves the standing programme rule.
* **Cross-market transfer** (e.g. intraday momentum from the S&P 500 to NQ) is R3 only when the mechanism plausibly
  applies to the new market. That argument is written into the preregistration before data access.

## 5. Tolerances for R0 (did we reproduce the paper?)

| Result | Criterion |
|---|---|
| **Reproduced** | Same sign, effect size within ±30% of the published estimate (or inside the paper's 95% interval), on the same data and period |
| **Partially reproduced** | Same sign, but outside the tolerance |
| **Not reproduced** | Opposite sign, or not significant where the paper reports significance |

A failed R0 triggers the failure investigation (§10) **before** any later stage.

## 6. Performance and robustness measures
* **Forecast:** Brier score or log score, calibration, R² against baselines.
* **Trading:** net expectancy per trade and per day after base and stress costs; win rate; payoff ratio; maximum
  drawdown; worst day and week; tail loss (5% and 1% expected shortfall); turnover.
* **Stability:**
  * by year;
  * by condition (volatility, trend, drawdown, event days), using NQ's own definitions and never unvalidated
    thresholds from other instruments;
  * with unclassified periods reported.
* **Cost sensitivity:** +1, +2 and +3 ticks per fill; the break-even cost.
* **Parameter stability:** only the paper's own reported variants, plus at most **3 prespecified neighbours per
  parameter**. These are reported as a surface, never searched for a maximum.
* **Liquidity and capacity:** as in §3.

## 7. Statistics
* Block bootstrap (stationary, mean block 10 days, or the strategy's holding period if longer) for every interval.
* Effective sample size is reported for every estimate.
* Clustering by week when signals overlap.
* Overlapping signals are de-duplicated by rule before testing.

## 8. Multiple testing across the whole programme
* **Ledger.** Every R1–R3 test is a row in `EXPERIMENT_REGISTRY.csv` with its mechanism family, market, period and
  data version.
* **Family accounting.** Related papers and variants share a mechanism family. Within a family, Holm applies across
  every test ever run on overlapping data.
* **Programme-level control.** An R3 claim needs:
  * Holm across its validation batch, **and**
  * a t-statistic of at least 3.0, the threshold Harvey, Liu & Zhu (2016, doi:10.1093/rfs/hhv059) argue for a
    heavily mined literature, **and**
  * a deflated Sharpe ratio above 0.95 (Bailey & López de Prado 2014, doi:10.3905/jpm.2014.40.5.094), using the
    programme's cumulative number of trials in the family.
* **Publication-decay prior.** McLean & Pontiff (2016, doi:10.1111/jofi.12365) is cited as the prior: expect
  out-of-sample effects well below published ones. Validation thresholds are set for the decayed size, not the
  published size.
* **No grid search on explored data.**

## 9. Strategy selection and meta-strategies
* A selector (which strategy, when) is a separate hypothesis.
* It is tested against:
  * no trade;
  * an equal-weight mix of the candidate strategies;
  * each strategy unconditionally.
* It uses walk-forward selection with no access to future performance, on data none of its components was validated
  on.
* The fact that individually profitable strategies exist is never taken as evidence that switching between them
  adds value.

## 10. Research-failure investigation (when R0–R3 fail)

| Question | Mechanical test |
|---|---|
| Cost sensitivity? | Gross versus net; the break-even cost compared with realistic costs |
| Look-ahead in the original? | Re-run with strict availability timing; compare with the paper's timing |
| Post-publication decay? | Effect before versus after the first public date (same market) |
| Market-specific? | Effect in the paper's market versus the transfer market |
| Regime change? | Effect by condition and year; the conditions the original sample covered versus ours |
| Implementation error? | Specification tests, R0 tolerance, an independent re-implementation of key steps |
| Statistically fragile? | The original t-statistic against the 3.0 threshold; specifications tried; differences across versions |
| Missing information? | Fields that were `ASSUMED` or `MISSING`; sensitivity to each assumption |

**Outcome:**
* a diagnosis record, and possibly one **registered** falsifiable hypothesis for *new* data;
* never a parameter change on the failed data;
* the negative result enters the knowledge base, scoped, with a review date (the ONZ format).

## 11. Registry outcome
Each claim ends in a strategy-registry entry with:
* its evidence state;
* markets and horizons tested;
* conditions where it worked or failed;
* costs and risk;
* evidence strength;
* code, model and data versions;
* ledger rows.

The Dynamic Relevance Engine can see the entry only from its `learned_at` time, and only in scope.
