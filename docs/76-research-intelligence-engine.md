# 76 — Research Intelligence Engine

**Milestone 58.** Decision record:
[ADR-0060](adr/adr-0060-research-intelligence-engine.md).
Module: `aurum_core.research_intelligence`.

## 1. Purpose

Continuously discovers, ranks, explains and publishes candidate
research opportunities from internal market observations and external
research documents — Aurum's autonomous research layer and the first
stage of the research factory, sitting *before* Hypothesis Generation
(Milestone 56).

## 2. Architecture and boundaries

```
market data -> pattern/relationship/regime/anomaly/feature discovery
external research -> concept extraction
            -> research opportunities -> ranking -> explanation -> publishing
            -> (adapted) hypothesis_generation input
```

| May | May not |
| --- | --- |
| Continuously observe markets, discover structure | Validate a hypothesis |
| Reuse `feature_mining`/`relationship_discovery.statistics`/`analytics.regime` | Approve a hypothesis |
| Generate, rank and explain research opportunities | Execute trades |
| Publish immutable research artefacts | Allocate capital or mutate portfolio state |
| Define external-research provider Protocols | Publish an edge |
| — | Scrape a website |

## 3. Reuse map

Four of five discovery engines are reuse, not new statistics:

| This milestone's component | Source |
| --- | --- |
| Pattern Discovery, Feature Discovery | `feature_mining` (Milestone 21, 30 real deterministic features) |
| Relationship Discovery | `relationship_discovery.statistics` (Milestone 27, pure functions only) |
| Regime Discovery | `analytics.regime.classify_market_state` (Milestone 43) |
| Anomaly Detection | Genuinely new — no prior module (ADR-0060 Context); built from `feature_mining.statistics.zscore` |
| Identifiers | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |
| Ranking, Explainability | `hypothesis_generation.scoring` (Milestone 56) |

## 4. Market inputs

`market_inputs.py` reuses `feature_mining.MarketBar`/
`FeatureComputationContext` directly rather than redefining them, and
adds `InstrumentSeriesPair`, `RegimeWindow` and `AnomalySeries` — every
input is caller-supplied, never fetched, the same discipline
`hypothesis_generation.observations` established (ADR-0058).

## 5. Research Opportunities

`opportunities.py`'s `ResearchOpportunity` carries every field the
instruction names: identifier, title, description, originating source
(`source_kind`), provenance, supporting observations, supporting
features, confidence, priority, timestamps — plus `evidence_count`, a
disclosed addition (§ADR-0060 Consequences) needed for ranking's
"historical frequency" input. `priority_from_score` is the one fixed
threshold cascade (never a weighted score) every priority computation
in this package uses.

## 6. External research

`providers.py` defines `ResearchProvider`, a `Protocol` with **zero
concrete implementations this milestone** — the identical "deferred
seam" shape `validation_evidence_engine.interfaces` established
(Milestone 29, fulfilled by Milestone 57). `market_inputs
.ExternalResearchDocument` is immutable and caller-supplied; nothing in
this package scrapes a website. `concepts.py` normalises a document's
own declared concept tags (case-fold, dedupe) — no NLP, no AI: a
concept is exactly what a provider already tagged, never inferred from
prose.

## 7. Pattern Discovery

`pattern_discovery.py` classifies a `feature_mining` feature's value
series via `zscore` into a fixed threshold cascade, and reports a
**run** — `MIN_SUPPORT` (3) or more consecutive same-direction
classifications — as a `momentum_cluster`/`volatility_transition`/
`liquidity_event`/`volume_profile_signal`/`auction_behaviour` signal,
one per `feature_mining` category. `mean_reversion_cluster` is the
reversal immediately following a momentum run — a claim about *timing*,
never *causation* ("Do not determine profitability. Only discover" is
enforced by vocabulary, mirroring `hypothesis_generation.patterns`'
"never claim causation" discipline exactly).

## 8. Relationship Discovery

`relationship_discovery.py` (not `aurum_core.relationship_discovery`,
Milestone 27 — ADR-0060 Context discloses the non-overlap) reuses
`pearson_correlation`/`lagged_correlation` over a canonicalised
instrument pair to discover three kinds: `correlation` (whole-window),
`correlation_shift` (the milestone's own "changing correlations"
example — early half vs. late half), and `lead_lag` (best-magnitude
lagged correlation across a small fixed window).

## 9. Regime Discovery

`regime_discovery.py` reuses `analytics.regime.classify_market_state`
unmodified, and adds the one new judgement: a `regime_state` signal
when confidence clears a floor, and a `regime_transition` signal when
two consecutive windows for the same instrument classify differently.
An undefined classification (a flat window) contributes no signal
rather than raising — the bug found and fixed during verification (§13,
ADR-0060 Context item).

## 10. Anomaly Detection

`anomaly_detection.py` is the one genuinely new discovery engine.
Severity is a fixed, ordered cascade over `feature_mining.statistics
.zscore` (`|z| >= 3` extreme, `>= 2` moderate, else not anomalous) —
one shape covering every named example (unusual volatility, volume
anomalies, order-flow anomalies) via `AnomalySeries.series_kind`, never
three separate code paths.

## 11. Feature Discovery

`feature_discovery.py` surfaces every registered `feature_mining`
feature computed with `GOOD`/`DEGRADED` quality — `POOR`/`UNAVAILABLE`
is filtered, never surfaced with a caveat.

## 12. Research Ranking and Explainability

`ranking.py` reuses `hypothesis_generation.scoring.combine`/
`make_component` for the seven named inputs (novelty, evidence
strength, feature quality, historical frequency, market relevance,
diversity, source reliability) — novelty and diversity are computed
relative to the batch; the other five, from the opportunity's own
fields and a fixed per-source-kind lookup table. Nothing is filtered;
ties break on the content-address `opportunity_id`.

`explanation.py` renders the milestone's own worked example exactly:

```
Observed:
Repeated VWAP reclaim after positive gamma.
Frequency:
143 occurrences.
Confidence:
High.
Reason:
Observed across multiple independent sessions.
```

`Confidence` here is a three-way label (`ConfidenceLabel`), distinct
from `ranking.py`'s four-way `PriorityLevel` — the milestone names both
vocabularies separately, and so does this module.

## 13. Publishing

`publishing.py` produces an immutable `PublishedResearchOpportunity`
and `to_market_observation`, a one-directional adapter into
`hypothesis_generation.observations.MarketObservation` — validated
before being returned. Neither `hypothesis_generation`, `knowledge_
graph`, nor any presentation module is imported back or mutated
(ADR-0060 Context).

## 14. Verification

- Black, Ruff, MyPy `--strict` — clean.
- `lint-imports` — **43 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **12212 passed, 1 skipped**, 7h56m08s, exit 0. Reached
  only on the third attempt (§15 items 2/3); the first attempt was
  abandoned due to an unrelated Postgres connection-pool exhaustion
  (§15's closing note), and the second attempt (12208 passed, 2 failed,
  1 skipped) surfaced the two stale-boundary-test bugs disclosed below.

## 15. Three bugs found and fixed during verification

1. **`regime_discovery.discover_regime_signals` did not guard against
   an undefined classification.** `analytics.regime
   .classify_market_state` raises `ValueError` on a zero-variance
   window (a genuinely flat market); the first working version let this
   propagate, so one bad window in a batch aborted the whole discovery
   run. Found directly while building the test fixture library (a flat
   second regime window), not by a written test predicting it. Fixed by
   catching `ValueError` and treating it as "no signal, transition
   chain broken" — the identical "undefined statistic, no signal"
   handling `relationship_discovery.find_correlation` already applies
   to a zero-variance series.
2. **A stale Milestone 27 test broke on the first full `make check`
   run**: `test_relationship_discovery_no_circular_import.py` asserted
   "no module anywhere imports `relationship_discovery`", true when
   written (a pure-leaf foundation) but never updated for the day a
   real consumer arrived. This milestone's own `relationship_
   discovery.py` genuinely reuses `relationship_discovery.statistics`'s
   pure functions (§8) — exactly the disclosed reuse ADR-0060 Context
   describes. Fixed by naming `research_intelligence` as the one
   sanctioned consumer, mirroring the identical precedent `probability`
   set as `edge`'s first real consumer (Milestone 18, ADR-0019) and
   `validation_intelligence` set as `validation_evidence_engine`'s
   (Milestone 57, ADR-0059), plus a positive-proof test that the
   sanctioned consumer genuinely does import it.
3. **The identical bug, in `test_analytics_no_circular_import.py`
   (Milestone 43)**: it asserted "no module anywhere imports
   `analytics`", stale for the same reason — this milestone's `regime_
   discovery.py` genuinely reuses `analytics.regime
   .classify_market_state` (§9). Fixed the same way.

**A separate infrastructure incident, unrelated to this milestone's own
code, is also worth disclosing.** The first full `make check` attempt
was abandoned mid-run after Postgres exhausted its 50-connection limit
(56 connections observed, 48 idle) — a slow connection leak that had
accumulated across this session's many hours of prior test runs, not
anything `research_intelligence` caused (every one of its 704 tests is
pure; the package has no database dependency at all). Confirmed via
`docker logs` showing repeated `FATAL: remaining connection slots are
reserved for roles with the SUPERUSER attribute`. Resolved by
restarting the Postgres container, which cleared the leaked
connections, and re-running `make check` from a clean state. The
leak's own root cause (some fixture or session elsewhere in the
platform's test suite not closing a database connection) was not
investigated — out of scope for this milestone's own verification —
but is likely to recur on future long `make check` runs and may be
worth separate attention.

## 16. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_research_intelligence_regression.py` | 281 | AST determinism guards, reproducibility |
| `test_research_intelligence_boundaries.py` | 85 | Boundaries, reuse proofs, no-cycle proofs |
| `test_research_intelligence_identifiers.py` | 51 | Determinism, prefix distinctness |
| `test_research_intelligence_opportunities.py` | 41 | Every builder, priority cascade |
| `test_research_intelligence_market_inputs.py` | 32 | Validation, ordering |
| `test_research_intelligence_publishing.py` | 24 | Publication, the market-observation adapter |
| `test_research_intelligence_anomaly_detection.py` | 22 | Severity cascade, degenerate series |
| `test_research_intelligence_pattern_discovery.py` | 22 | Run/reversal detection, causal-vocabulary guard |
| `test_research_intelligence_ranking.py` | 20 | The seven-component breakdown, tie-break |
| `test_research_intelligence_lifecycle.py` | 20 | The fixed eleven-stage pipeline order |
| `test_research_intelligence_relationship_discovery.py` | 19 | Correlation, shift, lead/lag |
| `test_research_intelligence_engine.py` | 18 | Pipeline wiring, batch discovery |
| `test_research_intelligence_explanation.py` | 18 | The worked-example explanation shape |
| `test_research_intelligence_concepts.py` | 17 | Normalisation, dedup, provenance |
| `test_research_intelligence_regime_discovery.py` | 15 | State/transition detection, the degenerate-window fix |
| `test_research_intelligence_feature_discovery.py` | 11 | Quality filtering |
| `test_research_intelligence_providers.py` | 8 | The deferred provider Protocol |
| **Total** | **704** | (minimum required: 500) |

All pure — no database required. Two additional tests were added to
pre-existing files as part of fixing the stale assertions in §15 items
2/3 (`test_relationship_discovery_no_circular_import.py`, Milestone 27,
and `test_analytics_no_circular_import.py`, Milestone 43) — the
platform-wide total across the full `make check` run is **12212
passed, 1 skipped**.
