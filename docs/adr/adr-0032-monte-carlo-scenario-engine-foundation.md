# ADR-0032 — Monte Carlo & Scenario Engine Foundation (Milestone 30)

| Field | Value |
|---|---|
| ADR ID | ADR-0032 |
| Status | **Approved** |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`monte_carlo_scenario_engine` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M30 marked built) |
| Creates | `docs/48-monte-carlo-scenario-engine.md`; `aurum_core.monte_carlo_scenario_engine` (new schema `monte_carlo_scenario_engine`, new role `aurum_monte_carlo_scenario_engine`) |
| Concerns | Milestone 30, exactly the scope the instruction approved — no AI, no ML, no trading logic, no signal generation |

## Context

**Naming: fully spelled out, not a literal collision but a real conceptual one.** No existing module is literally named `monte_carlo` or `scenario`, so this is not the same class of naming collision ADR-0030/ADR-0031 had to correct. But `aurum_core.research.robustness` already implements real, working, seeded Monte Carlo trade-order reshuffling and bootstrap resampling via `common.rng.SeededRng` (task scope item 9 of an earlier milestone), and `aurum_core.research.metrics.max_drawdown` already computes a real peak-to-trough drawdown over a cumulative R-multiple series. Naming this module the bare `monte_carlo` would read as if it owned or superseded that existing, genuinely-implemented machinery, when it does not and cannot (common-only import contract, no import path to `research` at all). This ADR names the module `aurum_core.monte_carlo_scenario_engine` — fully spelling out the instruction's own "Monte Carlo & Scenario Engine (MCSE)" proper noun — the same "keep 'Engine' in the name for clarity" precedent ADR-0030/ADR-0031 already established, applied here to avoid conceptual (not literal) confusion instead.

**All seven simulation types are `Protocol` interfaces with zero concrete implementations**, per the instruction's own "Implement interfaces only where detailed simulation logic belongs to future milestones" — the identical situation ADR-0031 resolved the same way for its own six validation types, and for the identical reason: `research.robustness`'s real seeded Monte Carlo/bootstrap machinery already exists in this codebase, and this common-only foundation has no import path to reuse it and should not duplicate or approximate it independently. A future milestone supplies a concrete implementation for any of the seven (most plausibly reusing `common.rng.SeededRng` directly, since `common` is the one import this module already has) without changing this module's call sites.

**No integration point named for actual import, same situation as Milestones 26–29.** "Related Hypothesis ID" is a required field, but the Documentation section's own closing instruction — "Document future integration with: Validation & Evidence Engine, Portfolio Intelligence, Decision Engine, Research Scheduler, Knowledge Graph ... **without implementing those systems**" — is the identical phrasing ADR-0028/0029/0030/0031 already used to mean no actual import this milestone. `related_hypothesis_id` is therefore an opaque, caller-supplied `str`, never dereferenced.

**Simulations may also reference a registered Scenario — a field beyond the instruction's literal "Simulation Model" list, added and disclosed.** The instruction's own repository responsibilities for simulations include "Query by scenario," but the enumerated Simulation Model fields do not include a scenario-linking field at all. Querying by something requires storing a reference to it, so this ADR adds `related_scenario_id: str | None` (optional — not every simulation type needs a registered reusable scenario; a bare Monte Carlo run over a hypothesis's own return series does not, while a Historical Scenario Replay or Custom Scenario naturally would) to make the instruction's own stated query capability possible at all.

**Validation domains are not a stored field, mirroring the M28/M29 resolution.** The instruction lists five "supported research domains" and requires "future research domains without modification," but the Simulation Model's explicit field list has no domain field. The identical resolution ADR-0030/ADR-0031 already gave applies: a simulation's implicit domain is already carried by whatever hypothesis its `related_hypothesis_id` points at.

**Scenario Type reuses the Simulation Type vocabulary.** A registered Scenario is, in substance, a named, reusable *preset* of one of the same seven simulation approaches plus specific parameters (e.g. "2008 Crash Historical Replay" is a `historical_scenario_replay`-typed scenario with specific date-range parameters) — `ScenarioType` is a type alias for `SimulationType`, not a second, near-duplicate closed vocabulary.

## Decision

### Module, schema, and import contract

Add `aurum_core.monte_carlo_scenario_engine` — new schema `monte_carlo_scenario_engine`, new least-privilege role `aurum_monte_carlo_scenario_engine` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine` already have.

One file beyond the instruction's own "suggested modules" list is added: `db.py` (engine/session-scope helper), matching every sibling module's shape (same disclosed precedent ADR-0029/0030/0031 already set).

### Two entities, one bounded context

This is the first milestone in this session to model **two** distinct, independently-lifecycled entities in one module: **Simulation** (a single stress-test run against a hypothesis) and **Scenario** (a registered, reusable simulation preset in a library). Each gets its own base table, its own append-only event table, its own closed vocabulary of statuses/event kinds, and its own legal-transition table — never sharing an identity space, never cross-referencing each other's event log (a `Simulation` may reference a `Scenario`'s id, stored only, exactly like `related_hypothesis_id`).

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `simulations` / `simulation_events` — mirrors every prior module's `*_row`/`*_events` shape. `related_hypothesis_id` and `related_scenario_id` are opaque references; `num_iterations`, `random_seed`, and `confidence_level` are immutable configuration set at creation (decided *before* running, per "Fixed random seeds for reproducibility" — never derived after the fact from whatever results happen to come back).
- `scenarios` / `scenario_events` — same shape, for the Scenario Library.

### Simulation lifecycle

```
pending   -> {running, archived}
running   -> {completed, failed, archived}
completed -> {archived}
failed    -> {archived}
archived  -> {}                        # terminal
```

`archived` reachable from every non-terminal status via the *same* single `archive_simulation()` operation — mirrors every prior module's universal-terminal precedent. Six event kinds: five named (`STARTED`→running, `COMPLETED`→completed, `FAILED`→failed, `RISK_METRICS_CALCULATED`→bookkeeping only, `ARCHIVED`→archived) plus one additive, disclosed kind (`CREATED`, reaching the first status `pending` — none of the five named events does, the identical situation every prior milestone's own additive creation event resolved).

### Scenario lifecycle (deliberately the simplest in this session)

```
active   -> {archived}
archived -> {}
```

Three event kinds: two named (`REGISTERED`→active, `ARCHIVED`→archived) plus one additive, disclosed kind (`UPDATED` — the instruction's own "Update" repository responsibility for scenarios; bookkeeping only, fully replaces the stored `parameters` mapping, never changes status).

### Completion stats vs. risk metrics — a deliberate two-step split, mirroring the two named events

`complete_simulation()` (`COMPLETED`) accepts a caller-supplied `outcomes: Sequence[Decimal]` (the raw per-iteration result distribution) and a caller-supplied `worst_drawdown: Decimal` (drawdown needs a multi-path equity-curve shape this module's persistence model does not store, so it stays a directly-reported scalar, the same "caller supplies an already-computed value" discipline every prior milestone established). From `outcomes`, this module itself computes and records `best_outcome`/`median_outcome`/`mean_outcome`/`standard_deviation` via its own real `statistics.py` functions — never the raw distribution itself, which this module never persists at all (keeping every event payload small regardless of how many thousands of iterations a caller ran).

A separate, later, bookkeeping-only step, `calculate_risk_metrics()` (`RISK_METRICS_CALCULATED`), computes `value_at_risk`/`conditional_value_at_risk` from an `outcomes` distribution the caller supplies **again** at that point (never persisted from the completion step either) against the simulation's own already-stored `confidence_level`. This mirrors the exact split the two distinct named events (`SimulationCompleted` vs. `RiskMetricsCalculated`) already imply, and the identical "bookkeeping event, no status change, real computation, never auto-linked to a status transition" pattern `validation_evidence_engine.assign_evidence_grade` already established.

### Statistical outputs (`statistics.py`) — real, `Decimal`-only, independently reimplemented

`mean`, `median`, `stdev` (sample, ddof=1), `percentile` (linear interpolation between ranks, the standard method), `drawdown_distribution`/`max_drawdown` (absolute peak-to-trough difference over a caller-supplied equity curve — mirrors `research.metrics.max_drawdown`'s own convention exactly, independently reimplemented rather than imported, since no import path to `research` exists), `value_at_risk`/`conditional_value_at_risk` (historical/empirical definition: VaR is the `(1 − confidence_level)`-th percentile of `outcomes`; CVaR is the mean of every outcome at or below that threshold — never a parametric/distributional assumption, satisfying "no forecasting"). "Expected Return Distribution" is the caller-supplied `outcomes` series itself, not a separate statistic to compute.

### Simulation-type interfaces (`interfaces.py`) — seven `Protocol`s, zero concrete implementations

```python
class MonteCarloSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class HistoricalScenarioReplaySimulator(Protocol): ...
class VolatilityShockSimulator(Protocol): ...
class CorrelationBreakdownSimulator(Protocol): ...
class LiquidityStressSimulator(Protocol): ...
class GapRiskSimulator(Protocol): ...
class CustomScenarioSimulator(Protocol): ...
```

Each returns a common `SimulationOutcome` (`outcomes: tuple[Decimal, ...]`, `worst_drawdown: Decimal | None`, `notes: str`) so `monitoring.complete_simulation` can consume any of the seven uniformly — the identical "inject an evaluator, ship the seam without the engine" shape `relationship_discovery.statistics.CointegrationTest`/`validation_evidence_engine.interfaces`'s six validators already established.

### Explicitly out of scope (restated from the instruction, binding)

AI, machine learning, optimisation, forecasting, trading signals, execution logic, any concrete implementation of the seven simulation types, a continuous worker.

## Consequences

1. **Two independent entities, two independent lifecycles, in one bounded context** — a first for this session; neither entity's event log ever references the other's, only the `related_scenario_id` field on `Simulation` links them, stored-only.
2. **`related_scenario_id` is an ADR-added field**, not literally in the instruction's own field list, justified by the instruction's own "Query by scenario" repository requirement, which would otherwise be unsatisfiable.
3. **Raw simulated-outcome distributions are never persisted by this module**, regardless of `num_iterations` — every event payload stays small; the caller supplies the distribution transiently to whichever computation step needs it.
4. **Zero changes to any existing module.** `monte_carlo_scenario_engine` imports only `common`; no existing module imports it back; `research.robustness`/`research.metrics` are untouched and unimported.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 30 completion report. No commit is made per instruction.
