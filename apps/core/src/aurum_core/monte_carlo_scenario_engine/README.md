monte_carlo_scenario_engine — the Monte Carlo & Scenario Engine foundation: stress-tests validated hypotheses under simulated market conditions to measure robustness, resilience, and uncertainty (Milestone 30; ADR-0032; `docs/48`). Owns schema `monte_carlo_scenario_engine`. **Not a price predictor, not a trading signal generator, not AI/ML/optimisation/forecasting.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine` already have.

## Status (Milestone 30 — Monte Carlo & Scenario Engine foundation)

`monte_carlo_scenario_engine` is new this milestone.

- **Naming note**: named `monte_carlo_scenario_engine` in full, not the bare `monte_carlo`, to avoid *conceptual* (not literal) confusion with the pre-existing `research.robustness`'s own already-real seeded Monte Carlo/bootstrap machinery (via `common.rng.SeededRng`). See ADR-0032 Context for the full rationale. Neither module imports the other.
- **Two independent entities, one bounded context**: **Simulation** (a single stress-test run) and **Scenario** (a registered, reusable simulation preset in a library) — each with its own base table, its own append-only event table, its own closed vocabulary, and its own legal-transition table. A `Simulation` may reference a `Scenario`'s id, stored only, never dereferenced.
- **`lifecycle.py`**: `SimulationType` (7 values) doubles as `ScenarioType`; `SimulationStatus` (5 values), `ScenarioStatus` (2 values) — the simplest lifecycle in this session. No research-domain vocabulary exists — a simulation's implicit domain is already carried by whatever hypothesis its `related_hypothesis_id` points at.
- **`models.py`, `db.py`**: `SimulationRow`/`ScenarioRow` (insert-only) + `SimulationEventRow`/`ScenarioEventRow` (append-only, `kind`-discriminated) + engine/session.
- **`events.py`**: the low-level append-only primitives for both entities, plus the six named domain-event dataclasses the brief asked for.
- **`interfaces.py`**: seven named simulation-type `Protocol`s. **Zero concrete implementations** — this platform's real seeded Monte Carlo machinery already exists in `research.robustness`, which this common-only module cannot import and should not duplicate.
- **`statistics.py`**: real, `Decimal`-only `mean`/`median`/`stdev`/`percentile`/`drawdown_distribution`/`max_drawdown`/`value_at_risk`/`conditional_value_at_risk` — independently reimplemented, mirroring `research.metrics.max_drawdown`'s own absolute peak-to-trough convention. No optimisation, no forecasting.
- **`repository.py`**: `Simulation`/`Scenario` — the assembled read models. Query functions: `list_by_hypothesis`, `list_by_simulation_type`, `list_by_status`, `list_by_scenario`; `list_scenarios`.
- **`simulation.py`**: `create_simulation` (reaches only `pending` — always registers, no gate; `num_iterations`/`random_seed`/`confidence_level` fixed here, before running).
- **`scenarios.py`**: the entire Scenario Library lifecycle in one file (`register_scenario`, `update_scenario`, `archive_scenario`).
- **`monitoring.py`**: `start_simulation`, `complete_simulation` (derives `best`/`median`/`mean`/`standard_deviation` from a caller-supplied, never-persisted `outcomes` distribution), `fail_simulation`, `calculate_risk_metrics` (bookkeeping only — derives VaR/CVaR from `outcomes` supplied again), `archive_simulation`, `summarize_monitoring`.

**Future integration** (`docs/48` §10): Validation & Evidence Engine (M29), Portfolio Intelligence (M24), a future Decision Engine, Research Scheduler (M26), and Knowledge Graph (M25) are each named future consumers — none of this is wired up yet.

See the Milestone 30 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_MONTE_CARLO_SCENARIO_ENGINE_DATABASE_URL` (defaults to the `aurum_monte_carlo_scenario_engine` role). `statistics.py` is a pure, in-memory module — no database connection needed to use it directly.
