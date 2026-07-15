# ADR-0019 — Probability Decision Engine

| Field | Value |
|---|---|
| ADR ID | ADR-0019 |
| Status | **Approved** |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.probability` (no new schema); Milestone 18 |

## Context

`aurum_core.edge` (ADR-0017, Milestone 16; ADR-0018, Milestone 17) records every completed trade as an immutable observation and computes deterministic calibration/edge/robustness statistics over them, but stops short of one specific question the task brief for this milestone asks for directly: **given everything observed so far, what is the probability that a setup like this one wins, and how much should that number be trusted?** `edge.calibration` measures how well a *stated* probability matched reality; it does not itself produce a probability estimate from raw win/loss history the way a Bayesian model does, and no confidence-interval concept exists anywhere in `edge` today.

**Honesty check against the existing roadmap, done before writing any code** (mirroring ADR-0013/ADR-0014/ADR-0017's own precedent): `docs/05` §8's Documentation Completion Checklist names no "probability decision engine" deliverable, and AC-05-1's 21 mandated capability items have no such entry either. This milestone is therefore a genuinely new research capability, not a pre-existing roadmap item being activated.

**One requested conditioning dimension has no underlying data.** The task brief's CONDITIONAL PROBABILITIES section names "Risk Profile" alongside seven other dimensions. `EdgeObservation` (`docs/31` §3) carries no field identifying which `risk.profile.RiskProfile` was in effect for a given trade — `edge` never recorded one (Milestones 16/17 did not ask for it), and neither `edge` nor this new module has an import path to `risk`. This ADR's resolution: `probability.filters.group_by_risk_profile` accepts an optional caller-supplied resolver function; without one, every observation groups under `"unknown"` — an honest statement that this dimension is currently unavailable, mirroring the identical "explicit, caller-supplied, never autonomously fetched" precedent `edge.observations` already established for its own Smart-Money-Concept/ORB fields.

**Why not inside `edge` itself**: the task brief scopes this as a distinct engine ("Build the Probability Decision Engine... Create new module `aurum_core/probability/`"), and `edge`'s own module docstring already states its role precisely as recording observations and computing calibration/edge/robustness statistics — a Bayesian estimation layer with its own confidence-interval concept is a different kind of computation (inference over `edge`'s data, not a new fact about a single trade) that deserves its own home, the same shape of decision made four times before at similar inflection points (`shadow`, Milestone 12; `paper`, Milestone 13; `challenger`, Milestone 14; `edge` itself, Milestone 16).

## Decision

Add `aurum_core.probability` as a new module, owning **no new schema**.

**Responsibility**: reads `EdgeObservation` lists a caller already has (typically via `edge.list_edge_observations`) and computes a deterministic Beta-Binomial Bayesian win-probability posterior (`bayesian.py`), a confidence interval derived from it (`confidence.py`), and structured conditional/ranking reports (`reports.py`) — all built on top of `edge.metrics`/`edge.calibration`/`edge.evidence`'s own already-computed statistics, reused directly, never reimplemented (`calibration.py`/`statistics.py` are thin, disclosed re-export modules).

**Why no new schema/migration**: every function in this module is a pure reduction over an already-persisted `EdgeObservation` list, identical in shape to `edge.calibration`/`edge.metrics`/`edge.reports` themselves — none of which have a table of their own either (they read `edge.edge_observations` on demand). Inventing a schema, role, and migration for a module that persists nothing would be schema for its own sake; `docs/03` §3's schema-ownership table records `probability`'s owned schema as literally "none," the first module in this platform to make that disclosed choice.

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `probability` | `common`, `edge` (direct; `allow_indirect_imports = "True"` since `edge` itself transitively reaches `research`/`paper` and, through those, `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/`audit` — the identical structural exception `edge`'s own contract already needs for the identical reason) | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger` |

This is the first module in this platform to import `edge` — a read-only, one-directional dependency: `edge` is not modified to call into `probability`, and `probability` never writes anything back into `edge`'s schema (it has no database connection of its own at all). `edge`'s own contract comment is updated to record this (documentation only — no change to `edge`'s own computation).

**A genuine interface-completeness gap found and fixed while designing this module**: `edge/__init__.py` (the module's own declared public interface, "import from here, not the submodules directly") never re-exported `edge.evidence` (`grade_edge_metrics`, `grade_calibration_report`, `EvidenceStatus`, `GradedMetrics`) or the Milestone 17 additions to `edge.reports` (`compute_strategy_dependency_report`, `compute_setup_dependency_report`, `compute_orb_type_dependency_report`, `compute_confidence_bucket_dependency_report`, `compute_sample_size_report`, `SampleSizeReport`) — an oversight left over from Milestone 17's own verification, not a behaviour change. Fixed as part of this milestone so `probability` (and any future consumer) reads `edge` exclusively through its declared public interface, never by reaching into a submodule directly. No computation inside `edge` changed.

**No AI, no ML, no randomness anywhere in this module** — the Beta-Binomial posterior mean/variance and the confidence interval are well-known, closed-form, deterministic formulas computed in exact `Decimal` arithmetic (ADR-0003/ADR-0010); no float conversion, no numerical optimisation, no Beta-quantile root-finding, and no seeded Monte Carlo (which `research.robustness` uses elsewhere in this platform for a genuinely different purpose) occurs anywhere in this module's computation path.

## Consequences

- `docs/03` §2's Mermaid module map gains a `PROBABILITY` node with exactly one outgoing arrow, into `EDGE`, and no incoming arrow from any node — a read-only leaf, one hop further out than `edge` itself.
- No new Alembic migration, schema, or database role is created by this milestone — `alembic heads` is unchanged from Milestone 17's `0022`.
- `import-linter` gains one new contract: `probability may not directly import anything beyond common/edge` (19 contracts total).
- **"Risk Profile" conditioning has no real data source today** (see Context) — documented honestly in `docs/32` §6.7 and this module's own README, not silently worked around with an invented field.
- **"Expected Drawdown" is the historical maximum drawdown actually observed** (`edge_metrics.max_drawdown`), not a simulated forward-looking distribution — a genuine Monte Carlo drawdown distribution exists elsewhere in this platform (`research.robustness.monte_carlo_trade_order_drawdown`) but requires seeded randomness this module's own task brief explicitly forbids ("No probabilistic randomness").
- This milestone builds **no optimisation engine, no automatic parameter tuning, no automatic promotion, and no strategy-logic change of any kind** — `probability` is a read-only statistical inference layer. Nothing in this platform's existing research → validation → shadow → paper → challenger → edge pipeline is bypassed, modified, or reordered by this ADR.
- Future live-execution or AI-plane work remains entirely out of `probability`'s reach by construction (no import path to `api`/`ai_gateway`/`signals`/`pipeline`/`risk`/any live-adjacent module) — the same structural, not merely documented, guarantee `shadow`/`paper`/`challenger`/`edge` already provide for their own domains.
