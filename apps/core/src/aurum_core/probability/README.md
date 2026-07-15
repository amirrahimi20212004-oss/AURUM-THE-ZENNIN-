probability — the Probability Decision Engine: a deterministic statistical engine that estimates the probability a completed setup achieves its target before its stop, purely from historical `EdgeObservation`s `aurum_core.edge` already recorded — Milestone 18, ADR-0019. Owns no schema, no table, no migration (see "Schema-less design" below). No AI, no LLM, no machine learning, no optimisation, no prediction model, no probabilistic randomness anywhere in this package — every calculation is exact `Decimal` arithmetic (a Beta-Binomial Bayesian conjugate model) or a direct reuse of `edge`'s own already-implemented formulas.

## Status (Milestone 18 — Probability Decision Engine)

`probability` is new this milestone. It is the first module to import `edge` (`apps/core/pyproject.toml`'s contract widened accordingly, `allow_indirect_imports = "True"` for the same structural reason `edge`'s own contract already needs it) — a read-only, one-directional dependency: `edge` is entirely unmodified in its own logic by this milestone (only its `__init__.py` export list was completed — see "A genuine gap found and fixed" below), and `edge` does not import `probability` back.

- **`models.py`**: `BetaPosterior`, `ConfidenceInterval`, `DataFreshness`, `ProbabilityEstimate` (the engine's one output shape — embeds `edge.EdgeMetrics`/`GradedMetrics`/`CalibrationReport` directly rather than re-deriving Expected R/Drawdown/Profit Factor/Payoff Ratio/calibration error a second way), `GroupedProbability`, `RankedGroup`.
- **`bayesian.py`**: a closed-form Beta-Binomial conjugate model — `Beta(1, 1)` prior (Laplace's rule of succession, disclosed, standard, not fit to data), posterior mean/variance in closed form (no numerical Beta-quantile inversion anywhere), incremental updating proven associative (batch update == sequential updates, `test_probability_bayesian.py`).
- **`confidence.py`**: a normal approximation to the Beta posterior (`mean +/- z*sqrt(variance)`, disclosed as an approximation, not an exact Beta quantile) — narrows automatically as sample size grows (the posterior variance's own `1/(alpha+beta+1)` term), and widens when `edge.calibration`'s own calibration error is high (this module's own disclosed, documented inflation factor `1 + calibration_error`).
- **`calibration.py`**: a thin, zero-logic re-export of `edge.calibration` — reliability curves, ECE/MCE, confidence/probability drift, Brier score, calibration reports, all reused unchanged.
- **`statistics.py`**: frequentist win/loss rate helpers (`edge.calibration.compute_observed_win_rate`, reused directly, plus its exact complement).
- **`filters.py`**: eight conditioning dimensions (Strategy, Regime, Session, Weekday, ORB Type, Confidence Bucket, Risk Profile, Time Window) — six mirror `edge.reports`' own grouping keys exactly; Time Window is new (bucketed from `EdgeObservation.time_of_day_seconds`); Risk Profile is a caller-supplied resolver (see "Honesty note" below).
- **`validation.py`**: `MIN_SAMPLE_SIZE_FOR_PROBABILITY` (30, matching `edge`'s own convention) — the one threshold every `INSUFFICIENT_SAMPLE` decision in this package is gated on.
- **`engine.py`**: `estimate_probability` — the one function assembling every required output per the task brief's ENGINE REQUIREMENTS list.
- **`reports.py`**: eight conditional-probability reports (one per `filters.py` dimension) plus eight ranking reports (highest/lowest probability setups, strongest/weakest edge, largest calibration errors, largest confidence changes, most/least stable strategies) and `generate_probability_report`, assembling everything into one `ProbabilityReport`.

### Honesty note: Risk Profile has no data source today

`EdgeObservation` carries no `risk_profile`/`risk_profile_version` field — `risk.profile.RiskProfile` is a `risk`-module concept `edge` never recorded a reference to, and `edge` (and therefore `probability`, which only reads `edge`'s already-persisted data) has no import path to `risk`. `filters.group_by_risk_profile`/`reports.compute_risk_profile_probability_report` accept an optional `risk_profile_of` resolver callback; without one, every observation falls into a single `"unknown"` group — an honest statement that this conditioning dimension is currently unavailable, never a fabricated split. This mirrors the identical "explicit, caller-supplied, never autonomously fetched" precedent `edge.observations` already established for its own Smart-Money-Concept/ORB fields (Milestone 16).

### Disclosed limitation: Expected Drawdown is historical, not simulated

"Expected Drawdown" is `edge_metrics.max_drawdown` — the one historical peak-to-trough drop actually observed. A genuinely forward-looking expected-drawdown *distribution* would require seeded Monte Carlo resampling of trade order (`research.robustness.monte_carlo_trade_order_drawdown` does exactly this elsewhere in the platform) — the task brief's own "No probabilistic randomness" rule forbids that inside this module, so the only deterministic figure available without randomness is exposed, honestly labelled.

### A genuine gap found and fixed (`edge/__init__.py`)

`edge`'s own public interface (`edge/__init__.py`) never re-exported `edge.evidence` (`grade_edge_metrics`, `grade_calibration_report`, `EvidenceStatus`, `GradedMetrics`, `ALL_EVIDENCE_STATUSES`), `edge.ingestion`, or the Milestone 17 additions to `edge.reports` (`compute_strategy_dependency_report`, `compute_setup_dependency_report`, `compute_orb_type_dependency_report`, `compute_confidence_bucket_dependency_report`, `compute_sample_size_report`, `SampleSizeReport`) — an interface-completeness gap left over from Milestone 17, not a behaviour change. Fixed this milestone so `probability` (and any future consumer) can read everything it needs through `edge`'s own public interface, per that module's own documented convention ("import from here, not the submodules directly") — no computation inside `edge` changed.

### Schema-less design

`probability` owns no Postgres schema, role, or table, and there is no migration `0023`. Every function in this package is a pure reduction over an `EdgeObservation` list a caller already has — identical in shape to `edge.calibration`/`edge.metrics`/`edge.reports` themselves, none of which have their own table either (they read `edge.edge_observations` on demand). See ADR-0019 for the full rationale.

See the Milestone 18 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Needs no database URL of its own — `probability` never opens a connection; a caller supplies the `EdgeObservation` list (e.g. from `edge.list_edge_observations`, which does use `AURUM_EDGE_DATABASE_URL`).
