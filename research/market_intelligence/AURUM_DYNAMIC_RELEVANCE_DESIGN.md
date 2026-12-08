# Aurum Dynamic Relevance Engine — Design (2026-11-09)

**Status: DESIGN ONLY.**

**The question it answers:** *for this market and horizon, at this moment, which information blocks are adding
predictive value, and how sure are we?*

**Relevance is a statistical quantity learned from past data available at the time. It is never an LLM opinion.**

## 1. Definitions

* **Target** y_{m,h,t}: the return of market m over horizon h ∈ {overnight, next session, 3 days, 5 days, plus
  intraday where justified}, measured from the executable entry after decision time t.
* **Information blocks** B_j: groups of observables.

  | Block | Contents |
  |---|---|
  | B_price | Own-market returns and volatility |
  | B_cross | Rates, FX, gold, oil |
  | B_macro | Release surprises and proxies, calendar state |
  | B_policy | Fed funds and Treasury futures implied moves |
  | B_pos | Measured COT; inferred flows, labelled separately |
  | B_liq | Volume, range, spread, depth |
  | B_news | Optional |

* **Context** c_t: a small, prespecified state vector known at t:
  * event state (scheduled release within h, or just released);
  * volatility regime (training-defined terciles);
  * liquidity-stress state;
  * cross-asset shock magnitude;
  * trend state.
* **Relevance**
  R_{j,m,h}(c) = E[ S(model without B_j) − S(full model) | context c ],
  where S is a proper scoring rule (log score for direction, CRPS for the distribution). It is the
  **expected out-of-sample improvement in forecast score from including B_j under context c**, estimated
  forward-only on data available before t.
* **Ranking:** blocks are ranked by the lower confidence bound of R_{j,m,h}(c_t). A block whose interval contains 0
  is reported as *not demonstrably relevant now*.

## 2. Model ladder (each rung must beat the one below it out of sample)

| Rung | Model | Purpose |
|---|---|---|
| M0 | No-information baselines: unconditional distribution, random walk, no-trade | Floor |
| M1 | Price-only: momentum and reversal at matched horizons; volatility scaling | Simple baseline |
| M2 | **Static-weight** multi-block regression or logistic model (ridge, fixed over the window) | "Fixed weights" baseline the owner asked for |
| M3 | **Context-gated** model: block × context interactions with hierarchical shrinkage toward M2 (partial pooling across contexts and markets) | Dynamic relevance, version 1 |
| M4 | Mixture-of-experts: a gating network over c_t chooses among block-specific experts; or time-varying coefficients (state-space / Kalman) | Only if M3 beats M2 |

* **Complexity is earned.** A rung is added only after the previous one has been validated.
* Shrinkage prevents the classic failure of context-splitting: tiny samples per context and spurious relevance.

## 3. Required capabilities and how each is computed

| Capability | Method |
|---|---|
| Identify plausible current drivers | Top blocks by the lower bound of R(c_t). The LLM may *name* candidate drivers but cannot score them |
| Rank information by predictive relevance | As above, with uncertainty intervals |
| Detect contradiction | (a) Disagreement between block-specific experts beyond their historical dispersion; (b) posterior-predictive surprise: realised move outside the model's 90% interval in the last k steps; (c) the sign of a high-relevance block opposes the ensemble |
| Recalculate as information arrives | Event-driven: a new fact with `available_time` in (t_prev, t] triggers a re-forecast. Every revision is logged as a new record, never an overwrite |
| Detect already-priced-in information | For scheduled events: compare the market-implied expectation before release (ZQ for policy; pre-release drift for macro) with the realised reaction. Estimate post-reaction drift conditional on reaction size. If consensus is unavailable, the assessment is `UNAVAILABLE`, never guessed |
| Create, remove or reverse an opportunity | Recompute expected net value (decision layer) before and after the update; log ΔEV and the threshold crossings |
| Missing information and uncertainty | Blocks marked `UNAVAILABLE` at t are listed. Forecast intervals widen by the model-uncertainty term (coefficient covariance plus context-sample size) |
| What would invalidate the current opinion | For the leading blocks: the observable change that would flip the sign of expected net value (computed sensitivity), plus LLM-written invalidation narratives |

## 4. Validation protocol

**Data and fitting:**
* Forward-only expanding windows, refit at fixed cadence (monthly), on discovery data (2010–2016).
* Then one run on development data (2017–2021).
* VAL (2022–2023) is used once for frozen survivors; the holdout (2024–2026) stays untouched.

**Primary comparisons:**
1. M3 versus M2 (does dynamic relevance help?).
2. M2 versus M1 (do non-price blocks help?).
3. M1 versus M0.

**Statistical tests:**
* The test is the mean score difference with a block bootstrap by week (overlapping horizons handled by HAC or
  blocks), i.e. Diebold–Mariano with dependence correction.
* One prespecified primary per market–horizon family, entered in the Holm ledger. Everything else is secondary.

**Relevance calibration test:** do blocks ranked highly relevant at t actually deliver larger ablation gains in the
following period? This is measured as the rank correlation between predicted R and realised ablation gain over
rolling future windows. **A relevance engine that cannot predict its own usefulness is rejected.**

**Economic check:**
* Score gains must translate into executable net value under the decision layer.
* Predictability ≠ profitability, so the cost-relative thresholds from E-ECON-0 / the economic-viability work
  apply.

**Minimum sample rules:**
* A context cell needs ≥ 100 independent observations before its gate can depart from the pooled estimate.
* Event-conditioned relevance (about 8–12 events per year per type) is therefore pooled across event types until
  evidence accumulates.

## 5. Role of the LLM

* **May:**
  * propose new context variables or blocks, as registry hypotheses with a rationale;
  * name the drivers it believes matter in a narrative;
  * flag contradictions in words;
  * list missing information.
* **May not:** set weights, override rankings, or inject numbers.

Its proposals are measured like any other hypothesis. Over time the system also tracks **the LLM's own hit rate**:
how often an LLM-named driver was later confirmed statistically relevant. This is scored forward-only to avoid
contamination.

## 6. Known risks

* **Too few events for context-specific relevance.** Mitigated by pooling, shrinkage and abstention.
* **Regime instability.** Previous Aurum work found year-to-year sign flips. This is mitigated by rolling evaluation
  and decay monitoring, but **not cured**.
* **Garden of forking paths.** Mitigated by the ledger, one primary per family and a frozen model ladder.
