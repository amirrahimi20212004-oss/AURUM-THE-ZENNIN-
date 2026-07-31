# `aurum_core.research_intelligence`

**Milestone 58 — Research Intelligence Engine.** Specification:
`docs/76`. Decision record:
`docs/adr/adr-0060-research-intelligence-engine.md`.

## What this module is

Aurum's autonomous research layer and the first stage of the research
factory: it continuously discovers, ranks, explains and publishes
candidate research opportunities, from both internal market
observations and external research documents, *before* Hypothesis
Generation (Milestone 56).

```
market data -> pattern/relationship/regime/anomaly/feature discovery
external research -> concept extraction
            -> research opportunities -> ranking -> explanation -> publishing
```

## What this module is not

It **only discovers.** It never validates a hypothesis, approves a
hypothesis, executes a trade, allocates capital, mutates portfolio
state, publishes an edge, or makes a trading decision. It writes
nothing and persists nothing.

It also never scrapes a website: external research is Protocol
interfaces and immutable, caller-supplied documents only.

## Reuse map

| This milestone's component | Source |
| --- | --- |
| Pattern Discovery, Feature Discovery | `feature_mining` (Milestone 21) |
| Relationship Discovery | `relationship_discovery.statistics` (Milestone 27, pure functions only) |
| Regime Discovery | `analytics.regime` (Milestone 43) |
| Identifiers | `edge_intelligence.identifiers` (Milestone 55) |
| Ranking, Explainability | `hypothesis_generation.scoring` (Milestone 56) |
| Anomaly Detection | genuinely new -- no prior module (ADR-0060 Context) |

## Modular by layer

Each capability is a self-contained module, and the dependency order is
strictly one-directional. A structural test
(`test_research_intelligence_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `identifiers` | *nothing* |
| `market_inputs` | *nothing* |
| `providers` | `market_inputs` |
| `concepts` | `identifiers`, `market_inputs` |
| `pattern_discovery` | `identifiers` |
| `relationship_discovery` | `identifiers`, `market_inputs` |
| `regime_discovery` | `identifiers`, `market_inputs` |
| `anomaly_detection` | `identifiers`, `market_inputs` |
| `feature_discovery` | `identifiers` |
| `opportunities` | `anomaly_detection`, `concepts`, `feature_discovery`, `identifiers`, `pattern_discovery`, `regime_discovery`, `relationship_discovery` |
| `ranking` | `opportunities` |
| `explanation` | `ranking` |
| `lifecycle` | *nothing* |
| `publishing` | `identifiers`, `opportunities`, `ranking` |
| `engine` | composition only -- nothing imports it back |

## Relationship to neighbouring modules

| Module | Relationship |
| --- | --- |
| `hypothesis_generation` (M56) | **Downstream consumer.** `publishing.to_market_observation` adapts a `ResearchOpportunity` into its `MarketObservation` input shape. One-directional -- M56 does not import this package. |
| `hypothesis_generation.patterns`/`.relationships` | A different, narrower concept: co-occurrences/conditional statements over M56's own `MarketObservation`s. This module's `PatternSignal`/`RelationshipSignal` rest on `feature_mining`/`relationship_discovery` computations instead. Neither imports the other. |
| `relationship_discovery` (M27) | This module's `relationship_discovery.py` reuses its `statistics.py` pure functions only -- never its schema, lifecycle, or persisted `Relationship` entity. |
| `analytics.regime` (M43) | This module's `regime_discovery.py` reuses `classify_market_state` only -- never its persisted, versioned `RegimeAnalysis` entity. |
| `edge_intelligence` (M55) | The SHA-256 identifier primitive is reused from it, the same precedent `hypothesis_generation`/`validation_intelligence` already established. |

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering -- each enforced by AST-level regression
tests. Every identifier is a content address.

## Persistence

**None.** No schema, table, migration, or role. Every test is pure.
