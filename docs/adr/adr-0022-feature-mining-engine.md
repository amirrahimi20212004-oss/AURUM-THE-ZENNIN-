# ADR-0022 — Deterministic Feature Mining Engine

| Field | Value |
|---|---|
| ADR ID | ADR-0022 |
| Status | **Approved** |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.feature_mining` (no new schema); Milestone 21 |

## Context

Milestone 20 built `discovery`, the laboratory where a research unit's hypothesis is evaluated against `FeatureExperiment` samples — but `discovery` deliberately accepts only already-computed `(feature_values, outcome_r)` pairs (its own "vocabulary, not detector" discipline, ADR-0021) and computes no feature itself. Nothing in this platform, before this milestone, is the place where the feature *values* discovery evaluates actually get computed for research purposes. This milestone's task brief asks for exactly that: "computes advanced quantitative features from market data that the Research Discovery Framework can evaluate... This module is NOT a strategy engine. It must NOT generate trade signals."

**Honesty check against the existing roadmap, done before writing any code** (mirroring ADR-0017 through ADR-0021's own precedent): `docs/05` §8's Documentation Completion Checklist names no "feature mining engine" deliverable. `docs/18` (the Feature Engine Specification) already exists and governs **live/strategy-facing** feature computation — read in full before any design work, since a second feature-computation module risked either duplicating it or violating its own §1 claim to be "the only authoritative source of engineered market features."

**Resolving the apparent conflict with `docs/18` §1**: that claim is scoped to the live/strategy-facing surface reachable through `MarketView.feature(name, version)`. `docs/18` §14 itself names the precise extension this milestone builds — a "quarantined `research`-namespace" feature-computation surface, "never resolvable by MarketView/live, promoted to live registry only via DOC-15 verdict + NG-03 ADR + full lifecycle §6." `feature_mining` is that quarantine: structurally unreachable from `MarketView`, `pipeline`, or any strategy (no import path exists, Decision below), and it never writes to or references `intelligence.features`'s own registry.

**Why not inside `discovery` or `intelligence`**: `discovery` (ADR-0021) is explicitly a laboratory over caller-supplied samples, never a feature-computation surface — adding computation there would blur its own "vocabulary, not detector" boundary. `intelligence.features` is the live, `MarketView`-resolvable engine `docs/18` governs — adding a parallel, unvalidated, research-only feature catalogue there would risk exactly the confusion `docs/18` §1 exists to prevent (a strategy accidentally binding to a research-quarantined definition). A dedicated module is the same shape of decision made six times before at similar module-map inflection points (`shadow`, `paper`, `challenger`, `edge`, `probability`, `execution_analysis`, `discovery`).

## Decision

Add `aurum_core.feature_mining` as a new module, owning **no schema** — a pure, in-memory computation and registry layer (no `db.py`, no `models.py`), the same schema-less precedent `probability`/`execution_analysis`/`discovery`'s own metrics-and-report layers already established, taken to its logical extreme here since even the *registry* itself (normally a database concern elsewhere in this platform) is in-memory Python objects.

**Responsibility**: a `MarketBar` input model (self-contained, no import from `marketdata`/`aurum_contracts`); a `FeatureRegistry` with duplicate-prevention and structural version-pinning (`get` requires an explicit version, never "latest"); centralised preflight validation (missing data, warmup, NaN/Infinity, look-ahead, timestamp alignment); centralised quality scoring; a deterministic, never-stale in-memory cache (dataset-fingerprint-keyed); and thirty registered v1 features across nine of twelve named categories (Volatility, Momentum, Statistical, Volume, Liquidity, Market Structure, Temporal, Entropy, Information Theory — Trend/Cross Instrument/Regime Dependent are registered, reserved, zero-feature categories, mirroring `docs/18` §14's own "reserved" precedent).

**Never generates a trading signal, ranks a strategy, executes anything, or optimises a parameter. No AI, no machine learning anywhere in this module.**

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `feature_mining` | `common` only | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability`, `execution_analysis`, `discovery`, `edge` |

**Deliberately the strictest contract in the platform**: unlike `edge`/`probability`/`execution_analysis`/`discovery`, this contract needs no `allow_indirect_imports` exception at all — `common` is stdlib-only and reaches nothing transitively, so no legitimate transitive path could ever need excusing.

**Explicitly forbidden `intelligence`/`discovery`/every other module**: this module has no reuse relationship with any of them. It does not consume `intelligence.features`'s own definitions (every formula, even where a name overlaps — ATR, True Range — is independently reimplemented, the same "independently reimplemented, never imported" precedent `paper.metrics`/`shadow.metrics`/`edge.metrics`/`discovery.metrics` already established). It does not import `discovery` either, even though `discovery` is its natural downstream consumer — the connection between the two is made externally, by a caller who computes a `FeatureResult` here and assembles a `discovery.feature_experiments.FeatureSample` from it there; neither module needs to know the other exists.

**No module may import `feature_mining`.** It is a leaf computation layer, never a dependency of anything downstream — the identical reasoning `discovery`'s own ADR-0021 already gave.

**Schema ownership** (added to `docs/03` §3):

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `feature_mining` | Deterministic Feature Mining Engine: feature registry, preflight validation, quality scoring, in-memory caching, thirty registered v1 features | none — no schema, no table, no migration | none | Never generates a signal, never executes, never modifies strategy logic. Imports only `common`; no module imports `feature_mining` |

## Consequences

- `docs/03` §2's Mermaid module map gains a `FEATURE_MINING` node with no incoming or outgoing arrow to any other node (a caller external to this diagram connects its output to `DISCOVERY`).
- No new Alembic migration, schema, or database role is created by this milestone — `alembic heads` is unchanged from Milestone 20's `0023`.
- `import-linter` gains one new contract: `feature_mining may not directly import anything beyond common` (22 contracts total).
- **Every feature formula is this module's own, independently defined**: where a name overlaps with `intelligence.features`'s own catalogue (True Range, ATR), the two implementations may legitimately diverge in exact numeric output — this is intentional and disclosed, not a bug to reconcile, since the two serve different purposes (live/strategy-facing vs. research-quarantined) under different governance (`docs/18`'s full lifecycle vs. this module's own lightweight in-memory registration).
- **Two named categories (Entropy, Information Theory) receive one baseline feature each beyond the task brief's own literal "Initial Feature Library" enumeration** — a disclosed, deliberate choice to give every category `docs/35` §4 requires this module to "support" a genuinely working example, never an empty shell.
- No prior module's behaviour changes: `intelligence.features`, `discovery`, and every other existing module are entirely untouched — this ADR adds a new, structurally isolated leaf, never a revision of anything.
- No blocker is resolved by this ADR — `feature_mining` is a net-new capability, not a fix to an existing one.
