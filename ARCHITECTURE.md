# Project Aurum — Architecture

This document describes how Aurum is structured today: its major
subsystems, how they interact, where new capability plugs in, and
which boundaries are stable versus still evolving. It is a synthesis,
not a replacement — the normative, versioned specification remains
[`docs/03-system-architecture.md`](docs/03-system-architecture.md)
(structure), [`docs/02-engineering-principles.md`](docs/02-engineering-principles.md)
(rules and enforcement), and each numbered `docs/NN-*.md`/ADR pair for
a specific subsystem. Where this document and a numbered doc disagree,
the numbered doc governs. See [`VISION.md`](VISION.md) for why, and
[`ROADMAP.md`](ROADMAP.md) for what's next.

## 1. Architectural style

Aurum is a **modular monolith**: one Python 3.12+/FastAPI deployable
(`aurum_core`) containing over forty strictly bounded modules, a
separate Next.js frontend, and an **AI Agent Plane** reachable only
through the `ai_gateway` module. Every module boundary is enforced
mechanically — by import-linter contracts in CI, and by one Postgres
schema plus one least-privilege database role per schema-owning
module — not by convention or code review alone
([`docs/02`](docs/02-engineering-principles.md) P-09, P-10). This is a
deliberate choice, not a placeholder for "microservices later": one
deployable keeps the deterministic core simple to reason about and
replay, and the same enforcement mechanism that makes today's
boundaries safe is exactly what would make later service extraction
safe too, if that is ever needed
([`docs/03`](docs/03-system-architecture.md) §1). Orchestration inside
the deployable is a persisted, synchronous state machine per
candle-close; adopting a durable workflow engine (Temporal) is an
explicit, deferred decision gate, not assumed
([`docs/01`](docs/01-vision-and-scope.md) PD-11).

## 2. Two planes

Every module in Aurum sits on exactly one of two planes, and the
boundary between them is the single most important structural fact
about the system:

- **The deterministic plane** (`aurum_core`'s ~40 non-`ai_gateway`
  modules): every number — price, indicator, size, risk check,
  statistic, ranking, score — is computed here, by versioned code,
  given identical inputs producing identical outputs, always
  ([`docs/02`](docs/02-engineering-principles.md) P-01).
- **The AI Agent Plane** (`ai_gateway`, not yet implemented — see
  [`ROADMAP.md`](ROADMAP.md) Track 1, a deliberately non-blocking
  parallel track, not a Version 1.0 gate): every LLM interaction —
  explanation, objection, summarisation, classification, hypothesis
  proposal, user communication — lives here, and *only* here.

No numeric field in any AI-writable schema flows into a decision path.
`ai_gateway` cannot be imported by `risk`, `strategies`, any `pipeline`
decision step, or `signals`; nothing on the deterministic plane can be
made to depend on a model's output for a number
([`docs/02`](docs/02-engineering-principles.md) P-04). This boundary
is why the system can add AI capability indefinitely without ever
widening what an AI agent is structurally capable of touching.

## 3. Major subsystems

Grouped by role, not by build order. Every module listed is real code
in the repository today; "planned" is called out explicitly where it
applies.

### 3.1 Live trading spine (Version 1 substrate)

`marketdata` (ingest, candles, integrity, sessions, spread) →
`intelligence` (feature engine, regime classification, market
structure, levels, calendar) → `pipeline` (the Ultron Coordinator —
the deterministic state machine every candle-close decision runs
through) → `strategies` (the framework plus, eventually, four
independent strategy modules — none implemented yet, blocked on
`docs/01` B-07) → `risk` (the Risk Engine — a structural, unbypassable
veto) → `signals` (publisher, trade-state machine) → `learning`
(outcome tracking, health, drift). This is the chain Version 1's own
scope (`docs/01` §3) is built from; most of its substrate exists, but
no strategy has real rules yet.

**Two non-live execution modes already drive this identical chain,
today**, both already built and both directly relevant to validating a
strategy *before* it risks real capital: `shadow` (Milestone 12 —
observes the real live pipeline with real-time data, `RealClock`,
never publishes) and `paper` (Milestone 13 — a simulated brokerage and
portfolio ledger driven by `SimulatedClock`, so it can run against
already-ingested historical data with no live feed at all). Neither
requires the dashboard, auth, or alerting layer to produce a real
result — see [`ROADMAP.md`](ROADMAP.md)'s Paper Trading Validation
milestone.

### 3.2 Research & validation substrate

`research` (backtester, replayer, experiments, five subpackages:
`edge_lifecycle`, `opportunity_ranking`, `autonomous_orchestrator`,
`explainability`, `validation_science`), `discovery` (research units,
feature experiments, promotion lifecycle), `feature_mining`
(research-quarantined feature computation), `challenger`
(champion/challenger validation orchestration), `edge` (trade
observations, calibration, edge metrics), `probability` (Bayesian win
probability), `execution_analysis` (cost/edge attribution),
`relationship_discovery`, `hypothesis_engine`,
`validation_evidence_engine`, `monte_carlo_scenario_engine`,
`behavioural_finance`, `market_universe`, `research_registry`,
`strategy_evolution`, `alpha_discovery`, `research_orchestrator`,
`research_scheduler`, `analytics` (plus four quantitative subpackages:
`correlation`, `cointegration`, `lead_lag`, `regime`). This is the
largest single cluster in the platform — the machinery that lets a
hypothesis become evidence, and evidence become a validated,
versioned, promotable artefact.

### 3.3 Portfolio & decision layer

`portfolio` (registry, allocation, budgeting, exposure, correlation,
concentration, health, stress — no VaR/ES or portfolio-level veto yet,
`docs/01` B-15), `portfolio_intelligence` (a second, unrelated
portfolio-recommendation module — see §6 for why the name overlap is
deliberate and disambiguated), `decision_engine`, `capital_allocation`,
`risk_governance`, `decision_authorization`. Together these turn
validated research opportunities into capital-allocation
recommendations and authorization decisions, independent of and
downstream from the research substrate above.

### 3.4 Operator layer

`operator` (operator-facing aggregation: `operator_intelligence`,
`daily_planning`, `daily_briefing`) — a pure, read-only presentation
layer over every already-governed subsystem above. It never forms a
market opinion of its own; it reports what the rest of the platform
has already decided.

### 3.5 Knowledge & reasoning substrate

`edge_intelligence` (full edge lifecycle: measurement, health, decay,
lifecycle recommendations), `hypothesis_generation` (autonomous
hypothesis proposal — generates, never promotes), `validation_
intelligence` (statistical validation of a hypothesis into edge
evidence), `research_intelligence` (opportunity discovery from
observations and documents), `domain_models` (generic deterministic
system modelling infrastructure), `symbolic_reasoning` (a
domain-agnostic, Datalog-shaped inference engine), `knowledge_graph_
engine` (a deterministic, domain-agnostic semantic graph — distinct
from the older, financial-domain `knowledge_graph`), `causal_
reasoning` (deterministic dependency/intervention/counterfactual
reasoning). This is the newest and most abstract cluster: each module
is deliberately domain-agnostic infrastructure, shipping no concrete
financial content of its own, so future modules can build real
capability on top of a substrate that was never coupled to one
specific use case.

### 3.6 Execution graph substrate

`decision_graph` — an explicit, rule-based graph execution engine
(states, transitions, an immutable/hashed/versioned execution plan,
deterministic recovery, a full replay/provenance/explainability/
reporting/visualization layer) that replaces implicit "whatever
happens next" control flow. Currently wired as an optional execution
backend for `research_orchestrator` only. This is the platform's
designated **future backbone**: every future intelligence module —
forecasting, Monte Carlo, portfolio optimization, risk scoring,
strategy evaluation, the final trading decision, and eventually
`pipeline.UltronCoordinator` itself — is meant to migrate onto it (see
§7 and [`ROADMAP.md`](ROADMAP.md) Track 2 — deliberately deferred past
Version 1.0, not a gate on it).

### 3.7 Platform services

`common` (event bus, clocks, typed time — the one module every other
module may depend on), `registry` (versions, configs), `audit`
(append-only log), `api` (REST + WebSocket, never imports a
schema-owning module's models directly), `ai_gateway` (the sole LLM
egress point — not yet implemented).

## 4. How they interact

- **Event-driven, not request-driven, at the core.** `common`'s event
  bus is the backbone of the live trading spine; a dual-clock design
  (`RealClock`/`SimulatedClock`) is what makes backtest and live share
  literally the same strategy/risk code path
  ([`docs/02`](docs/02-engineering-principles.md) P-03).
- **`MarketView` is the only data-access path** for strategy/indicator
  code — constructed by the pipeline with a hard upper time bound, so
  look-ahead bias is structurally excluded rather than merely tested
  against ([`docs/02`](docs/02-engineering-principles.md) P-02).
- **Imports are one-directional by convention, mechanically enforced.**
  The general rule established across the research/knowledge substrate
  (§3.2, §3.5) is: a new module may import already-existing upstream
  modules, never the reverse. `decision_graph` (§3.6) is the one
  deliberate inversion so far — `research_orchestrator` (existing) was
  granted permission to import it (new), never the other way — because
  extending an existing consumer, not shipping new standalone
  infrastructure, was the explicit design goal for that milestone.
- **Schema ownership mirrors module ownership.** Every schema-owning
  module reads and writes only its own tables; cross-module access
  goes through the owning module's own public interface, never a
  shared table or a foreign schema read
  ([`docs/02`](docs/02-engineering-principles.md) P-10). Several
  modules are deliberately schema-less (pure computation over another
  module's already-persisted facts) — this is a considered choice
  disclosed per-module, not an oversight.
- **The Knowledge Graph is a read-only projection, never a decision
  input.** It exists to be read by humans and future research
  processes; no module ever imports it for a live or research
  decision — the same structural guarantee P-04 gives AI outputs,
  applied to a different actor.

## 5. Extension points

Aurum grows almost entirely through **Protocol-typed seams** —
narrow, structurally-typed interfaces with zero or a small number of
concrete implementations shipped alongside them, wired through
dependency injection. This is the mechanism, not merely a pattern, by
which 39+ modules have been added without modifying an existing one:

| Seam | Where | Purpose |
| --- | --- | --- |
| `StateHandler` / `VerificationCheck` | `decision_graph` | Every graph node's real work; every pre-final-recommendation gate |
| `ResearchProvider` | `research_intelligence` | External research document ingestion, zero concrete implementations shipped |
| `Equation.evaluator` / `Constraint.checker` | `domain_models` | A future domain-specific milestone supplies real formulas; this package ships none |
| `KnowledgeSource` | `symbolic_reasoning` | What every reasoning algorithm depends on, never the concrete `KnowledgeBase` |
| `GraphStore` | `knowledge_graph_engine` | What every consumer depends on, never the concrete `KnowledgeStore` |
| `CausalStore` / `ReasoningSource` / `ExplanationRenderer` | `causal_reasoning` | The stable surface a future `domain_models` migration depends on |
| `ResearchJobExecutor` | `research_scheduler` | The seam future research engines plug real execution into |
| `HistoricalMarketDataAdapter` | `marketdata` | Vendor replaceability behind a stable interface (`docs/01` PD-09) |
| One-directional `adapters/*` modules | `causal_reasoning`, others | Bridge an upstream module's shape into a downstream one without either importing the other back |

New capability should almost always mean: **implement a seam, don't
modify the module that defines it.** A module needing to reach across
a boundary that has no seam yet is a signal to add one, not to import
around it.

## 6. Stability boundaries

**Stable — changing these requires an ADR with a written migration
note, per [`docs/02`](docs/02-engineering-principles.md) §3:**
- P-01 through P-14 (`docs/02`) and the import-boundary matrix
  (`docs/03` §4) — the whole platform's safety net.
- Every schema-owning module's own schema/role pairing, once shipped.
- `decision_graph`'s own core engine shape (states, transitions,
  immutable plan, recovery ladder) — a designated long-lived backbone,
  not a milestone-scoped experiment.
- The two-plane boundary (§2) itself.

**Deliberately still evolving — expect change without an ADR being a
surprise:**
- Strategy content (nothing exists yet; blocked on `docs/01` B-07).
- `portfolio`'s VaR/Expected Shortfall and portfolio-level veto
  (`docs/01` B-15 — genuinely unresolved, not merely unscheduled).
- The AI Agent Plane (`ai_gateway`) — unimplemented; its own I/O
  schemas doc does not exist yet.
- The Temporal-vs-state-machine orchestration decision (`docs/01`
  PD-11) — explicitly deferred to a dedicated future gate.
- Which future modules migrate onto `decision_graph` and in what
  order (`ROADMAP.md` Track 2 is a proposal, not a commitment).

**Naming collisions are resolved by disambiguation, never by
renaming or removing the earlier module.** Where two modules'
names or concepts genuinely overlap (`portfolio` vs.
`portfolio_intelligence`; `knowledge_graph` vs. `knowledge_graph_
engine`; `aurum_core.edge` vs. `research.edge_lifecycle`), the
resolution is recorded in that module's own ADR Context section, and
both modules keep operating — the platform has never merged or
deleted a module to resolve a naming collision.

## 7. Design principles

The full, binding statement is [`docs/02`](docs/02-engineering-principles.md);
this is the architectural "so what" for each:

- **P-01 Determinism** → replay is possible at all, ever.
- **P-02 No look-ahead** → a backtest result means what it claims to mean.
- **P-03 Backtest/live parity** → there is only ever one implementation
  of a strategy, not a "live version" that quietly diverged.
- **P-04 Numeric authority is deterministic code only** → the two-plane
  boundary (§2) is enforceable, not aspirational.
- **P-05 Structural Risk Engine veto** → capital protection cannot be
  argued around by a sufficiently persuasive prompt.
- **P-06 Immutability of versions/records** → the audit trail cannot
  be rewritten, only appended to.
- **P-07 Replayability** → every decision carries the fingerprint
  needed to reproduce it, as a first-class operation, not an
  aspiration exercised only when something goes wrong.
- **P-08 Fail-closed** → uncertainty halts production; a missed signal
  is always preferable to a wrong one.
- **P-09 Explicit module boundaries** → §4/§5 above are enforceable in
  CI, not just documented.
- **P-10 Per-module database ownership** → a module's own data cannot
  be silently reinterpreted by another module reading its tables
  directly.
- **P-11 No fabricated market data** → synthetic fixtures can never
  reach `verified` status and be mistaken for real history.
- **P-12 No Trade is a valid output** → the system is not implicitly
  rewarded for trading more.
- **P-13 Auditability end-to-end** → every pipeline run, every manual
  action, and every AI contribution is attributable.
- **P-14 Honest reporting** → no claim of profitability anywhere,
  structurally, not just by policy.

## 8. The migration path

`decision_graph` (§3.6) exists specifically so that every future
intelligence module — and eventually `pipeline.UltronCoordinator`
itself — runs through one explicit, replayable, explainable execution
graph instead of its own bespoke control flow. This was an explicit
design requirement of the milestone that built it, not a retrofit:
the engine was built domain-agnostic from the start, with the concrete
sixteen-state configuration as one real, working *default*
configuration rather than the only one it can run. See
[`ROADMAP.md`](ROADMAP.md) Track 2 for the proposed migration order —
deliberately sequenced after Version 1.0, not before it: every module
Track 2 would migrate already has a real, working, non-`decision_graph`
implementation today, so the migration is architectural unification,
not new capability, and carries real risk (it eventually means
rewriting the exact state machine that gates real capital) best taken
on once that migration can be validated against a live baseline that
actually matters.
