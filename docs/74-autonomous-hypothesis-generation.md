# 74 — Autonomous Hypothesis Generation Engine

**Milestone 56.** Decision record:
[ADR-0058](adr/adr-0058-autonomous-hypothesis-generation.md).
Module: `aurum_core.hypothesis_generation`.

## 1. Purpose

Systematically generate, rank and explain investment hypotheses from
market data, research outputs and existing knowledge — beginning
Aurum's transition from executing predefined research workflows to
autonomously proposing new ideas for validation.

## 2. Architecture and boundaries

```
observations → patterns → relationships → hypotheses → ranking → queue
                                                          ↓
                                        duplicates → explanation
```

| May | May not |
| --- | --- |
| Consume research outputs, feature engineering, market intelligence, knowledge graph, edge intelligence, historical validation | Execute trades |
| Produce candidate hypotheses, rankings, findings and a queue | Mutate portfolio state |
| Explain every output | **Automatically promote a hypothesis** |
| — | Perform presentation |

The engine consumes **caller-supplied** observations and reaches into no
data source of its own — so the caller's evidence selection stays
auditable independently of the reasoning applied to it.

## 3. Deterministic identifiers

Every identifier is a SHA-256 content address, prefixed by kind:
`pat-`, `rel-`, `hyp-`, `que-`. The hashing primitive is **reused from
`edge_intelligence.identifiers`** (Milestone 55) rather than
reimplemented.

`derive_hypothesis_id` sorts assets before hashing, so two callers
supplying the same assets in different orders derive the same id —
without which duplicate detection would miss genuine duplicates.

## 4. Observations

Eight domains, exactly those the milestone names: `feature`, `asset`,
`regime`, `volatility`, `macro_event`, `sentiment`, `on_chain`,
`options`. Four directions: `strengthening`, `weakening`, `stable`,
`unknown` (the default — an observation with no stated direction is not
assumed stable).

`validate_observations` raises rather than repairing, then returns the
set **sorted**, so no downstream component depends on caller ordering.

## 5. Pattern Discovery

Four kinds: `co_occurrence`, `divergence`, `concentration`,
`regime_association`. `MIN_SUPPORT` is 2 — one co-occurrence is a
coincidence with a name.

**Never claims causation**, enforced by vocabulary: no kind name is
causal, every statement is phrased "observed together with" or
"observed alongside", and a regression test greps every emittable
statement against a banned causal vocabulary.

## 6. Relationship Discovery

Four conditional forms: `divergence_conditional`,
`co_movement_conditional`, `regime_conditional`, `sequence_conditional`
— covering the milestone's own worked examples ("If Feature A
strengthens while Feature B weakens", "If volatility contracts before
earnings", "If liquidity disappears after CPI").

Every statement is conditional and proposes examination, never a
conclusion. `subjects` is carried explicitly so downstream matching is
exact rather than a substring match against rendered prose.

**Distinct from `relationship_discovery` (M27)**, which computes
persisted instrument-pair statistics. Neither imports the other.

## 7. Hypothesis Generation

Every field the milestone names: `hypothesis_id`, `title`,
`description`, `supporting_observations`, `originating_features`,
`affected_assets`, `expected_direction`, `expected_holding_period`,
`confidence`, `generation_reason` — plus `assumptions`,
`invalidation_conditions` and `data_sources` for the explanation layer.

`generation_reason` is mandatory: a hypothesis that cannot say why it
was generated is not auditable.

Confidence is capped support (two thirds) plus domain breadth (one
third). Not a probability, not calibrated — a reproducible ordering aid
whose every input is printed.

## 8. Scoring and Ranking

`scoring.py` is the **hypothesis-agnostic** primitive: a
`ScoreComponent` cannot be constructed without an explanation, and
`ScoreBreakdown` retains every component, so a total always decomposes
back into its evidence.

`ranking.py` applies it across the five dimensions the milestone names:

| Dimension | Weight |
| --- | --- |
| supporting observations | 3 |
| historical consistency | 2 |
| feature stability | 2 |
| confidence | 2 |
| regime applicability | 1 |

Ties break on `hypothesis_id` — a content address — so ranking never
inherits generation order. **Ranking never filters**: a weak hypothesis
ranks last, not away.

## 9. Duplicate Detection

Three relations, exactly those the milestone names: `identical` (same
content address), `overlapping` (Jaccard ≥ `MIN_OVERLAP`, 0.5),
`contradictory` (opposing directions over shared subject matter).

**Nothing is removed.** `recommend_merges` produces proposals; the
hypothesis set comes back unchanged. **Contradictions never produce a
merge recommendation** — merging a disagreement would destroy exactly
what is worth investigating.

## 10. Research Queue

A **projection of the ranking**, not a second ordering — entry order is
rank order, so the queue can never disagree with the ranking that
justified it. Each entry records `priority`, `estimated_value`,
`required_datasets`, `required_features` and a `validation_plan` built
from the hypothesis's own assumptions and invalidation conditions.

Merge recommendations travel alongside rather than being applied.

## 11. Explainability

Five questions, structured (not rendered — rendering would be
presentation): why it was generated, what evidence supports it, which
data sources contributed, what assumptions exist, what would invalidate
it. Nothing is recomputed, so an explanation can never disagree with the
analysis it explains.

## 12. The pipeline

`analyse(observations) -> GenerationResult` runs every stage in one
**pure** pass — no clock, no database, no writes — and retains every
intermediate result, so the chain from observation to queue entry is
inspectable end to end.

## 13. Verification

- Black, Ruff, MyPy `--strict` — clean.
- `lint-imports` — **41 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — recorded on completion.

## 14. Modularity for future capabilities

Each capability is a self-contained layer with a one-directional
dependency order, enforced by a parametrised structural test that
declares the permitted imports per layer. `observations` and `scoring`
import nothing from the package; `patterns` and `relationships` do not
import `hypotheses`. A future Anomaly Detection, Feature Discovery or
Research Planning capability plugs in as a sibling stage without
modifying hypothesis generation.

## 15. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_hypothesis_generation_regression.py` | 203 | AST determinism guards, reproducibility, equality, public interface |
| `test_hypothesis_generation_patterns.py` | 71 | Four pattern kinds, support threshold, causal-language sweep |
| `test_hypothesis_generation_scoring.py` | 67 | Scoring primitive and the five ranking dimensions |
| `test_hypothesis_generation_boundaries.py` | 63 | Layering, no-promotion, no-cycle proofs |
| `test_hypothesis_generation_hypotheses.py` | 62 | Every named field, confidence, exact subject matching |
| `test_hypothesis_generation_observations.py` | 56 | Eight domains, validation, sorting |
| `test_hypothesis_generation_relationships.py` | 52 | Four conditional forms, macro-subject carry-through |
| `test_hypothesis_generation_engine.py` | 52 | Pipeline, degenerate inputs, determinism |
| `test_hypothesis_generation_queue.py` | 48 | Queue projection, validation plans, explainability |
| `test_hypothesis_generation_duplicates.py` | 43 | Three relations, merge proposals, contradiction handling |
| **Total** | **717** | (minimum required: 400) |

All pure — no database required, as the instruction requires.
