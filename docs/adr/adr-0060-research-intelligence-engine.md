# ADR-0060 — Research Intelligence Engine (Milestone 58)

| Field | Value |
|---|---|
| ADR ID | ADR-0060 |
| Status | **Approved** |
| Date | 2026-07-30 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M58 marked built) |
| Creates | `docs/76-research-intelligence-engine.md`; `aurum_core.research_intelligence` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 58 — deterministic discovery of candidate research opportunities from internal market observations and external research documents, before Hypothesis Generation; no validation, no approval, no execution, no capital allocation, no portfolio mutation, no edge publication |

## Context

**This milestone's own requested scope — Pattern Discovery, Relationship Discovery, Regime Discovery, Anomaly Detection, Feature Discovery — sits directly on top of the single most name-collision-prone territory this arc has produced**, and the resolution required surveying a wider set of pre-existing modules than any prior milestone. Before writing any code, every plausibly-overlapping module was read directly: `relationship_discovery` (Milestone 27, ADR-0029 — real, persisted instrument-pair statistics under the *exact same name* this milestone's own "Relationship Discovery" section requests), `feature_mining` (Milestone 21, ADR-0022 — thirty real, deterministic quantitative features across momentum/volatility/liquidity/volume/market-structure categories, matching this milestone's "Pattern Discovery" and "Feature Discovery" examples almost one-to-one), `analytics.regime` (Milestone 43, ADR-0045 — the real, composite Regime Detection Engine), `discovery` (Milestone 20 — a hypothesis/feature evaluation laboratory, a different concept entirely), `alpha_discovery` (Milestone 35 — persisted alpha-signal lifecycle, not discovery itself), `hypothesis_engine`/`hypothesis_generation` (Milestones 28/56 — registered vs. schema-less hypothesis systems), and `knowledge_graph` (Milestone 25 — named as a consumer, not touched).

**`hypothesis_generation`'s own module docstring and README (Milestone 56, ADR-0058) explicitly anticipated this day.** Its `engine.py` and `README.md` both name "a future Anomaly Detection or Feature Discovery capability" plugging in "as a sibling stage over `observations` and `scoring`," and its own internal `patterns.py`/`relationships.py` already implement a narrower, hypothesis-scoped notion of "pattern" (co-occurring observations) and "relationship" (conditional statements built from patterns). This milestone's instruction, however, is explicit that Research Intelligence sits **before** Hypothesis Generation as its own pipeline stage, producing a new artefact type ("Research Opportunity") that Hypothesis Generation is only a *named potential consumer* of — not a request to extend `hypothesis_generation` itself. The two facts are reconciled, not in conflict: `research_intelligence` is a new, separate, upstream package; its `PatternSignal`/`RelationshipSignal` are deliberately distinct types from `hypothesis_generation.Pattern`/`CandidateRelationship`, resting on different foundations (`feature_mining`/`relationship_discovery.statistics` rather than raw `MarketObservation`s); and `publishing.to_market_observation` is the one-directional bridge that lets a future caller feed this package's output into Hypothesis Generation's existing input shape without either package importing the other reciprocally.

### The reuse map

Four of this milestone's five internal discovery engines are adapters over already-shipped, already-tested computation, not new statistics:

| This milestone's engine | Source |
| --- | --- |
| Pattern Discovery | `feature_mining` (Milestone 21) — momentum/volatility/liquidity/volume/market-structure features, classified via `feature_mining.statistics.zscore` into runs |
| Relationship Discovery | `relationship_discovery.statistics` (Milestone 27) — `pearson_correlation`/`lagged_correlation`, its **pure functions only**, never its schema or persisted lifecycle |
| Regime Discovery | `analytics.regime` (Milestone 43) — `classify_market_state`, its **pure classifier only**, never its persisted, versioned `RegimeAnalysis` entity |
| Feature Discovery | `feature_mining` (Milestone 21) — every registered feature, filtered to `GOOD`/`DEGRADED` quality |
| Anomaly Detection | **Genuinely new.** No prior module in this platform detects anomalies under any name — confirmed by direct search before writing `anomaly_detection.py`. Built from the same already-shipped `feature_mining.statistics.zscore` primitive, composed into a new, disclosed severity cascade. |

Ranking and Explainability reuse `hypothesis_generation.scoring` (Milestone 56's own hypothesis-agnostic "score, but say what fed it" primitive — the identical reuse `validation_intelligence` already made, Milestone 57, ADR-0059), and every content-address identifier reuses `edge_intelligence.identifiers.derive_identifier` (Milestone 55).

### Why "Relationship Discovery" and "Pattern Discovery" do not duplicate Milestone 27/`hypothesis_generation`

`relationship_discovery.py` in this package imports `relationship_discovery.statistics`'s pure, `Decimal`-only functions directly — never its schema, its six-state relationship lifecycle, or its persisted `Relationship` entity. This is a stronger reuse than `hypothesis_generation.relationships` made of the same module (which deliberately composed conditional statements instead of importing it at all, ADR-0058 Context) — appropriate here because this milestone's own instruction says "reuse wherever appropriate; adapters are preferred over rewriting," and the statistics themselves have no coupling to Milestone 27's persisted concerns. `pattern_discovery.py` similarly produces a `PatternSignal` type distinct from `hypothesis_generation.Pattern` (a run in a `feature_mining` feature series, versus a co-occurrence between two `MarketObservation`s) — the two packages compute over different substrates entirely, and neither imports the other.

### Why this module is schema-less

The instruction names no schema, migration, or persisted lifecycle, and "continuously observe markets"/"schedule research work" resolve to the fixed, eleven-stage pipeline order (`lifecycle.py`'s `RESEARCH_INTELLIGENCE_STAGE_ORDER`) every run passes through identically, and the complete set of intermediate results `engine.ResearchIntelligenceResult` retains — the same schema-less resolution Milestones 52/55/56/57 already reached for this class of wording.

### Why "publish to Hypothesis Generation/Knowledge Graph/Research Factory UI" is an artefact, not a write

None of the three named consumers is modified by this milestone. `publish_research_opportunity` produces an immutable `PublishedResearchOpportunity`; `publishing.to_market_observation` additionally adapts a `ResearchOpportunity` into `hypothesis_generation.observations.MarketObservation` — the exact input shape a future integration would need — without `hypothesis_generation` importing this package back (no cycle: confirmed by a dedicated boundary test, the same "reused module does not import this package" proof `hypothesis_generation`'s own Edge Intelligence integration test established, Milestone 56). `knowledge_graph`'s own pull-based sync design (Milestone 25, ADR-0027) means it would read from this package in a future milestone of *its own*, not the reverse — this milestone adds no `knowledge_graph` integration, consistent with "must never mutate downstream systems."

### A real bug found and fixed during verification

**`regime_discovery.discover_regime_signals` did not guard against `analytics.regime.classify_market_state` raising `ValueError`** on a degenerate window (zero average absolute return — a genuinely flat market, a realistic caller input, not an edge case). The first working version let this exception propagate, meaning one bad window in a batch would abort the entire discovery run rather than simply contributing no signal for that window. Found directly while smoke-testing the fixture library (a flat second regime window), not by a written test predicting it. Fixed by catching `ValueError` around the classification call and treating it as "no signal, transition chain broken" — the identical "undefined statistic, no signal" handling `relationship_discovery.find_correlation` already applies to a zero-variance series.

## Decision

Create `aurum_core.research_intelligence` as a schema-less, read-only package of sixteen modules implementing the seven components Milestone 58 names — five discovery engines (Pattern, Relationship, Regime, Anomaly, Feature), Research Opportunities, Research Ranking, Explainability, external-research Protocols and immutable documents, Publishing — composed in `engine.py`'s `discover_research`, a single pure function.

## Consequences

1. **The overwhelming majority of this milestone's discovery logic is reuse, not new statistics** — four of five engines are adapters over Milestones 21/27/43; only Anomaly Detection is genuinely new, and even it composes an already-shipped primitive (`feature_mining.statistics.zscore`).
2. **Two identifier schemes coexist by design**, the same shape Milestone 57 established: this module's own content-address ids (`rip-`, `rir-`, `rig-`, `ria-`, `rif-`, `rid-`, `ric-`, `rop-`, `rpb-`) for its own artefacts, and `edge_intelligence.derive_identifier` reused verbatim as the shared hashing primitive.
3. **`ResearchOpportunity.priority` and `ranking.RankedOpportunity.priority` are computed by the identical bucketing function (`priority_from_score`) at two different levels of evidence** — a cheap, self-contained estimate from confidence alone, and a fuller, population-relative score across all seven named ranking dimensions (novelty, evidence strength, feature quality, historical frequency, market relevance, diversity, source reliability). Both are disclosed, neither is hidden.
4. **`ResearchOpportunity.evidence_count`** is a field beyond the instruction's own literal list (identifier, title, description, originating source, provenance, supporting observations, supporting features, confidence, priority, timestamps) — added because "historical frequency" (one of the instruction's own seven named ranking inputs) needs a generic source across every opportunity kind, and no other field carries it. Disclosed here rather than added silently.
5. **`regime_discovery.py` now treats an undefined classification as "no signal," never an unhandled exception** — a deliberate correction of the bug found during verification, not merely a patch.
6. **No new migration slot was consumed**, so the next milestone needing persistence still takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its tests.
- `lint-imports` — **43 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — see `docs/76` §13.
