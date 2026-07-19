# ADR-0045 — Regime Detection Engine (Milestone 43)

| Field | Value |
|---|---|
| ADR ID | ADR-0045 |
| Status | **Approved** |
| Date | 2026-07-19 |
| Amends | `docs/03-system-architecture.md` §2/§3 (`analytics` extension, no new module row); `docs/41-self-improving-research-operating-system.md` §11 (M43 marked built, extends M39/M40/M41/M42) |
| Creates | `docs/61-regime-detection-engine.md`; `aurum_core.analytics.regime` (new subpackage, same schema `analytics`, same role `aurum_analytics` — **no new bounded context**) |
| Concerns | Milestone 43, exactly the scope the instruction approved — no Hidden Markov Models, no Bayesian switching models, no neural networks, no ML/AI, no trading strategies, no portfolio optimisation, no order execution |

## Context

**Why regimes matter.** A statistic computed the same way in every market environment can mean opposite things depending on the environment it was computed in — a given daily range is unremarkable in a high-volatility regime and extreme in a low-volatility one; a given price slope is decisive in a trending regime and noise in a range-bound one. Classifying which persistent state a market is currently in — before interpreting any other statistic — is a foundational, reusable capability the rest of the Analytics Framework's future statistical engines can build on, exactly as Milestone 39 anticipated when it named "Regime Detection" as one of the future statistical engines its own scaffolding was built to receive.

**Why this differs from `intelligence.RegimeEngine` (Milestone 3/9) — the single most important disambiguation this milestone must make explicit.** `intelligence.RegimeEngine` (DOC-10, ADR-0002) is a real, already-deployed classifier in the *live/backtest research pipeline*: it consumes already-computed live features (`atr`, `true_range`, `rolling_range`, `ema_close_1h`, `close_price`), applies a fixed, priority-ordered, ten-regime two-tier taxonomy (six Tier-A regimes directly assignable, a `transition` hysteresis-only state, and a structurally-unreachable Tier B — `accumulation`/`distribution`), and feeds `aurum_contracts.RegimeRecord`, which `pipeline.UltronCoordinator` and every strategy's `StrategyContext` read to gate behaviour. This new module is a completely independent, common-only, standalone analytical capability inside the Analytics Framework: it has its **own, different, six-value classification vocabulary** (`trending`/`range_bound`/`high_volatility`/`low_volatility`/`momentum_expansion`/`momentum_contraction` — not ADR-0002's taxonomy), computes its own statistics from a caller-supplied opaque series (never `intelligence.features`), has **no import path to or from `intelligence`** (both remain common-only leaves), never feeds `pipeline`/`strategies`/`risk`, and produces immutable historical *analysis records* rather than a live-gating signal read on every bar. This is the same category of disambiguation ADR-0039 drew between `portfolio_intelligence` and `portfolio`, and ADR-0040 drew between `decision_engine` and `pipeline`'s own `decisions` schema — two systems that sound similar and solve genuinely different problems, neither importing the other.

**Secondary disambiguation.** `market_universe`/`behavioural_finance` (M31/M32) each carry an open, caller-supplied `market_regime` *string* field — never computed, never validated against a vocabulary, never classified. This module's own `regime_classification` is the opposite: a closed, six-value `Literal`, always computed deterministically from a caller-supplied series, never caller-asserted.

**Difference between trend and regime.** A trend is one *dimension* of market character — is price moving directionally or not. A regime, in this milestone's own sense, is the *overall persistent state* a market is currently occupying, and trend is only one of several dimensions that state can be described along (this milestone also tracks volatility and momentum as separate dimensions). `trend_regime_detection` answers a narrower question ("is this window trending or range-bound") than `market_state_classification` does ("what is the single best-fitting label across all three dimensions") — the two are related but not interchangeable, and conflating them would understate what a "regime" actually is.

**Why regime transitions matter.** Statistics, risk parameters, and strategies calibrated against one regime's own behaviour can silently misbehave once the environment shifts — a volatility estimate computed over a now-stale low-volatility window understates risk the moment the regime turns. Detecting that a shift has occurred — even without prescribing any response to it, which is explicitly out of scope here — is itself valuable, auditable evidence for whatever downstream research consumes it.

**Why five named methods reduce to two genuinely distinct decision procedures, not five, and why this is disclosed rather than papered over** (continuing this arc's now-repeated discipline: M41 disclosed the shared Dickey–Fuller helper, M42 disclosed `max_correlation_lag` as an alias of `cross_correlation`'s own sweep). `volatility_regime_detection`, `trend_regime_detection`, and `momentum_regime_detection` each compute one dimension-specific statistic (stdev-of-returns, a normalized OLS slope, and a first-half/second-half average-absolute-return ratio respectively) and classify a two-way outcome along that single dimension. `market_state_classification` computes all three of those same underlying statistics and runs them through one priority-ordered decision tree (trend checked first, then volatility, then momentum, else the `range_bound` residual default) to reach any of the full six labels. `regime_transition_detection` is disclosed here as a **named alias of `market_state_classification`'s own composite decision tree** — chosen because assessing whether *a* transition occurred is most meaningful against the broadest, six-label classifier rather than one narrow dimension, and because the instruction's own Outputs list requires `transition_detected`/`transition_strength` on *every* method's result regardless of which was requested (see below) — so a sixth, separately-invented decision procedure would add no genuinely new capability.

**Why `transition_detected`/`transition_strength` are computed identically for every method, by comparing this run's classification against the *previous run* of the same `RegimeAnalysis` — not by splitting one window into two internal halves.** The instruction's own Outputs list places these two fields on every `RegimeResult`, regardless of method, which only makes sense as a property of the *re-run* relationship this arc's own `run_correlation`/`run_cointegration_analysis`/`run_lead_lag_analysis` precedent already established (a second-or-later call against the same analysis identity is where "did something change" becomes a meaningful question). `transition_detected = (this_classification != previous_classification)`; `transition_strength = |this_confidence - previous_confidence|` (both `0`/`False` on a first run, since there is nothing to transition from). This reuses `Confidence` — itself a required Output field — as the sole numeric basis for `transition_strength`, rather than persisting an additional, undocumented "underlying statistic" column the instruction's own Outputs list never named; the same "don't expand the persisted schema beyond the instruction's own closed Outputs list" discipline ADR-0044 applied to the Cross-Correlation Function curve.

**Why this milestone needs no seeded permutation test or bootstrap resampling, unlike M40/M41/M42.** The instruction's own Outputs list asks for a `Confidence` score, not a p-value or a confidence interval — every classification here is a closed-form comparison of a computed statistic against a fixed threshold, and `Confidence` is a deterministic, closed-form function of the statistic's distance from that threshold. No `common.rng.SeededRng` usage is needed or introduced this milestone — a genuine, disclosed difference from every correlation/cointegration/lead-lag milestone before it, not an oversight.

**Statistical assumptions and limitations, per the instruction's own Documentation requirement.** Classification assumes the supplied window is long enough for its own statistics (stdev, OLS slope, half-window averages) to be meaningfully estimated — `RegimeParameters.min_observations` (default 10) is the caller-configurable floor the instruction's own "support configurable observation windows" requirement asks for, on top of an unconditional hard mathematical floor (3 raw observations, the minimum for which every method's internal split still has at least one point on each side). Simple (not logarithmic) returns are used throughout, a disclosed simplification consistent with this codebase's existing convention (`analytics.correlation`/`analytics.cointegration` similarly favour the simpler, more auditable formula over a technically-preferred alternative when the instruction does not specifically require the more complex one). This module makes **no stationarity claim, no regime-persistence probability estimate, and no Markov transition-probability model** — it compares two point classifications, it does not estimate the *probability* of remaining in or leaving a state, which is precisely the capability a Hidden Markov Model or Bayesian switching model would add.

**Future extensibility toward Hidden Markov Models, Bayesian Switching Models, and Deep Learning classifiers.** `RegimeMethod` is a closed-but-additive `Literal`, mirroring `CointegrationMethod`'s own `phillips_ouliaris` precedent — a future HMM/Bayesian/DL method is a strictly additive `Literal` member plus a new dispatch entry, requiring no change to this milestone's own five call sites. None is stubbed as a zero-implementation `Protocol` this milestone, since the instruction names all five current methods as fully implementable now, unlike `analytics.cointegration`'s disclosed `phillips_ouliaris` gap.

## Decision

### Module, schema, and import contract (unchanged from Milestone 39/40/41/42)

Extend `aurum_core.analytics` with a new subpackage `aurum_core.analytics.regime` — **same schema `analytics`, same role `aurum_analytics`, same common-only import contract.** No new migration role, no new import-linter contract.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `regime_analyses` — `regime_analysis_id`, `analysis_id` (validated against `analytics.analyses`), `regime_method` (closed: five values), `dataset_reference` (single — regime detection classifies one series' own state, unlike correlation/cointegration/lead-lag's inherently pairwise inputs), `created_at`. `status` resolved from `regime_events`.
- `regime_events` — dedicated, append-only, `kind`-discriminated log scoped to `regime_analysis_id` (deliberately separate from `analysis_events`/`correlation_events`/`cointegration_events`/`lead_lag_events`).
- `regime_results` — `regime_result_id`, `regime_analysis_id` (validated), `analysis_method`, `regime_classification` (closed: six values), `confidence`, `transition_detected` (bool), `transition_strength`, `sample_size`, `analysis_version` (denormalized), `execution_reference` (validated), `created_at`. No status column, no lifecycle diagram of its own.
- `regime_history` — `history_id`, `regime_analysis_id` (validated), `previous_result_id`/`new_result_id` (validated), `previous_regime_classification`/`new_regime_classification`, `previous_confidence`/`new_confidence` (all four denormalized), `superseded_at`. No lifecycle diagram of its own.

### Lifecycle

```
pending    -> {running, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}                          # terminal
```

`archived` reachable from every non-terminal status via a single, ADR-added `archive_regime_analysis()`. Five ADR-invented event kinds. Status derivation is monotonic-index-based (`assemble_regime_analysis`), mirroring Milestone 40/41/42's identical technique.

### Numerical algorithms (`regime/statistics.py`, pure `Decimal`, no database, no floats, no seeded randomness)

- `mean`, `stdev` (sample, ddof=1), `compute_returns` (simple returns), `is_constant_series`, `clean_series` (independently reimplemented, no cross-import from `analytics.correlation`/`.cointegration`/`.lead_lag`).
- `classify_volatility_regime`, `classify_trend_regime`, `classify_momentum_regime`, `classify_market_state` (the six-way composite), each returning `(classification, confidence)`.
- `RegimeParameters` (plain hardcoded dataclass, mirrors `LeadLagParameters`): `volatility_threshold: Decimal = Decimal("0.02")`, `trend_threshold: Decimal = Decimal("0.1")`, `min_observations: int = 10`.
- Missing-value/constant-series/insufficient-observations/degenerate-input handling as disclosed above.

### Module split

`regime/lifecycle.py`, `regime/statistics.py`, `regime/models.py` (reuses `analytics.models.Base`), `regime/events.py` (reuses `analytics.db.session_scope`), `regime/repository.py`, `regime/runner.py` (`run_regime_analysis`, integrating `analytics.executions.start_execution`/`analytics.monitoring.complete_execution`/`analytics.repository.insert_result`), `regime/monitoring.py` (`archive_regime_analysis` + monitoring queries).

### Explicitly out of scope (restated from the instruction, binding)

Hidden Markov Models, Bayesian switching models, deep learning classifiers (all three named only as future extension seams via the closed-but-additive `RegimeMethod` vocabulary), machine learning, AI, neural networks, trading strategies, portfolio optimisation, order execution.

## Consequences

1. **No new bounded context, no new schema, no new role, no new import-linter contract** — purely additive within the existing `analytics` schema/role/contract, the fourth consecutive milestone with this property.
2. **`market_state_classification` and `regime_transition_detection` share one composite decision tree** — disclosed, not a sixth invented algorithm; `volatility_regime_detection`/`trend_regime_detection`/`momentum_regime_detection` each remain genuinely distinct, single-dimension procedures.
3. **`transition_detected`/`transition_strength` are derived purely from comparing this run's classification/confidence against the previous run's** — no additional, undocumented "underlying statistic" column is persisted beyond the instruction's own closed Outputs list.
4. **No seeded permutation test or bootstrap resampling is used this milestone** — a genuine, disclosed absence, since `Confidence` is a closed-form distance-from-threshold computation, not a p-value or a resampled interval.
5. **`RegimeAnalysis` takes a single `dataset_reference`/series, not a pair** — a genuine structural difference from every prior `analytics.*` statistical subpackage, since regime detection classifies one series' own state rather than a relationship between two.
6. **`RegimeHistory` denormalizes both sides' own `regime_classification` and `confidence`** — lets "did the regime itself change, and by how much" be answered without recomputing anything, mirroring `CointegrationHistory`/`LeadLagHistory`'s own precedent.
7. **All mathematically invalid requests are rejected via `ValueError` before any row is written** — no spurious `AnalysisExecution`/`AnalysisResult` from a rejected request.
8. **Zero changes to any existing module**, including `analytics`, `analytics.correlation`, `analytics.cointegration`, and `analytics.lead_lag` themselves (extended by addition, never modified), and **zero changes to `intelligence.RegimeEngine`**, which remains the sole, unchanged, real live-pipeline regime classifier.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 43 completion report. No commit is made until the user requests one.
