# /docs/48-monte-carlo-scenario-engine.md

# Project Aurum — Monte Carlo & Scenario Engine Foundation (Milestone 30)

| Field | Value |
|---|---|
| Document ID | DOC-48 |
| Status | APPROVED-DRAFT (new, Milestone 30; ADR-0032) |
| Module home | `aurum_core.monte_carlo_scenario_engine`; owns schema `monte_carlo_scenario_engine`, role `aurum_monte_carlo_scenario_engine` |
| Amends | `docs/03` §2/§3/§4 (`monte_carlo_scenario_engine` added, implemented); `docs/41` §11 (M30 marked built) |

---

## 1. Purpose and Honesty Statement

The Monte Carlo & Scenario Engine (MCSE) stress-tests validated hypotheses and future strategies under thousands of simulated market conditions — its purpose is to measure robustness, resilience, and uncertainty, never to predict future prices. It is infrastructure, not a decision system: it generates no trading signal, executes no trade, and uses no AI, machine learning, or optimisation anywhere in its own code. It performs deterministic simulations only, with fixed, recorded random seeds for reproducibility.

## 2. Scope and Non-Goals

**In scope**: a Simulation record model tied to a hypothesis (and optionally a registered Scenario), a five-state simulation lifecycle, a Scenario Library with its own two-state lifecycle, seven named simulation-type `Protocol` interfaces (zero concrete implementations), real closed-form statistical output functions, and persistent, queryable repositories for both entities.

**Explicitly out of scope**: AI, ML, optimisation, forecasting, trading signals, execution logic, any concrete implementation of Monte Carlo/Historical Scenario Replay/Volatility Shock/Correlation Breakdown/Liquidity Stress/Gap Risk/Custom Scenario simulation (each is a named interface only — §6), a continuous worker.

## 3. Vocabulary

### 3.1 Research domains (not a stored field — ADR-0032 Context)

No domain field exists in this module. A simulation's implicit domain is already carried by whatever hypothesis its `related_hypothesis_id` points at.

### 3.2 Simulation types (closed; also used as Scenario Type)

`monte_carlo`, `historical_scenario_replay`, `volatility_shock`, `correlation_breakdown`, `liquidity_stress`, `gap_risk`, `custom_scenario`.

### 3.3 Simulation statuses (closed)

`pending`, `running`, `completed`, `failed`, `archived`.

### 3.4 Scenario statuses (closed)

`active`, `archived`.

### 3.5 Event kinds (closed)

Simulation: five named (`STARTED`, `COMPLETED`, `FAILED`, `RISK_METRICS_CALCULATED`, `ARCHIVED`) plus one additive (`CREATED`, ADR-0032 Decision). Scenario: two named (`REGISTERED`, `ARCHIVED`) plus one additive (`UPDATED`, ADR-0032 Decision).

## 4. Data Model

### 4.1 `simulations` (insert-only)

`simulation_id` (PK), `related_hypothesis_id` (opaque), `related_scenario_id` (opaque, nullable — ADR-0032 Decision), `simulation_type`, `num_iterations`, `random_seed`, `confidence_level`, `created_at`, `notes`. Never updated.

### 4.2 `simulation_events` (append-only, `kind`-discriminated)

`id`, `simulation_id`, `kind`, `payload` (JSONB), `recorded_at`. A simulation's `status`/`worst_drawdown`/`best_outcome`/`median_outcome`/`mean_outcome`/`standard_deviation`/`value_at_risk`/`conditional_value_at_risk`/`simulation_timestamp` are always resolved fresh from this log — never mutable columns (P-06).

### 4.3 `scenarios` (insert-only)

`scenario_id` (PK), `name`, `description`, `scenario_type`, `created_at`. Never updated.

### 4.4 `scenario_events` (append-only, `kind`-discriminated)

`id`, `scenario_id`, `kind`, `payload` (JSONB), `recorded_at`. A scenario's `status`/`parameters` are resolved fresh from this log.

### 4.5 The assembled `Simulation`/`Scenario` read models

Mirror every prior module's "row + derived fields" assembly exactly.

## 5. Lifecycles and Pipeline

### 5.1 Simulation states and legal transitions

```
pending   -> {running, archived}
running   -> {completed, failed, archived}
completed -> {archived}
failed    -> {archived}
archived  -> {}                        # terminal
```

### 5.2 Scenario states and legal transitions

```
active   -> {archived}
archived -> {}                        # terminal
```

### 5.3 Pipeline

```
caller runs one of the seven Protocol simulators (future milestone) -> SimulationOutcome
    -> simulation.create_simulation             [-> pending; num_iterations/random_seed/confidence_level fixed here]
    -> monitoring.start_simulation                [STARTED, -> running]
    -> monitoring.complete_simulation(outcomes, worst_drawdown)   [COMPLETED, -> completed; best/median/mean/stdev derived here]
    -> monitoring.calculate_risk_metrics(outcomes)   [RISK_METRICS_CALCULATED, bookkeeping only; VaR/CVaR derived here]
    -> monitoring.archive_simulation
```

### 5.4 Module split (mirrors every prior module)

`simulation.py` reaches only `pending` (`create_simulation`). `monitoring.py` owns every transition from `running` onward, plus `calculate_risk_metrics`/`summarize_monitoring`. `scenarios.py` owns the entire, simpler Scenario lifecycle (`register_scenario`, `update_scenario`, `archive_scenario`) in one file, since it has only two statuses.

## 6. Simulation-Type Interfaces (zero concrete implementations)

```python
class MonteCarloSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class HistoricalScenarioReplaySimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class VolatilityShockSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class CorrelationBreakdownSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class LiquidityStressSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class GapRiskSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int) -> SimulationOutcome: ...

class CustomScenarioSimulator(Protocol):
    def simulate(self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int, parameters: Mapping[str, str]) -> SimulationOutcome: ...
```

All seven return `SimulationOutcome(outcomes, worst_drawdown, notes)`. A future milestone supplies a concrete implementation for any of the seven without changing any call site — most plausibly reusing `common.rng.SeededRng` directly (the one import this module already has), never reimplementing or importing `research.robustness`'s own existing seeded machinery (ADR-0032 Context).

## 7. Statistical Outputs (`statistics.py`) — real, `Decimal`-only, independently reimplemented

`mean`, `median`, `stdev` (sample, ddof=1), `percentile` (linear interpolation between ranks), `drawdown_distribution`/`max_drawdown` (absolute peak-to-trough difference over a caller-supplied equity curve — mirrors `research.metrics.max_drawdown`'s own convention, independently reimplemented), `value_at_risk`/`conditional_value_at_risk` (historical/empirical: VaR is the `(1 − confidence_level)`-th percentile of `outcomes`; CVaR is the mean of every outcome at or below that threshold). "Expected Return Distribution" is the caller-supplied `outcomes` series itself.

## 8. Scenario Library

`register_scenario` (always registers, no gate — `REGISTERED`, `->active`), `update_scenario` (bookkeeping only — `UPDATED`, fully replaces `parameters`, never changes status), `archive_scenario` (`ARCHIVED`, `->archived`). `parameters: Mapping[str, str]` — string-keyed, string-valued, mirrors this codebase's "Decimal-as-string in JSONB payloads" convention.

## 9. Repository Operations

Simulations: `create` (insert + `CREATED`), `list_by_hypothesis`, `list_by_simulation_type`, `list_by_status`, `list_by_scenario`, and a generic `list_simulations(...)` the four named queries are built from. Scenarios: `register`, `update`, `archive`, and a generic `list_scenarios(status=, scenario_type=)`. "Update"/"Archive," per the instruction's own repository responsibilities, are interpreted as the lifecycle-state-changing operations in `monitoring.py`/`scenarios.py`, not a raw field-level edit (same interpretation ADR-0029/0030/0031 already gave).

## 10. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Validation & Evidence Engine (M29) | A future `StatisticalValidator`/`RobustnessValidator` implementation could consume a completed simulation's `outcomes` as its own input sample |
| Portfolio Intelligence (M24) | A future consumer of `worst_drawdown`/VaR/CVaR as stress-test input to portfolio-level risk assessment |
| Decision Engine | A future, much later consumer of simulation results |
| Research Scheduler (M26) | A future `ResearchJobExecutor` implementation for a simulation-running research domain would call into this module's public interface |
| Knowledge Graph (M25) | A future sync target for simulation/scenario nodes and edges |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 11. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\nsimulator implementations] -->|related_hypothesis_id,\nsimulation_type, num_iterations,\nrandom_seed, confidence_level| SIM[simulation.py\ncreate_simulation]
    SIM --> REPO[repository.py]
    REPO --> DB[(monte_carlo_scenario_engine schema)]
    MON[monitoring.py\nstart / complete /\nfail / calculate_risk_metrics /\narchive] --> REPO
    MON --> STATS[statistics.py\nmean/median/stdev/percentile/\nmax_drawdown/VaR/CVaR]
    SCEN[scenarios.py\nregister / update / archive] --> REPO
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    IFACE[interfaces.py\nseven Protocol simulators,\nzero implementations] -.injected by future caller.-> MON
    LIFECYCLE[lifecycle.py\nlegal transitions, both entities] -.enforced by.-> MON
    LIFECYCLE -.enforced by.-> SCEN
```

## 12. Sequence Diagram — creation through risk metrics

```mermaid
sequenceDiagram
    participant C as Caller
    participant S as simulation.py
    participant M as monitoring.py
    participant ST as statistics.py
    participant R as repository.py

    C->>S: create_simulation(related_hypothesis_id, simulation_type, num_iterations, random_seed, confidence_level)
    S->>R: insert + CREATED (-> pending)
    R-->>C: Simulation

    C->>M: start_simulation(simulation_id)
    M->>R: STARTED (-> running)

    Note over C: caller runs a simulator (future milestone),\nproduces a SimulationOutcome

    C->>M: complete_simulation(simulation_id, outcomes, worst_drawdown)
    M->>ST: mean/median/stdev(outcomes)
    M->>R: COMPLETED (-> completed)

    C->>M: calculate_risk_metrics(simulation_id, outcomes)
    M->>ST: value_at_risk/conditional_value_at_risk(outcomes, confidence_level)
    M->>R: RISK_METRICS_CALCULATED
```

## 13. Simulation Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: CREATED
    pending --> running: STARTED
    running --> completed: COMPLETED
    running --> failed: FAILED
    pending --> archived: ARCHIVED
    running --> archived: ARCHIVED
    completed --> archived: ARCHIVED
    failed --> archived: ARCHIVED
    archived --> [*]
```

## 14. Import Contract

`monte_carlo_scenario_engine` may import (direct): `common` only — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine` already have. No module imports `monte_carlo_scenario_engine` back.

## 15. Testing and Verification

Unit tests cover: state-machine legality for both entities (every legal and illegal transition), statistical functions (mean/median/stdev/percentile boundary values, drawdown, VaR/CVaR against known distributions), Protocol structural conformance for all seven simulator interfaces (zero concrete implementations shipped, stub conformance proven in tests only), repository queries (by hypothesis, by simulation type, by status, by scenario; scenario query by status/type), simulation creation, scenario registration/update/archival, monitoring transitions (start/complete/fail/calculate_risk_metrics/archive, including every illegal-transition case), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0032` | T-SCHEMA (grants), migration idempotency |
| §5.1/5.2 Lifecycles | New event-kind registers (this doc) | Legality unit tests |
| §7 Statistics | — | Known-value + boundary unit tests |

---
*End of DOC-48.*
