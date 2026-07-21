# /docs/65-explainability-engine.md

# Project Aurum — Explainability Engine (Milestone 47)

| Field | Value |
|---|---|
| Document ID | DOC-65 |
| Status | APPROVED-DRAFT (new, Milestone 47; ADR-0049) |
| Module home | `aurum_core.research.explainability`; **extends** the existing `research` schema/role (Milestone 3/44/45/46) — no new bounded context |
| Amends | `docs/03` §2/§3 (`research` extension note); `docs/41` §11 (M47 marked built) |

---

## 1. Purpose and Honesty Statement

The Explainability Engine produces deterministic, immutable explanations for research decisions: why an edge was created or is still active, why an opportunity received its ranking, why a research task was scheduled, what evidence contributed most, and what changed since the previous evaluation. It explains research decisions. It performs no analytics, ranks no opportunities, schedules no research, and executes no workflow. It implements no AI, no LLM, no machine learning, and no natural-language generation — every explanation is assembled from deterministic templates over already-governed facts.

**Not a duplicate of, or a replacement for, any analytics subpackage.** `analytics.correlation`/`.cointegration`/`.lead_lag`/`.regime` (Milestones 40-43) compute real statistics; this module never imports `aurum_core.analytics` and treats every analysis reference as opaque, exactly as `edge_lifecycle.EdgeEvidence` already does (Milestone 44).

**Not a duplicate of `edge_lifecycle`, `opportunity_ranking`, or `autonomous_orchestrator`.** Each of those three modules *makes* a governed decision (health evaluation, ranking, scheduling); this module never calls a mutator on any of them — it only reads their already-persisted facts (`assemble_*`/`get_*`/`list_*`) and assembles a structured record of *why* those decisions look the way they currently do. See ADR-0049 Context for the full disclosure, including the naming-collision check performed (no collision found).

## 2. Scope and Non-Goals

**In scope**: generating deterministic, versioned explanations for an edge, opportunity, or research task from already-governed facts; recording opaque evidence references with caller-supplied contribution weighting; a four-state immutable lifecycle with automatic per-target supersession; deterministic, closed-form explanation comparison (score/health/ranking/lifecycle/evidence/scheduling changes); a fully immutable explanation-history log; monitoring queries over count, revision frequency, evidence/section size, age, and distribution.

**Explicitly out of scope**: AI, LLMs, machine learning, analytics, opportunity ranking, research scheduling, portfolio management, capital allocation, trade execution, natural-language generation, probabilistic reasoning. This module never imports `aurum_core.analytics` and never calls a `register_*`/`evaluate_*`/`schedule_*`/`archive_*` mutator on `edge_lifecycle`/`opportunity_ranking`/`autonomous_orchestrator` — it only ever reads their already-persisted facts.

## 3. Vocabulary

### 3.1 Explanation status (closed — four states)

```python
ExplanationStatus = Literal["generated", "published", "superseded", "archived"]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_explanation()`.

### 3.2 Target type (closed — three supported targets, per the instruction)

```python
ExplanationTargetType = Literal["edge", "opportunity", "research_task"]
```

A closed set — the instruction names exactly these three supported targets, with no "future target type" extensibility requirement (contrast `KNOWN_TASK_TYPES`/`KNOWN_RANKING_INPUTS`, both deliberately open).

### 3.3 Section type (closed — seven supported sections, `Summary` mandatory)

```python
ExplanationSectionType = Literal[
    "summary", "evidence", "health", "ranking",
    "scheduling", "historical_changes", "confidence",
]
```

`summary` is present in every explanation; every other section is included only if structurally applicable to the target type **and** the underlying fact exists (§5.3).

### 3.4 Event kinds (all four named directly by the instruction — no ADR invention needed)

`ExplanationGenerated`, `ExplanationPublished`, `ExplanationSuperseded`, `ExplanationArchived`.

### 3.5 Known analysis types (imported directly from `edge_lifecycle`, not reimplemented)

```python
from aurum_core.research.edge_lifecycle import KNOWN_ANALYSIS_TYPES
# frozenset({"correlation", "cointegration", "lead_lag", "regime"})
```

Documentation only — never validated against (ADR-0049 Context: a bare label set has no legitimate way to diverge between modules, unlike a parameterized formula).

## 4. Data Model

### 4.1 `explanations` (insert-only)

`explanation_id` (PK), `target_type` (closed, one of §3.2), `target_id` (validated against the corresponding sibling), `version` (sequential per `(target_type, target_id)`, starting at 1), `target_status_at_generation` (the target's own status, captured once — ADR-0049 Context), `created_at`. `status` resolved from `explanation_events`.

### 4.2 `explanation_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `explanation_id`, `kind`, `payload`, `recorded_at`. Exposed publicly as `ExplanationHistory` — satisfies "Retrieve Explanation History" directly, no separate table (mirrors `EdgeLifecycleEvent`'s precedent).

### 4.3 `explanation_sections` (insert-only, immutable, zero or more per explanation)

`explanation_section_id` (PK), `explanation_id` (validated), `section_type` (closed, one of §3.3), `content` (JSONB `dict[str, str]`, Decimal-as-string convention), `created_at`.

### 4.4 `explanation_evidence` (insert-only, immutable, zero or more per explanation)

`explanation_evidence_id` (PK), `explanation_id` (validated), `analysis_type` (open string, documented via `KNOWN_ANALYSIS_TYPES`), `analysis_reference` (opaque, never dereferenced), `contribution_score` (`Decimal`, `[0, 1]`, caller-supplied), `created_at`. A snapshot copy at generation time — never a live reference (ADR-0049 Context).

## 5. Lifecycle and Generation

### 5.1 States and legal transitions

```
generated  -> {published, superseded, archived}
published  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_explanation()`. `generated -> superseded` (skipping `published`) is legal and expected, mirroring `opportunity_ranking`'s `evaluated -> superseded`/`autonomous_orchestrator`'s `scheduled -> superseded` precedent (ADR-0049 Context).

### 5.2 Generating an explanation

```
generate_explanation(target_type, target_id, at, evidence=(), explanation_id=None) -> Explanation
    -> validates target_type is one of "edge"/"opportunity"/"research_task"
    -> validates each evidence entry (non-blank analysis_type/analysis_reference,
       contribution_score in [0, 1])
    -> gathers facts directly from the corresponding sibling (raises LookupError
       if target_id does not exist there)
    -> computes version = 1 + (version of the latest prior explanation for this
       (target_type, target_id), if any)
    -> builds every structurally-applicable section whose underlying fact exists
       (§5.3), always including "summary" and "confidence"
    -> if evidence was supplied, builds "evidence"
    -> if a prior explanation exists for this target, diffs against it and
       builds "historical_changes"
    -> creates a new Explanation (status "generated"), fires ExplanationGenerated
    -> writes every ExplanationSection and ExplanationEvidence row
    -> if another explanation shares the same (target_type, target_id) key and is
       not yet "superseded"/"archived": that explanation transitions to
       "superseded", fires ExplanationSuperseded
```

### 5.3 Section applicability (deterministic, per target type — never caller-chosen)

| Section | edge | opportunity | research_task |
|---|---|---|---|
| `summary` | always | always | always |
| `evidence` | if evidence supplied | if evidence supplied | if evidence supplied |
| `health` | if `EdgeHealth` recorded | if `OpportunityScore` recorded | never |
| `ranking` | never | if `OpportunityRanking` recorded | never |
| `scheduling` | never | never | if `ResearchSchedule`/`ResearchExecution` recorded |
| `historical_changes` | if a prior explanation exists for this target | same | same |
| `confidence` | always | always | always |

### 5.4 Publishing and archiving

```
publish_explanation(explanation_id, at) -> Explanation
    -> validates explanation exists and is status "generated"
    -> fires ExplanationPublished (generated -> published)

archive_explanation(explanation_id, at, reason) -> Explanation
    -> legal from any non-terminal status
    -> fires ExplanationArchived (-> archived), requires a reason
```

### 5.5 Comparison (pure, read-only — never persisted as its own table)

```
compare_explanations(old_explanation_id, new_explanation_id, at) -> ExplanationComparison
    -> validates both explanations exist and share the same (target_type, target_id)
    -> loads each one's own persisted sections/evidence
    -> returns score_changes, health_changes, ranking_changes, lifecycle_transitions,
       new_evidence, removed_evidence, scheduling_changes
```

`generate_explanation`'s own `historical_changes` section is built via the same underlying diff helper, applied against the immediately-prior explanation for the same target (ADR-0049 Context).

## 6. References (validated intra-context, never dereferenced beyond `edge_lifecycle`/`opportunity_ranking`/`autonomous_orchestrator`)

`Explanation.target_id` is validated to exist against the corresponding sibling based on `target_type` — all three are sibling subpackages under `research`, so these are ordinary intra-package references, not opaque cross-module pointers. `ExplanationEvidence.analysis_reference` remains opaque and is never dereferenced, mirroring `EdgeEvidence.analysis_reference`'s identical precedent (Milestone 44).

## 7. Repository Operations

**Explanation**: `generate_explanation` (Register Explanation), `get_explanation_row`, `assemble_explanation` (Retrieve Explanation), `get_latest_explanation_for_target` (Retrieve Latest Explanation), `get_explanation_by_version` (Retrieve Explanations by Version), `list_explanations_by_target`/`list_explanations_by_edge`/`list_explanations_by_opportunity`/`list_explanations_by_task` (Retrieve Explanations by Edge/Opportunity/Task), `list_explanations_by_status` incl. `list_archived_explanations` (Retrieve Archived Explanations).

**ExplanationHistory**: `list_explanation_history` (Retrieve Explanation History).

**ExplanationSection**: `list_sections_for_explanation`.

**ExplanationEvidence**: `list_evidence_for_explanation`.

## 8. Monitoring Queries

Explanation count (`compute_explanation_count()`), latest explanations (`list_latest_explanations(limit)`), most revised explanations (`list_most_revised_explanations(limit)`, targets grouped by `(target_type, target_id)` ranked by highest current `version`), average evidence count (`compute_average_evidence_count()`), average explanation size (`compute_average_explanation_size()`, mean `ExplanationSection` count per explanation), explanation age (`compute_explanation_age(explanation_id, at)`, exact `Decimal` days), publication distribution (`compute_publication_status_distribution()`), target-type distribution (`compute_target_type_distribution()`).

## 9. Explanation Content and Confidence

### 9.1 Confidence — a closed-form completeness ratio per target type

```
applicable_optional_sections(edge)           = {evidence, health, historical_changes}
applicable_optional_sections(opportunity)     = {evidence, health, ranking, historical_changes}
applicable_optional_sections(research_task)   = {evidence, scheduling, historical_changes}

confidence_score = |present optional sections ∩ applicable optional sections|
                    / |applicable optional sections|
```

A closed-form ratio over already-known, already-persisted facts — never a probability, never resampled or fitted (ADR-0049 Context).

### 9.2 Input validation (reject, never silently substitute)

1. `target_type` must be one of `"edge"`/`"opportunity"`/`"research_task"`; `target_id` must exist against the corresponding sibling.
2. Every evidence entry's `analysis_type`/`analysis_reference` must be non-blank; `contribution_score` must be in `[0, 1]`.
3. `publish_explanation` requires status `"generated"`; `archive_explanation` requires a non-blank `reason`.
4. `compare_explanations` requires both explanations to exist and share the same `(target_type, target_id)`.

Every failure raises `ValueError`/`ExplanationLifecycleError`/`LookupError` immediately; no row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|target_type, target_id, evidence| GEN[explainability/generation.py\ngenerate_explanation]
    CALLER -->|explanation_id| PUB[explainability/lifecycle_ops.py\npublish_explanation]
    CALLER -->|explanation_id, reason| ARCH[explainability/lifecycle_ops.py\narchive_explanation]
    CALLER -->|old_id, new_id| CMP[explainability/comparison.py\ncompare_explanations]
    GEN -->|assemble_edge, get_latest_edge_health, list_edge_evidence| ELC[research.edge_lifecycle]
    GEN -->|assemble_opportunity, get_opportunity_score_for_opportunity, get_latest_ranking_for_opportunity| ORK[research.opportunity_ranking]
    GEN -->|assemble_research_task, get_schedule_for_task, get_execution_for_task| AO[research.autonomous_orchestrator]
    GEN --> FACTS[explainability/facts.py]
    GEN --> SEC[explainability/sections.py]
    GEN --> CMP
    GEN --> REPO[explainability/repository.py]
    PUB --> REPO
    ARCH --> REPO
    CMP --> REPO
    REPO --> DB[(research schema)]
    REPO --> EVENTS[explainability/events.py]
    EVENTS --> DB
```

## 11. Sequence Diagram — generation, supersession, publication, comparison

```mermaid
sequenceDiagram
    participant C as Caller
    participant Gen as generation.py
    participant ELC as edge_lifecycle
    participant ORK as opportunity_ranking
    participant AO as autonomous_orchestrator
    participant Repo as repository.py
    participant Cmp as comparison.py

    C->>Gen: generate_explanation(target_type="edge", target_id, evidence)
    Gen->>ELC: assemble_edge, get_latest_edge_health, list_edge_evidence
    Gen->>Repo: get_current_explanation_for_target
    Repo-->>Gen: prior Explanation (or None)
    Gen->>Cmp: build_comparison(prior sections, new sections) [if prior exists]
    Gen->>Repo: insert_explanation + sections + evidence + ExplanationGenerated
    Gen->>Repo: ExplanationSuperseded on prior [if prior exists]
    Repo-->>C: Explanation (generated)

    C->>Repo: publish_explanation(explanation_id)
    Repo-->>C: Explanation (published)

    C->>Cmp: compare_explanations(old_id, new_id)
    Cmp->>Repo: load sections/evidence for both
    Repo-->>C: ExplanationComparison
```

## 12. Explanation Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> generated: ExplanationGenerated
    generated --> published: ExplanationPublished
    generated --> superseded: ExplanationSuperseded
    published --> superseded: ExplanationSuperseded
    generated --> archived: ExplanationArchived
    published --> archived: ExplanationArchived
    superseded --> archived: ExplanationArchived
    archived --> [*]
```

## 13. Import Contract

Unchanged: `research` (including this new `explainability` subpackage) keeps its existing, already-broad import contract. No new import-linter contract is needed — `explainability` imports only its own siblings `edge_lifecycle`/`opportunity_ranking`/`autonomous_orchestrator` (ordinary intra-`research` imports) plus `research.db`/`research.models.Base`/`common`. It never imports `aurum_core.analytics`.

## 14. Statistical/Design Limitations (required disclosure)

Explanations are a deterministic assembly of already-governed facts read at generation time, plus caller-supplied evidence contribution weighting — never a probability, a forecast, or the output of any search/optimisation/generative procedure. No section's text is generated by a language model; every string is produced by a fixed, deterministic Python template over already-typed data. Confidence is a completeness ratio, not a statistical confidence interval or a model's own certainty. This module performs no independent verification of `edge_lifecycle`/`opportunity_ranking`/`autonomous_orchestrator`'s own facts — an explanation is only as accurate as the governed data it reads, and reproducing it against the same underlying rows at a later time will always produce the same content, since none of those rows are ever mutated after insert.

## 15. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the direct `generated -> superseded` skip and the universal `archive_explanation` escape hatch); the monotonic-status-index derivation under repeated events; fact-gathering for all three target types (including the `LookupError` path for an unknown target); section-applicability and content-building for every (target type, section type) combination, including absence when the underlying fact is missing; the confidence completeness ratio against hand-computed worked examples per target type; evidence validation (blank strings, out-of-range contribution scores); per-target-key supersession; comparison (score/health/ranking/lifecycle/new-evidence/removed-evidence/scheduling changes) against hand-constructed explanation pairs, including the cross-target rejection case; repository operations (duplicate protection, validated foreign keys, every named "Retrieve" query); monitoring queries (count, latest, most-revised, average evidence/size, age, publication/target-type distribution); schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.analytics`. Target: ≥300 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0049` (extends the `research` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `explainability` subpackage (this doc) | Legality unit tests |
| §5.2-5.3 Generation | — | Fact-gathering/section-applicability unit tests |
| §5.5/§9 Comparison/Confidence | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-65.*
