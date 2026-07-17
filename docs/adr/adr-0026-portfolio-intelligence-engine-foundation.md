# ADR-0026 — Portfolio Intelligence Engine Foundation (Milestone 24)

| Field | Value |
|---|---|
| ADR ID | ADR-0026 |
| Status | **Approved** |
| Date | 2026-07-24 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`portfolio` moves from PLANNED to implemented); `docs/09-risk-rules.md` (new §10, budget-injection contract) |
| Creates | `docs/42-portfolio-intelligence-engine.md`; `aurum_core.portfolio` (new schema `portfolio`, new role `aurum_portfolio`) |
| Concerns | Milestone 24, exactly the scope ADR-0025/`docs/41` §11 and the user's own M24 instruction approved — no more, no less |

## Context

ADR-0025/`docs/41` approved the wider Self-Improving Research Operating System architecture and named Milestone 24 as "Portfolio Intelligence foundation," explicitly excluding PIE-07 (aggregate VaR/ES) and PIE-11 (portfolio-level veto) pending B-15 (unset thresholds, and PD-12/RSK-06's single-simultaneous-position scope not yet revisited). The user has now instructed implementation of exactly that approved scope, further narrowing it: no VaR/ES, no portfolio veto, no live broker execution, no AI/ML, no continuous worker, no Knowledge Graph implementation. This ADR records the concrete engineering decisions for that narrowed scope. It does not reopen or re-litigate the architecture — per the user's own instruction, the architecture phase is stable, and this ADR introduces no new subsystem.

## Decision

### Module and schema

Add `aurum_core.portfolio` — new schema `portfolio`, new least-privilege role `aurum_portfolio` (`SELECT, INSERT` only — no `UPDATE`/`DELETE`, matching every other schema-owning module's append-only discipline, docs/02 P-06/P-10). Two tables:

- `portfolio_registrations` — one immutable row per strategy admitted to the portfolio universe (`strategy_id` primary key, `registered_at`, optional `source_champion_id`/`source_research_unit_id` plain-string lineage references — no cross-schema foreign key, mirroring `edge_observations.challenger_id`'s existing plain-reference precedent — `instrument`, `asset_class`, `registered_by`). Never updated; retirement is recorded as an event, not a column change (current status is always derived from the latest matching event, mirroring `discovery`/`challenger`'s "current state is the latest event" pattern).
- `portfolio_events` — a generic, append-only, `kind`-discriminated log (`id`, `subject_id`, `kind`, `payload` JSONB, `recorded_at`), mirroring `discovery_events`/`challenger_events` exactly. Kinds used this milestone: `RETIRED`, `ALLOCATION_COMPUTED`, `DYNAMIC_TRIGGER_FIRED`, `CORRELATION_SNAPSHOT`, `CONCENTRATION_REPORT`, `HEALTH_REPORT`, `STRESS_TEST_REPORT`.

### Responsibility-to-module mapping (exactly the eleven items in the user's M24 scope)

| Deliverable | Module | Mechanism |
|---|---|---|
| Portfolio registry | `portfolio.registry` | Insert-only registration/retirement over `portfolio_registrations` + `RETIRED` events |
| Portfolio state | `portfolio.state` | Read model (`PortfolioSnapshot`) assembled from latest registrations + latest allocation/health events — a query, not a third source of truth |
| Strategy allocation | `portfolio.allocation` | Orchestrates registry (eligible strategies) + performance + budgeting + exposure + concentration into one `AllocationResult`, persisted as `ALLOCATION_COMPUTED` |
| Capital budgeting | `portfolio.budgeting` | Closed-form inverse-volatility weighting over `portfolio.performance`'s volatility figures; **no solver, no iteration, no ML** |
| Exposure calculation | `portfolio.exposure` | Net/gross sums over caller-supplied `risk.OpenExposure`-shaped positions — reuses `risk`'s own type, does not duplicate it |
| Correlation-aware allocation | `portfolio.correlation` | Exact-`Decimal` Pearson correlation (mirrors `discovery.feature_importance`'s own private `_pearson_correlation`, reimplemented locally for a different domain — daily-bucketed per-strategy R-multiple series from `edge.list_edge_observations`, not feature/outcome pairs) |
| Concentration limits | `portfolio.concentration` | Herfindahl–Hirschman Index over allocation weights, checked against a registered ceiling (PF-02) — **reported, not enforced**: no veto exists this milestone |
| Dynamic allocation triggers | `portfolio.triggers` | An explicit, closed `AllocationTrigger` vocabulary (`MANUAL`, `NEW_STRATEGY_REGISTERED`, `STRATEGY_RETIRED`, `SCHEDULED_REVIEW`) — reallocation runs **only** when a trigger fires, never continuously or on a timer of its own |
| Portfolio health scoring | `portfolio.health` | A composite score mirroring `edge.reports`' Robustness/Edge-Stability pattern one layer up (concentration + performance stability + correlation stability) |
| Portfolio stress testing | `portfolio.stress` | Reuses `research.robustness.bootstrap_confidence_interval`/Monte-Carlo drawdown resampling directly, over the portfolio-aggregated, allocation-weighted R-multiple series — same seeded-`SeededRng` discipline, no new randomness mechanism |
| Strategy performance aggregation | `portfolio.performance` | Reuses `edge.generate_edge_metrics`/`edge.generate_edge_report` per strategy; optionally blends `execution_analysis`'s cost-adjusted figures when a caller supplies `TradeExecutionRecord`s — never fabricates a figure neither module can support |

### New `registry.parameters` entries (continuing the FP-xx sequence; ADR-0012)

| Parameter | Display alias | Default | Rationale |
|---|---|---|---|
| FP-0026 | PF-01 `total_allocatable_risk_fraction` | 0.0025 | Deliberately equal to RSK-01's own default — with exactly one eligible strategy, inverse-volatility weighting assigns it weight 1.0 and the resulting budget is bit-identical to today's RSK-01-only behaviour (verified by test, see Consequences) |
| FP-0027 | PF-02 `max_portfolio_concentration_hhi` | 0.6 | Research default (unvalidated, same disclosure class as RSK-08/09/RP-xx); deliberately **breached today** by construction (any realistic v1 universe has one eligible strategy, HHI = 1.0) — reported, not enforced, and disclosed as such |
| FP-0028 | PF-03 `correlation_lookback_days` | 90 | Rolling window for the daily-bucketed correlation series |
| FP-0029 | PF-04 `min_observations_for_correlation` | 30 | Below this, correlation is `None`, never a fabricated coefficient (mirrors `discovery`'s "insufficient sample → `None`" discipline) |
| FP-0030 | PF-05 `health_score_min_observations` | 20 | Mirrors `edge.MIN_SAMPLE_SIZE_FOR_EDGE_METRICS`'s own disclosure pattern |
| FP-0031 | PF-06 `stress_test_resample_count` | 1000 | Matches `research.robustness`'s own existing default |

### The risk capital-budget injection point (the user's explicit integration requirement)

Reading `risk.evaluator.DeterministicRiskEvaluator` in full: the evaluator never reads `RSK-01` from the registry itself — it only ever reads `risk_profile.risk_per_trade_fraction` off the `RiskProfile` object its constructor is given (`evaluator.py` line 173). `risk.profile.research_risk_profile()` is simply *one* factory that happens to populate that field from `RSK-01`'s registry default. **The sizing arithmetic (`risk.sizing`, `risk.evaluator`) therefore requires zero changes.** The only addition is one small, pure, additive function:

```python
# risk/profile.py
def with_assigned_capital_budget(
    profile: RiskProfile, *, risk_per_trade_fraction: DecimalValue
) -> RiskProfile:
    return dataclasses.replace(profile, risk_per_trade_fraction=risk_per_trade_fraction)
```

`portfolio.budgeting` computes a `DecimalValue` per strategy and the caller passes it through this function before constructing the evaluator — the identical "explicit caller-supplied snapshot, never autonomously fetched" discipline `docs/08`'s `AccountState`/`PortfolioState` already established. **`risk` gains this one pure function and nothing else; `risk` does not import `portfolio`.** This is not a stylistic preference — it is structurally required: `portfolio` imports `challenger`/`research`/`edge`/`discovery`, all of which transitively reach `risk`/`pipeline`; if `risk` imported `portfolio` back, that would be a real import cycle. The one-directional shape (`portfolio → risk`, never the reverse) is therefore the only non-circular design, not merely the tidier one.

`pipeline` is **not** modified by this milestone — it is not one of the six integration points the user named, and wiring the coordinator's live call sequence to actually invoke `portfolio` before `risk` is deferred (consistent with ADR-0025's "foundation, not full activation" framing for M24). The integration is proven by a direct test (`test_portfolio_risk_integration.py`) that constructs a `RiskProfile` via `research_risk_profile()`, obtains a budget from `portfolio.budgeting`, applies `with_assigned_capital_budget`, and runs it through the unmodified `DeterministicRiskEvaluator` end to end.

### Import contract (real, added to `pyproject.toml` this milestone)

| Module | May import (direct) | Forbidden |
|---|---|---|
| `portfolio` | `common`, `registry` (PF-xx parameter versioning, mirrors `risk`'s own RSK-xx use), `risk` (type reuse: `OpenExposure`, `RiskProfile`; and the new `with_assigned_capital_budget` helper), `edge`, `challenger`, `discovery`, `execution_analysis`, `research` (robustness reuse only) — `allow_indirect_imports=True`, the same exception `discovery`'s own contract already needs, since `challenger`/`research`/`edge`/`discovery` all transitively reach `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/`audit` | everything else, directly — `api`, `ai_gateway`, `marketdata`, `intelligence`, `strategies`, `pipeline`, `signals`, `learning`, `shadow`, `paper`, `probability`, `feature_mining`, `knowledge_graph`, `meta_research` |

No existing module's import contract changes. `audit` is deliberately **not** imported (mirrors `discovery`/`edge`/`challenger`'s own "leaf research-layer module keeps its own append-only event log instead of the shared `audit` schema" precedent — `portfolio` is not yet part of the live pipeline-run correlation-ID chain, since `pipeline` is untouched this milestone).

### Explicitly out of scope (restated from the user's instruction, binding)

VaR/Expected Shortfall (PIE-07); portfolio-level veto (PIE-11); any live broker execution; any AI or ML component anywhere in `portfolio`; a continuous worker/scheduler; any Knowledge Graph table or event producer beyond the documented interface in `docs/41`. `portfolio.concentration`/`.exposure`/`.correlation`/`.health`/`.stress` **report only** — none can block, veto, or resize anything this milestone; only `portfolio.budgeting`'s output is consumed downstream, and only as a value a caller opts to apply.

## Consequences

- Exactly one existing file changes outside the new module: `risk/profile.py` gains one pure, additive function. `risk/evaluator.py` and `risk/sizing.py` are untouched, byte-for-byte.
- `docs/03` §2/§3/§4's `portfolio` rows move from PLANNED to implemented; `knowledge_graph`/`meta_research`/Research AI Governor rows remain PLANNED, untouched by this milestone.
- B-15 remains open and is not affected by this milestone: RSK-06 is still 1, so `portfolio.concentration`'s HHI is always at its maximum in any realistic v1 universe, and `portfolio.allocation`'s output is a foundation — a value ready to be consumed, not yet wired into any live decision path.
- New Alembic migration `0026`, additive only, same pattern as migration `0023` (discovery schema).
- Zero new third-party dependencies. Zero AI/LLM/ML anywhere in `portfolio`.

## Verification

Full suite (lint, typecheck, import-linter, tests) is run and reported in the Milestone 24 completion report. No commit is made per instruction.
