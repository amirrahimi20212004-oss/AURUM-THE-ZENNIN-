# /docs/42-portfolio-intelligence-engine.md

# Project Aurum — Portfolio Intelligence Engine (Milestone 24)

| Field | Value |
|---|---|
| Document ID | DOC-42 |
| Status | APPROVED-DRAFT (new, Milestone 24; ADR-0026; implements the M24 slice of `docs/41` §3, narrowed by explicit user instruction — see §2 Non-Goals) |
| Module home | `aurum_core.portfolio`; owns schema `portfolio`, role `aurum_portfolio` |
| Amends | `docs/03` §2/§3/§4 (`portfolio` moves PLANNED → implemented); `docs/09` (new §10, budget-injection contract) |

Conventions: P-xx (DOC-02), PIE-xx (`docs/41` §3.2), PF-xx (`registry.parameters` display aliases, this document §5), RSK-xx (`docs/09`).

---

## 1. Purpose and Honesty Statement

Aurum no longer sizes and vetoes trades for a single strategy in isolation — it manages an adaptive research portfolio. The Portfolio Intelligence Engine is the deterministic system responsible for allocating capital across every currently-registered, currently-championed strategy while respecting portfolio-level concentration and exposure. **This is not a broker execution engine, not an AI module, and not machine learning** — every computation below is closed-form or a direct, seeded reuse of infrastructure this platform already has (`research.robustness`). No solver, no iteration-to-convergence, no gradient, no LLM call, anywhere in this package.

**What this milestone is not.** It is not the full Portfolio Intelligence Engine `docs/41` §3 describes. Aggregate VaR/Expected Shortfall (PIE-07) and the portfolio-level veto (PIE-11) are explicitly excluded — both remain blocked on B-15 (`docs/01` §7): RSK-06 (`max_simultaneous_positions`) is still 1, so no more than one position can ever actually be open concurrently regardless of what this module computes. Every capability below is a **foundation**: it computes and records real, correct numbers today, and is ready to be consumed by a future milestone that revisits B-15 and wires a live call path through `pipeline`. `pipeline` itself is untouched this milestone.

## 2. Scope and Non-Goals

**In scope (the eleven M24 deliverables, verbatim from the approving instruction):** portfolio registry, portfolio state, strategy allocation, capital budgeting, exposure calculation, correlation-aware allocation, concentration limits, dynamic allocation triggers, portfolio health scoring, portfolio stress testing, strategy performance aggregation.

**Explicitly out of scope:** VaR/Expected Shortfall; the portfolio-level veto; live broker execution; AI; machine learning; a continuous worker/scheduler; any Knowledge Graph table or event producer (only the documented interface `docs/41` §4 anticipates exists, and nothing in this package emits to it — that arrives at Milestone 27). No subsystem beyond `portfolio` itself is introduced — this document does not revisit or expand ADR-0025's architecture.

## 3. Data Model

### 3.1 `portfolio_registrations` (insert-only)

One immutable row per strategy admitted to the portfolio universe: `strategy_id` (primary key), `registered_at`, `instrument`, `asset_class`, `registered_by`, optional `source_champion_id` and `source_research_unit_id` (plain-string lineage references into `challenger`/`discovery` — no cross-schema foreign key, mirroring `edge_observations.challenger_id`'s existing plain-reference precedent exactly). Never updated. Re-registering the same `strategy_id` with identical fields is an idempotent no-op read (mirrors `registry.ensure_parameter`); with different fields it raises — a registration is a fact, not a mutable row.

### 3.2 `portfolio_events` (append-only, `kind`-discriminated)

Mirrors `discovery_events`/`challenger_events` exactly: `id` (bigint, autoincrement), `subject_id`, `kind`, `payload` (JSONB), `recorded_at`. Kinds this milestone: `RETIRED`, `ALLOCATION_COMPUTED`, `DYNAMIC_TRIGGER_FIRED`, `CORRELATION_SNAPSHOT`, `CONCENTRATION_REPORT`, `HEALTH_REPORT`, `STRESS_TEST_REPORT`. A strategy's current status (`active`/`retired`) is always derived from the latest matching event, never a mutable column (P-06).

## 4. Modules

| File | Responsibility | PIE mapping |
|---|---|---|
| `registry.py` | Register/retire strategies; list currently-active registrations | Portfolio registry |
| `state.py` | `PortfolioSnapshot` — a read model assembled from the latest registrations + latest allocation/health events; never a second source of truth | Portfolio state |
| `performance.py` | Per-strategy performance aggregation, reusing `edge.generate_edge_metrics`/`generate_edge_report`; optional cost-adjusted blend via caller-supplied `execution_analysis.TradeExecutionRecord`s | Strategy performance aggregation |
| `exposure.py` | Net/gross exposure by instrument/direction over caller-supplied `risk.OpenExposure`-shaped positions | Exposure calculation |
| `correlation.py` | Exact-`Decimal` Pearson correlation over daily-bucketed per-strategy R-multiple series from `edge.list_edge_observations` | Correlation-aware allocation |
| `concentration.py` | Herfindahl–Hirschman Index over allocation weights, checked (reported, not enforced) against PF-02 | Concentration limits |
| `budgeting.py` | Closed-form inverse-volatility weighting → per-strategy `risk_per_trade_fraction` | Capital budgeting |
| `triggers.py` | Closed `AllocationTrigger` vocabulary; reallocation runs only when a trigger fires | Dynamic allocation triggers |
| `allocation.py` | Orchestrates registry + performance + budgeting + exposure + concentration into one recorded `AllocationResult`. Accepts an optional `strategy_ids` scope (defaults to every active registration) -- mirrors `health.py`/`stress.py`'s own caller-specified scope | Strategy allocation |
| `health.py` | Composite portfolio health score (concentration + performance stability + correlation stability) | Portfolio health scoring |
| `stress.py` | Reuses `research.robustness` seeded bootstrap/Monte-Carlo drawdown over the allocation-weighted portfolio R-multiple series | Portfolio stress testing |
| `parameters.py` | Registers PF-01…PF-06 via `registry.parameters` (ADR-0012), mirrors `risk.profile`'s own RSK-xx registration block | — |
| `models.py`, `db.py` | ORM + engine/session, mirrors `discovery`/`edge` exactly | — |

## 5. Parameters (PF register, `registry.parameters`)

| ID | Name | Default | Note |
|---|---|---|---|
| PF-01 | `total_allocatable_risk_fraction` | 0.0025 | Equal to RSK-01's own default by construction — see §7 |
| PF-02 | `max_portfolio_concentration_hhi` | 0.6 | Research default, unvalidated; breached today by construction (§8) |
| PF-03 | `correlation_lookback_days` | 90 | Rolling daily-bucket window |
| PF-04 | `min_observations_for_correlation` | 30 | Below this, correlation is `None`, never fabricated |
| PF-05 | `health_score_min_observations` | 20 | Mirrors `edge.MIN_SAMPLE_SIZE_FOR_EDGE_METRICS` |
| PF-06 | `stress_test_resample_count` | 1000 | Matches `research.robustness`'s own default |

## 6. Capital Budgeting Formula (PIE-04/05/06 — closed-form only)

For the set of currently-active, currently-championed, eligible strategies `S`, each with a volatility figure `σ_i` (population standard deviation of that strategy's realised R-multiples, via `portfolio.performance`):

```
w_i = (1 / σ_i) / Σ_{j∈S} (1 / σ_j)          # inverse-volatility weight
risk_per_trade_fraction_i = PF-01 × w_i       # capital budget assigned to strategy i
```

A strategy with fewer than PF-05's minimum observations, or zero/undefined volatility, falls back to an equal weight among the strategies in that same fallback set (never a divide-by-zero, never a fabricated volatility). **With exactly one eligible strategy, `w_i = 1` and `risk_per_trade_fraction_i = PF-01 = RSK-01`'s own default value — allocation is bit-identical to today's single-strategy behaviour.** This identity is asserted directly by test (§9) and is the anchor that proves this milestone changes no existing behaviour by default.

No mean-variance optimisation, no quadratic programming, no iterative solver is used (PIE-06: "explicitly closed-form only... until an ADR justifies otherwise") — inverse-volatility weighting is the entire allocation method for Milestone 24.

**Correlation-aware adjustment (PIE-01).** After inverse-volatility weighting, each strategy's weight is scaled down by its own average *positive* pairwise correlation with every other eligible strategy (anti-correlation is clamped to zero penalty, never rewarded), then the vector is renormalised to sum to 1 again — one pass, no iteration to convergence (`portfolio.budgeting.apply_correlation_adjustment`). With fewer than two eligible strategies there are no pairs, the adjustment is a no-op, and the single-strategy identity above still holds exactly.

## 7. The Risk Capital-Budget Injection Point

`risk.evaluator.DeterministicRiskEvaluator` already reads `risk_profile.risk_per_trade_fraction` off whatever `RiskProfile` its constructor is given — it does not read `RSK-01` itself. `risk.profile.research_risk_profile()` is one factory that happens to populate that field from the registry default. This milestone adds exactly one pure, additive function to `risk.profile`:

```python
def with_assigned_capital_budget(
    profile: RiskProfile, *, risk_per_trade_fraction: DecimalValue
) -> RiskProfile:
    return dataclasses.replace(profile, risk_per_trade_fraction=risk_per_trade_fraction)
```

A caller obtains a budget from `portfolio.budgeting`, applies it via this function, and passes the resulting `RiskProfile` into the unmodified `DeterministicRiskEvaluator` — the same "explicit, caller-supplied snapshot" discipline `docs/08`'s `AccountState`/`PortfolioState` already established. **The sizing formula itself (`risk.sizing`, `risk.evaluator`) is unchanged.** `risk` does not import `portfolio` — this is structurally required, not stylistic: `portfolio` imports `challenger`/`research`/`edge`/`discovery`, all of which transitively reach `risk`; a `risk → portfolio` import would be a genuine cycle. `pipeline` is not modified this milestone — no live call site invokes this path yet (deferred, ADR-0026).

## 8. Concentration, Exposure, Correlation, Health, Stress — Report, Never Enforce

None of `portfolio.concentration`/`.exposure`/`.correlation`/`.health`/`.stress` can block, veto, resize, or reject anything this milestone — there is no portfolio veto (PIE-11 excluded). Each computes and persists (or returns) a report. **Concentration in particular is expected to read as breached today**: any realistic Version-1 universe has at most one active, championed strategy (`docs/01` §3.4: "no strategy rules exist yet," B-07 open), so the Herfindahl index is always exactly 1.0 — above PF-02's 0.6 ceiling by construction. This is disclosed, not hidden: it is the direct, honest consequence of B-15, and the report field exists precisely so that the day a second strategy is champion-eligible, the exact same code correctly reports a lower, real concentration figure without any change.

## 9. Testing and Verification

Unit tests cover each module's pure functions (budgeting weight arithmetic, HHI, Pearson correlation edge cases — including the documented `None`-on-insufficient-sample behaviour). Integration tests cover: registration → allocation → `ALLOCATION_COMPUTED` event persistence; the single-strategy identity in §6; the full `portfolio.budgeting` → `risk.with_assigned_capital_budget` → `DeterministicRiskEvaluator` path end to end; schema/role grant audit (`test_portfolio_schema_grants.py`); migration idempotency (`test_portfolio_migration.py`).

## 10. Import Contract

`portfolio` may import (direct): `common`, `registry`, `risk`, `edge`, `challenger`, `discovery`, `execution_analysis`, `research` (`allow_indirect_imports=True`, same precedent as `discovery`'s own contract). Forbidden, directly: everything else — `api`, `ai_gateway`, `marketdata`, `intelligence`, `strategies`, `pipeline`, `signals`, `learning`, `shadow`, `paper`, `probability`, `feature_mining`, `knowledge_graph`, `meta_research`. No existing module's contract changes; no module imports `portfolio` back.

## 11. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §3 Data model | Migration `0026` | T-SCHEMA (grants), migration idempotency |
| §6 Budgeting | `docs/09` §10 (new) | Unit + single-strategy-identity test |
| §7 Risk injection | `risk/profile.py` (additive) | Integration test, `risk.sizing`/`.evaluator` unchanged (diff-free) |
| §8 Reports | `docs/41` §9 item 1 (B-15) | Unit tests asserting the disclosed HHI-breach-by-construction behaviour |

---
*End of DOC-42.*
