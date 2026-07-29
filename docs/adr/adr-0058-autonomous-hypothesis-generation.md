# ADR-0058 — Autonomous Hypothesis Generation (Milestone 56)

| Field | Value |
|---|---|
| ADR ID | ADR-0058 |
| Status | **Approved** |
| Date | 2026-07-28 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M56 marked built) |
| Creates | `docs/74-autonomous-hypothesis-generation.md`; `aurum_core.hypothesis_generation` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 56 — candidate generation only; no trade execution, no portfolio mutation, no promotion, no presentation |

## Context

**Unlike Milestone 55, the instruction's named path was available.** `aurum_core.hypothesis_generation` did not exist, and neither neighbour collides with it: `hypothesis_engine` (Milestone 28, ADR-0030) *manages* registered hypotheses and owns the accept/reject lifecycle; `relationship_discovery` (Milestone 27, ADR-0029) computes persisted instrument-pair statistics. Both were checked before any code was written, following the lesson Milestone 55 taught, and nothing imports this package back — so the "integrate with Edge Intelligence without creating dependency cycles" success criterion holds structurally rather than by inspection.

### Why hypotheses are generated but never automatically accepted

This is the milestone's own headline question, and the answer has three parts.

**A generated hypothesis has been tested by nothing.** It is a restatement of a co-occurrence a caller already recorded, phrased so that it *could* be tested. It carries no out-of-sample evidence, no validation study, and no falsification attempt. Accepting one automatically would let a pattern that survived no scrutiny enter the research record with the same standing as a validated finding.

**Volume makes the asymmetry severe.** This engine can propose far more hypotheses than a person could review, and it does so from whatever observations it is handed. An automatic promotion path would mean the rate at which unvalidated claims enter the system is bounded by compute rather than by judgement. The research queue exists precisely so a person decides what gets examined — that is the queue's purpose, not a limitation of it.

**The failure is silent and compounding.** A wrongly-promoted hypothesis does not announce itself; it becomes a premise for later work. Generating evidence and stopping there leaves every subsequent decision reviewable. This is the same reasoning that keeps Milestone 55's decay detection evidence-only (ADR-0057) and Milestone 53's planning read-only (ADR-0055), applied at the point where the system starts producing its own ideas.

Enforced structurally, not by convention: the package does not import `hypothesis_engine` or anything else that could persist a hypothesis, and a test proves no promotion or persistence function is reachable.

### Architectural boundaries

The engine consumes observations that the **caller supplies**; it reaches into no data source of its own. That is the "explicit input, never autonomously fetched" discipline already established by `edge.observations`, `operator.daily_planning.facts` and `operator.daily_briefing` (ADR-0018/0055/0056), and here it carries extra weight: an engine that both *chose* its evidence and *drew conclusions from it* could quietly select the evidence supporting the conclusion it reached. Separating the two makes the caller's selection auditable independently of the reasoning applied to it.

The contract permits `research`, `intelligence`, `knowledge_graph`, `feature_mining`, `edge_intelligence`, `hypothesis_engine` and `relationship_discovery`. In practice only `edge_intelligence` is imported, for its identifier primitive. That gap is deliberate and disclosed rather than hidden: the permission reflects what a future capability in this package may legitimately reach for, while the structural test pins what is *actually* imported today, so any widening is a visible change.

### Modular by layer — designed for a broader research-intelligence subsystem

Each capability is a self-contained module with a one-directional dependency order (`observations` → `patterns` → `relationships` → `hypotheses` → `ranking` → `duplicates`/`queue`/`explanation`), with `engine` composing and nothing importing it back. A parametrised structural test declares the permitted imports per layer and fails if any layer reaches outside them.

Two decisions follow directly from anticipating anomaly detection, feature discovery and research planning as future siblings:

* **`scoring.py` knows nothing about hypotheses.** It provides the "score, but say what fed it" primitive — a named, weighted, individually-explained component and the reduction over a set of them — and `ranking.py` applies it. Prioritising anomalies or research plans needs exactly this shape; a version embedded in hypothesis ranking would have to be copied to reach them.
* **`patterns.py` and `relationships.py` do not import `hypotheses.py`.** Pattern Discovery is independently usable, so a future anomaly detector consumes it without touching hypothesis generation. Tests pin both.

No placeholder implementations were added, per the instruction.

### Never claim causation — enforced by vocabulary

`PatternKind` contains no causal term (`co_occurrence`, `divergence`, `concentration`, `regime_association`), and every generated statement is phrased "observed together with" or "observed alongside". A regression test greps every statement the module can emit against a banned causal vocabulary (`causes`, `drives`, `leads to`, `because`, `implies`, `predicts`, …). Relationship statements are conditional — "if X, then Y is worth examining" — which is a proposal; "X causes Y" would be a claim the engine has no basis to make.

Support counts are reported as integers with their window, never as rates, because a rate invites a significance reading the underlying counts may not support.

### Never silently discard — enforced by return type

Duplicate detection returns *findings and recommendations*; the hypothesis set it is given comes back unchanged, and `recommend_merges` has no way to merge. A false positive there destroys a distinct idea, and "these two look similar" is a weaker signal than it appears — two hypotheses over the same asset pair can differ in exactly the way that matters. Recommending a merge costs a review; performing one silently loses the idea.

**Contradictory pairs never produce a merge recommendation.** Two hypotheses that disagree are the most informative pair this module can surface; merging them would destroy exactly the disagreement worth investigating. Ranking likewise never filters — a weak hypothesis ranks last, not away.

### Explainability

Every hypothesis answers the five questions the milestone names, as a structured type rather than rendered prose (rendering would be presentation, which is prohibited). Nothing in `explanation.py` recomputes anything, so an explanation can never disagree with the analysis it explains. Every score line decomposes into named components with individual explanations — a `ScoreComponent` cannot be constructed without one.

The generation confidence is deliberately simple and fully stated (capped support two thirds, domain breadth one third). It is **not** a probability and makes no claim to calibration; it is a reproducible ordering aid whose every input is printed. An opaque learned score would rank more sharply and would violate "every score must be explainable".

### Two bugs found during verification, both fixed

**Substring subject matching.** `generate_hypothesis` originally resolved supporting observations by testing `observation.subject in relationship.antecedent` — a substring check against rendered prose, so a subject `A` would match an antecedent `AAPL strengthening` and pull in unrelated observations. `CandidateRelationship` now carries an explicit `subjects` tuple and matching is exact membership.

**Missing dataset in the research queue.** A sequence relationship pairs a macro event with a persistent subject, but the macro event was not among the relationship's subjects, so a queue entry titled "CPI occurring versus …" listed only `feature_store` and omitted `macro_calendar` — sending a researcher to start work they could not begin. Sequence relationships now carry the macro subject explicitly. Both are covered by regression tests.

## Decision

Create `aurum_core.hypothesis_generation` as a schema-less, read-only package of eleven modules, layered as described above, implementing the seven components Milestone 56 names: Hypothesis Generator, Pattern Discovery, Relationship Discovery, Hypothesis Ranking, Duplicate Detection, Research Queue and Explainability.

## Consequences

1. **Nothing is persisted**, so a generation run is reproducible from its observations rather than retrievable. Every identifier is a content address, which makes that reproduction verifiable.
2. **The caller owns evidence selection.** The engine cannot compensate for a biased observation set; the hypothesis assumptions say so explicitly, and a reviewer is expected to check it.
3. **The permitted-but-unimported upstreams are a deliberate gap.** The contract is wider than today's imports; the structural test is the narrower, enforced statement.
4. **The overlap threshold is strict.** Hypotheses generated from genuinely distinct relationships typically share only their asset (Jaccard ≈ 0.11) and are correctly *not* reported as duplicates. A test documents this so the behaviour is not mistaken for a detection failure.
5. **Confidence is not calibrated** and must not be read as a probability. It orders candidates; it does not estimate truth.
6. **The engine proposes; a person disposes.** There is no automated path from queue to research execution, by design. Building one is a future milestone's decision, and would need its own ADR.
7. **No migration slot was consumed**, so the next milestone needing persistence takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 717 tests.
- `lint-imports` — **41 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — see `docs/74` §13.
