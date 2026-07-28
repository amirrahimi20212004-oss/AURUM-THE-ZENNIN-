# ADR-0057 — Edge Intelligence Engine (Milestone 55)

| Field | Value |
|---|---|
| ADR ID | ADR-0057 |
| Status | **Approved** |
| Date | 2026-07-28 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M55 marked built) |
| Creates | `docs/73-edge-intelligence-engine.md`; `aurum_core.edge_intelligence` (new **top-level** module) and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 55, read-only edge lifecycle analysis — no trade execution, no portfolio mutation, no presentation |

## Context

**Milestone 55 named `aurum_core.intelligence.edge`. That path is not available, and this is the single most consequential decision in this ADR.**

`apps/core/src/aurum_core/research/snapshots.py:13` contains `from aurum_core.intelligence.snapshots import create_feature_regime_snapshot`. The dependency `research → intelligence` therefore already exists and is load-bearing. This milestone's own Architecture section requires the new engine to "consume research outputs, validation results, portfolio analytics and historical performance". A subpackage of `intelligence` doing that would create `intelligence → research → intelligence` — a genuine package-level cycle, in direct conflict with the same instruction's "Maintain strict architectural boundaries" and "No architectural violations".

Two further facts reinforced the choice. `aurum_core.intelligence` is not a namespace for "intelligence engines" — it is the versioned **feature engine and regime research** module (DOC-17/DOC-18), owning schema `intelligence`. And roughly thirty existing import-linter contracts name `aurum_core.intelligence` as a *forbidden* module for other packages, so growing it silently widens the transitive surface every one of those contracts is policing.

Resolved by creating a **new top-level module, `aurum_core.edge_intelligence`**, which consumes `research.edge_lifecycle`, `edge` and `portfolio` and is consumed by nothing. Every arrow stays one-directional. `test_edge_intelligence_no_circular_import.py::test_research_still_imports_intelligence` asserts the premise of this decision directly, so if that upstream import is ever removed the reasoning is revisited rather than silently outliving its justification.

**Three shipped modules already implemented most of the seven named components, so this milestone reuses rather than reimplements.** `aurum_core/edge/README.md`'s own first line calls that module "the Edge Intelligence and Probability Calibration Engine" (Milestone 16/17, ADR-0017/ADR-0018): it already computes expectancy, win rate, profit factor, payoff ratio, Sharpe, Sortino, Ulcer index, max drawdown, recovery factor, sample adequacy, consistency and confidence scores, plus regime/session/weekday/setup/strategy dependency breakdowns, chronological decay folds and calibration drift. `research.edge_lifecycle` (Milestone 44, ADR-0046) already persists the edge registry, a seven-state lifecycle, nine event kinds, health evaluations and evidence. `aurum_core.knowledge_graph` (Milestone 25) already models relationships between research entities.

Rebuilding those would have created a second set of formulas that could silently disagree with the shipped ones, and a second edge registry competing with the persisted one — precisely the outcome this platform's "no duplicated business logic" rule exists to prevent. **This module therefore adds exactly one new statistic (volatility, which nothing shipped computes) and otherwise selects from the shipped computations.** A regression test asserts each reused statistic equals its shipped counterpart.

**The five statuses map onto Milestone 44's seven; they do not replace them.** The instruction names Candidate / Active / Watch / Quarantined / Retired. `research.edge_lifecycle` persists `candidate`, `validated`, `active`, `monitoring`, `weakening`, `under_review`, `retired`. Replacing the seven would require a migration, a rewrite of shipped code and its tests, and an interval in which two vocabularies both claimed authority. Instead the shipped seven remain the single persisted truth and the five are a derived, read-only projection. The mapping is total and is checked against `edge_lifecycle.ALL_EDGE_STATUSES` directly, so a status added upstream fails loudly rather than falling through a default. `validated` maps to `candidate` deliberately: this module reports what an edge is *being used for*, not how far through its paperwork it is.

**Two identifiers are reported per edge, and saying which is which is the honest resolution.** The milestone requires a *deterministic* `edge_id` and prohibits UUID4. Milestone 44's persisted `edge_id` is a UUID4 minted before this module existed, and every other module means that value by "this edge", so rewriting it would break every existing reference. `EdgeDefinition` therefore carries both: `edge_id` (the persisted identifier, preserved) and `canonical_edge_id` (a SHA-256 content address over `(edge_type, hypothesis, regime)`, satisfying the determinism requirement and letting two descriptions be recognised as the same edge without a lookup). Silently redefining `edge_id` would not have been honest.

**Every identifier this module mints is a content address, never `common.identifiers.new_id`.** Re-deriving one from the same inputs in a different process on a different day yields the same string, which is what makes two analyses of the same edge over the same window provably the same analysis. This extends the deterministic-id precedent ADR-0056 set for `briefing_id`, generalised into a shared primitive because five kinds of id are derived here.

**Windows are inputs, never read from a clock.** `measure_edge` takes `window_start`/`window_end` as caller-supplied ISO-8601 strings. Deriving them from `datetime.now()` would change the returned `measurement_id` on every call, destroying exactly the reproducibility the milestone's Determinism section requires. The same reasoning makes `baseline_conditions` and `previous_regime` explicit inputs to decay detection: inferring them would require this module to decide what "before" means, and two callers would get two different answers from identical data.

**Health and lifecycle decisions are ordered rule cascades, never weighted scores.** The first matching rule *is* the explanation, so "why did it say Broken?" always has a one-line answer, and identical inputs always yield an identical state because there is no arithmetic in the decision at all. This mirrors `operator.daily_planning.priority`'s own discipline (ADR-0055), applied here to classification and to a 5×4 status/health matrix that is small enough to state completely — and is enumerated exhaustively in tests, because the point is that an operator can predict the output before running it.

**The `confidence` reported with a health assessment is not a probability and is not fitted.** It is the fraction of the seven checked conditions that agree with the state chosen. That is exactly what the milestone's own worked example shows — a state, its evidence, and how much of the evidence pointed that way — and it keeps the "no opaque scoring" requirement literally true.

**Attribution is a comparison, not a model.** Observations are partitioned by each observable condition, each partition's expectancy is computed with the shipped formula, and each is compared against the whole-sample expectancy. Nothing is fitted, weighted or regressed. A gradient-boosted feature-importance score would rank conditions more sharply and would not be explainable in the sense the milestone requires: here every conclusion reduces to two expectancies and a sample count, all three printed alongside it. Partitions below `edge.reports.MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY` are reported as `insufficient_sample` rather than dropped or judged, reusing the shipped threshold rather than inventing a second one.

**A logic bug found during verification, and fixed: a thin sample must not read as "improving".** The first working version classified an eight-observation edge as `improving` with agreement `1`, while the decay report simultaneously reported `significance_loss`. The two outputs contradicted each other, and the classification fabricated certainty the sample could not support. `insufficient_sample` is now a seventh checked health condition, and the cascade returns `stable` — "no adverse condition, but the sample is too thin to claim improvement" — rather than `improving`.

**The knowledge graph is the model only**, per the milestone's own "No persistence beyond milestone requirements". It does not extend `aurum_core.knowledge_graph` (Milestone 25) because that module is a persisted, pull-based sync with its own schema; borrowing it would mean either persisting this graph (which the milestone declines) or adding a second unpersisted mode to a persisted module. Nodes and relations are stored in sorted tuples and every mutator returns a new graph, so two graphs built from the same facts in different orders compare equal.

**`docs/73` and ADR-0057** are the next sequential numbers; no renumbering disclosure is needed, since the instruction named neither a doc nor a migration number.

## Decision

Create `aurum_core.edge_intelligence` as a new **top-level, read-only, schema-less** module with its own import-linter contract, comprising the seven components Milestone 55 names:

1. **`registry.py`** — `EdgeDefinition`, projected from persisted Milestone 44 rows; both identifiers reported.
2. **`measurement.py`** — the nine statistics; seven reused from `edge.metrics`/`edge.reports`, `volatility` added, `confidence` selected.
3. **`attribution.py`** — partition-versus-baseline comparison across eight observable conditions.
4. **`health.py`** — Improving / Stable / Weakening / Broken by ordered cascade over seven named conditions.
5. **`decay.py`** — the five named signals, **evidence only**.
6. **`recommendations.py`** — Promote / Continue / Watch / Quarantine / Retire, with structured justification.
7. **`graph.py`** — the Edge Knowledge Graph model: seven node types, six relation types, immutable and sorted.

Plus `identifiers.py` (deterministic ids), `statuses.py` (the mapping), `explanation.py` (structured reasoning) and `engine.py` (`analyse_edge`, one pure pass producing all seven).

## Why decay detection produces evidence rather than automatic decisions

The milestone states the constraint — "It must never automatically retire or modify an edge" — and this module enforces it structurally rather than by convention: no upstream mutator is imported or called anywhere in the package, and a test proves it.

The reasoning is that **every one of the five signals can fire for a benign reason.** A rolling decline can be a normal drawdown inside a still-profitable edge. A regime shift can be exactly the condition the edge was designed to exploit. Significance loss, as implemented here, fires on sample thinness — which is as often a young edge as a dead one. Retiring automatically on any of them would destroy a working edge on a bad month, and would do so through a code path no human reviewed.

`Retire` is also irreversible in a way the other four recommendations are not. Producing evidence instead leaves the irreversible act with the operator while still making the complete case: the signal, the numbers behind it, and the recommendation that follows from it.

## Consequences

1. **The milestone's named path was not used.** Anyone looking for `aurum_core.intelligence.edge` will not find it; the README, this ADR and a dedicated test all record why.
2. **Two edge identifiers coexist**, and callers must know which they want. The persisted `edge_id` is what other modules mean; `canonical_edge_id` is for recognising duplicate descriptions.
3. **Nothing is persisted**, so an analysis is reproducible from its inputs rather than retrievable from a table. Every derived identifier is stable, which makes that reproduction verifiable.
4. **Reused statistics inherit upstream behaviour**, including `None` for thin samples. That is intended — "never fabricate certainty" — but means a caller must handle `None` on all nine.
5. **The health cascade is deliberately coarse.** Four states over seven boolean conditions cannot express "mildly weakening"; it can only be explained exactly, which was judged the better trade.
6. **`_MIN_SIGNIFICANT_SAMPLE` is a sample-adequacy floor, not a hypothesis test.** No distributional assumption was available, and inventing one would have been the opaque scoring the milestone prohibits. The signal says exactly what it checked.
7. **No new migration slot was consumed**, so the next milestone needing persistence takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the module and its 788 tests.
- `lint-imports` — **40 contracts kept, 0 broken** (the new contract added; no cycle).
- Full `make check` — see `docs/73` §14.
