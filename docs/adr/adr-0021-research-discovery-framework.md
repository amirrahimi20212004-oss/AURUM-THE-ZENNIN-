# ADR-0021 — Research Discovery Framework (Alpha Laboratory)

| Field | Value |
|---|---|
| ADR ID | ADR-0021 |
| Status | **Approved** |
| Date | 2026-07-16 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.discovery`, new schema `discovery`; Milestone 20 |

## Context

Milestones 16–19 built an evidence-and-analytics stack over already-completed trades: `edge` (observation recording and calibration), `probability` (Bayesian win-probability estimation), `execution_analysis` (cost attribution). Every one of these consumes trades that *already happened*, produced by a strategy that already exists. Nothing in this platform, before this milestone, is the place where a genuinely new idea — a feature nobody has computed yet, a hypothesis nobody has tested yet — is scientifically evaluated *before* it becomes part of a strategy at all. `challenger` (ADR-0015) governs promotion of an *existing* strategy's *parameter* variations; it has no concept of an untested feature or an unproven hypothesis category. This milestone's task brief asks for exactly that missing layer: "the laboratory used to discover whether an idea actually contains predictive information."

**Honesty check against the existing roadmap, done before writing any code** (mirroring ADR-0015/0017/0018/0019/0020's own precedent): `docs/05` §8's Documentation Completion Checklist names no "research discovery framework" or "alpha laboratory" deliverable, and AC-05-1's 21 mandated capability items have no such entry either. This is a genuinely new analytical capability, not a pre-existing roadmap item being activated.

**Why not an existing module**:

- `research` (§3): owns hypothesis registration, the experiment tracker, the backtest engine, and the validation/promotion gates for **strategies that already exist and produce trades**. It has no concept of a feature-importance statistic computed over generic caller-supplied samples, no concept of an instrument-class scope, and no eight-stage discovery-specific promotion lifecycle. Reused directly wherever its own primitives already fit (walk-forward, bootstrap, hypothesis identity) rather than duplicated.
- `challenger` (§3, ADR-0015): governs promotion of a strategy's own parameter variations — a materially different, later-stage concern than "does this feature contain any information at all." `discovery` sits conceptually *before* `challenger` in the research pipeline: an idea must survive discovery before it is ever worth encoding as a strategy parameter a challenger could vary.
- `edge`/`probability`/`execution_analysis` (§3, ADR-0017/0019/0020): all three are schema-less analytical layers over *already-completed trades*. `discovery` genuinely needs to persist new, standalone entities — hypothesis-level research units with their own promotion lifecycle — that exist independently of any trade ever being executed. This is architecturally closer to `challenger`'s own two-tier persistence (structured immutable records + a generic append-only event log) than to `probability`/`execution_analysis`'s schema-less precedent.

A dedicated module owning its own schema is the same shape of decision made five times before at similar module-map inflection points: `shadow` (Milestone 12), `paper` (Milestone 13), `challenger` (Milestone 14), and `edge` (Milestone 16) were each added as new schema-owning modules when an existing module's boundary didn't fit the new responsibility.

## Decision

Add `aurum_core.discovery` as a new module, owning a new schema `discovery`.

**Responsibility**: registers `ResearchUnit` records (a hypothesis under evaluation, referencing `research.hypotheses` for its underlying causal-mechanism identity rather than duplicating it — §3.1 of `docs/34`); evaluates generic, caller-supplied `FeatureExperiment`s via eight deterministic feature-importance statistics (Information Coefficient, Mutual Information, Conditional Expectancy, Bin Analysis, Feature Stability, Regime Dependence, Time Stability, Cross-Instrument Stability — none of them machine-learning methods); runs a nine-method Validation Framework (Training, Validation, Walk-forward, Holdout, Permutation testing, Bootstrap analysis, Cross-regime, Cross-instrument, Cross-timeframe), explicitly reporting why any method could not be run; produces a fifteen-field Evidence Report with evidence grading reused directly from `edge.evidence`; and enforces an eight-stage, human-gated Promotion Workflow (`draft → backtested → validated → shadow → candidate → approved → archived`, with `rejected` a terminal branch from any pre-`approved` stage).

**Never generates a trading signal, never executes anything, never modifies strategy logic, never starts a shadow or paper session, and never promotes a research unit automatically.**

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `discovery` | `common`, `research` (direct — hypothesis registration, walk-forward windows, bootstrap confidence intervals, `SeededRng` conventions), `edge` (direct — evidence-grading reuse only; `allow_indirect_imports = "True"`, since both `research` and `edge` themselves legitimately reach much of the rest of the platform transitively) | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability`, `execution_analysis` |

Rationale for each permitted import:
- `research` — `research.hypotheses.register_hypothesis` for the underlying hypothesis identity (`unit_id` **is** the `hypothesis_id`, one identity, never two ids that could drift apart); `research.walkforward.generate_walk_forward_windows` and `research.robustness.bootstrap_confidence_interval` reused directly by the Validation Framework rather than reimplemented a third time.
- `edge` — reusing `edge.evidence.evaluate_evidence_status` (the identical SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE grading logic `probability`/`execution_analysis` already reuse) rather than reimplementing it a fourth time. This module does not consume `EdgeObservation` fields directly.

**Explicitly forbidden `shadow`/`paper`/`challenger`/`probability`/`execution_analysis`**: this module never launches a shadow or paper session — the `"shadow"` promotion status is a recorded label only, mirroring `challenger.eligibility`'s own "structural readiness check, never starts a session" precedent. It has no reason to import `challenger` (a later-stage, strategy-parameter concern), or `probability`/`execution_analysis` (both consume already-completed trades; `discovery` evaluates unproven ideas that may never produce one).

**No module may import `discovery`.** It is a leaf laboratory, never a dependency of anything downstream — the identical reasoning `challenger`'s own ADR-0015 already gave.

**Schema ownership** (added to `docs/03` §3):

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `discovery` | Research Discovery Framework: research-unit registration, feature-importance evaluation, nine-method validation framework, evidence reporting, eight-stage promotion lifecycle | `discovery` | research_units (immutable), discovery event log (append-only) | Never generates a signal, never executes, never modifies strategy logic, never starts a shadow/paper session, never promotes automatically. No imports beyond `common`/`research`/`edge`; no module imports `discovery` |

**Instrument scope is a stated architectural constraint of this ADR**: Version 1 supports only Forex, Metals, Indices (`discovery.vocabulary.ALL_INSTRUMENT_CLASSES`) — no Stocks/Equities/ETFs/Options/Crypto-specific logic exists anywhere in this module. Every function treats an instrument class as an opaque validated label; adding a fourth class later is a new literal value and frozenset entry, never a refactor.

## Consequences

- `docs/03` §2's Mermaid module map gains a `DISCOVERY` node (imports `RES`, `EDGE`; produces no arrow into any other node).
- A new Alembic migration (`0023`) creates schema `discovery`, its own least-privilege Postgres role (`aurum_discovery`, docs/02 P-10, SELECT/INSERT only) and its two tables — additive only, touches no other module's schema.
- `import-linter` gains one new contract: `discovery may not directly import anything beyond common/research/edge` (21 contracts total).
- **A new statistical primitive this platform did not previously have**: permutation testing (`discovery.validation.run_permutation_test`), seeded via `common.rng.SeededRng` — distinct from `research.robustness`'s own Monte Carlo trade-order reshuffling (which perturbs *order* for a drawdown statistic, never sample *labels* for a significance test). `common.rng.SeededRng` itself is unchanged.
- **Two metrics formulas this platform did not previously name are introduced, disclosed as this module's own definitions**: "Martin Ratio" (expectancy ÷ Ulcer Index, `discovery.metrics.compute_martin_ratio`) and the Evidence Report's "Confidence Score"/"Feature Drift" composites — mirroring the same disclosed-non-standard treatment `edge.metrics`'s own composite scores already received in Milestone 16.
- No prior module's behaviour changes: `research.hypotheses`, `research.walkforward`, `research.robustness`, `edge.evidence` are all reused by direct, unmodified call — this ADR adds a new *caller*, never a revision of any of them.
- This milestone builds no AI, no machine-learning feature-importance method, no strategy, and no live-execution or shadow/paper capability of any kind — `discovery` is a read/write analytical-and-registration layer confined entirely to its own schema, reachable by nothing downstream.
- No blocker is resolved by this ADR — `discovery` is a net-new capability, not a fix to an existing one.
