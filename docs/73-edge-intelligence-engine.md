# 73 — Edge Intelligence Engine

**Milestone 55.** Decision record: [ADR-0057](adr/adr-0057-edge-intelligence-engine.md).
Module: `aurum_core.edge_intelligence`.

## 1. Purpose

Manage the complete lifecycle of a quantitative investment edge —
discover, measure, monitor, validate, evolve, retire — through
deterministic, explainable and fully auditable workflows.

This is what turns Aurum from a platform that evaluates strategies into
one that manages edges.

## 2. Architecture and boundaries

```
research.edge_lifecycle (registry/lifecycle, M44) ─┐
edge (observations/metrics/reports, M16/M17)      ─┼─► edge_intelligence ─► recommendations + evidence
portfolio analytics                               ─┘
```

| May | May not |
| --- | --- |
| Consume research outputs, validation results, portfolio analytics, historical performance | Execute trades |
| Read the persisted edge registry | Mutate portfolio state |
| Produce measurements, evidence and recommendations | Perform presentation |
| — | Write anything at all |

**Not `aurum_core.intelligence.edge`.** `research/snapshots.py` already
imports `aurum_core.intelligence.snapshots`, so a subpackage of
`intelligence` consuming research outputs would close an
`intelligence → research → intelligence` cycle. See ADR-0057 Context.

## 3. Deterministic identifiers

Every identifier is a SHA-256 content address over an ordered tuple,
prefixed by kind: `edg-`, `msr-`, `hea-`, `rec-`, `nod-`. No UUID4, no
counters, nothing clock-derived. Components are joined with `|` so
`("ab","c")` and `("a","bc")` cannot collide.

Re-deriving an id from the same inputs in another process yields the
same string — so two analyses of the same edge over the same window are
provably the same analysis.

## 4. Edge Registry

`EdgeDefinition` is a **projection** of a persisted Milestone 44 `Edge`,
not a second store. Fields: `edge_id`, `canonical_edge_id`, `name`,
`description`, `originating_hypothesis`, `supporting_evidence`,
`created_at`, `version`, `status`, `lifecycle_status`, `edge_type`,
`regime_context`, `health_score`.

**Two identifiers, deliberately.** `edge_id` is the persisted Milestone
44 UUID4 — what every other module means by "this edge". `canonical_edge_id`
is the deterministic content address the milestone requires.

**Status mapping** — the shipped seven remain the single persisted
truth; these five are a derived view:

| Persisted (M44) | Projected |
| --- | --- |
| `candidate`, `validated` | Candidate |
| `active` | Active |
| `monitoring`, `weakening` | Watch |
| `under_review` | Quarantined |
| `retired` | Retired |

The mapping is total and checked against `edge_lifecycle.ALL_EDGE_STATUSES`
directly. `map_lifecycle_status` raises `UnknownEdgeStatusError` rather
than defaulting.

## 5. Edge Measurement

Nine statistics over one edge's observations:

| Statistic | Source |
| --- | --- |
| expectancy, win rate, profit factor, Sharpe, Sortino, max drawdown | `edge.metrics` (reused) |
| stability | `edge.reports.compute_edge_stability_score` (reused) |
| confidence | `edge.metrics.confidence_score` (selected) |
| **volatility** | **new here** — population standard deviation of realised R-multiples, via `Decimal.sqrt()` |

`window_start`/`window_end` are caller-supplied inputs, never clock
reads: deriving them here would change `measurement_id` on every call.

## 6. Edge Attribution

For each of eight observable conditions — `market_regime`,
`volatility_regime`, `trend_state`, `market_structure_state`, `session`,
`setup_type`, `strategy_id`, `direction` — observations are partitioned
by value and each partition's expectancy compared against the whole
sample.

Verdicts: `strengthens`, `weakens`, `neutral`, `insufficient_sample`.
Every verdict reduces to two expectancies and a sample count, all three
printed in its `reasoning`. Nothing is fitted or weighted.

Also reports `applicable_assets` and `applicable_regimes`.

## 7. Edge Health Engine

Four states, chosen by an **ordered rule cascade** over seven named
conditions (`negative_expectancy`, `unstable`, `rolling_deterioration`,
`confidence_degraded`, `regime_shifted`, `insufficient_sample`,
`multiple_decay_signals`):

| Rule (first match wins) | State |
| --- | --- |
| `negative_expectancy` | Broken |
| `multiple_decay_signals` (≥3 fired) | Broken |
| `rolling_deterioration` or `confidence_degraded` | Weakening |
| `unstable` or `regime_shifted` | Weakening |
| `insufficient_sample` | Stable |
| nothing holds | Improving |
| otherwise | Stable |

`confidence` is the fraction of the seven conditions agreeing with the
chosen state — **not a probability, not fitted**.

A thin sample yields Stable, never Improving: improvement cannot be
claimed on a sample too thin to support it.

## 8. Edge Decay Detection

Five signals, always all emitted in fixed order:
`rolling_performance_deterioration`, `confidence_degradation`,
`feature_drift`, `regime_shift`, `significance_loss`.

**This engine produces evidence and never acts.** No upstream mutator is
imported or called anywhere in the package. ADR-0057 gives the full
reasoning; in short, every signal can fire benignly, and `Retire` is
irreversible.

`significance_loss` fires on sample inadequacy and says so — no
distributional test is performed, because no assumption was available
and inventing one would be the opaque scoring the milestone prohibits.

## 9. Strategy Lifecycle Manager

Five recommendations by ordered cascade over status × health:

| Condition | Action |
| --- | --- |
| already retired | Retire |
| health Broken | Retire |
| Weakening while Quarantined | Retire |
| health Weakening | Quarantine |
| Quarantined, recovering | Watch |
| Candidate + Improving, agreement ≥ 0.8 | Promote |
| Candidate + Improving, agreement < 0.8 | Watch |
| Candidate otherwise | Watch |
| Watch, healthy | Watch |
| otherwise | Continue |

Every recommendation carries `justification` and the `deciding_rule`
that produced it. Promotion is candidate-only. Nothing resurrects a
retired edge.

## 10. Edge Knowledge Graph

The **model only** — no persistence. Seven node types (`edge`,
`hypothesis`, `research`, `feature`, `regime`, `asset`, `strategy`) and
six relation types (`originates_from`, `supported_by`, `depends_on`,
`applies_to`, `observed_in`, `implemented_by`).

Immutable: every mutator returns a new graph. Nodes and relations are
stored sorted, so two graphs built from the same facts in different
orders compare equal. Dangling relations are rejected at insertion.

## 11. Explainability

`EdgeExplanation` is the milestone's own worked example as a structured
type: `status`, `health_state`, `evidence`, `recommendation`,
`confidence`, `deciding_rules`. It recomputes nothing, so it can never
disagree with the analysis it explains. Rendering is deliberately not
done here — this module must never perform presentation.

## 12. The aggregate

`analyse_edge(inputs) -> EdgeAnalysis` runs all seven components in one
**pure** pass: no clock, no database, no writes. `analyse_edges` sorts
by `edge_id`. `gather_edge_analysis_inputs` converts caller datetimes
into the ISO-8601 strings the identifiers hash over.

## 13. Determinism guarantees

| Prohibited | How it is enforced |
| --- | --- |
| randomness | AST: no `random`/`secrets` import |
| UUID4 | AST: no `uuid` import, no `new_id`/`uuid4` call |
| clock reads during calculations | AST: no `now`/`utcnow`/`today`/`time`/`monotonic` call |
| hidden mutable state | AST: no mutable module-level state, no `global`/`nonlocal`; all public dataclasses frozen + slots |
| nondeterministic ordering | AST: no direct set iteration; sorted tuples throughout |

Reproducibility, structural equality and stable ordering are each
asserted directly as well.

## 14. Verification

- Black, Ruff, MyPy `--strict` — clean.
- `lint-imports` — **40 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **10184 passed, 1 skipped**, 2h59m11s (up from 9396: exactly 9396 + 788, confirming zero regressions elsewhere). MyPy `--strict` clean across 1142 source files, up from 1117.

## 15. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_edge_intelligence_regression.py` | 193 | AST determinism guards, reproducibility, equality, public interface |
| `test_edge_intelligence_graph.py` | 69 | Node/relation model, ordering, invalid inputs |
| `test_edge_intelligence_recommendations.py` | 67 | The full 5×4 status × health matrix |
| `test_edge_intelligence_no_circular_import.py` | 58 | Boundaries, no writes, no cycle |
| `test_edge_intelligence_measurement.py` | 57 | Nine statistics, reuse proofs, volatility |
| `test_edge_intelligence_decay.py` | 55 | Five signals, evidence-only behaviour |
| `test_edge_intelligence_engine.py` | 54 | Aggregate wiring, explanation, batch |
| `test_edge_intelligence_registry.py` | 52 | Definitions, both identifiers, status projection |
| `test_edge_intelligence_attribution.py` | 50 | Partition verdicts, evidence, ordering |
| `test_edge_intelligence_health.py` | 48 | Four states, cascade, full signal truth table |
| `test_edge_intelligence_identifiers.py` | 44 | Determinism, collision resistance, no UUID |
| `test_edge_intelligence_statuses.py` | 41 | Mapping totality against the shipped vocabulary |
| **Total** | **788** | (minimum required: 350) |

All pure — no database required, because every input this module
analyses is a frozen dataclass.
