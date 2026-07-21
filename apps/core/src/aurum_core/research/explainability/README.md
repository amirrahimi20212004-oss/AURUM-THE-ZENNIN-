research.explainability — the Explainability Engine: deterministic, immutable explanations for research decisions — why an edge was created or is still active, why an opportunity received its ranking, why a research task was scheduled, what evidence contributed most, and what changed since the previous evaluation (Milestone 47; ADR-0049; `docs/65`). **Extends** `aurum_core.research` (Milestone 3) — a fourth subpackage alongside its own siblings `edge_lifecycle` (Milestone 44), `opportunity_ranking` (Milestone 45), and `autonomous_orchestrator` (Milestone 46) — no new bounded context: same schema `research`, same role `aurum_research`, same import contract. **Not analytics, not opportunity ranking, not research scheduling, not portfolio management, not capital allocation, not trade execution, not AI/LLM/ML/natural-language generation/probabilistic reasoning.**

## Status (Milestone 47 — Explainability Engine)

`research.explainability` is new this milestone. `edge_lifecycle`'s/`opportunity_ranking`'s/`autonomous_orchestrator`'s own pre-existing files are extended by addition only (zero changes) — this module reads all three siblings' already-computed facts through their own public interfaces only, and never calls a mutator on any of them.

- **No naming collision** — a repository-wide search for `Explanation`/`Explainability` found only one unrelated code comment (`strategies.framework.outputs`). Unlike `edge_lifecycle` (against `aurum_core.edge`) or `autonomous_orchestrator` (a three-way collision against `research_scheduler`/`research_orchestrator`), this milestone required no disambiguation. See ADR-0049 Context.
- **The first subpackage in this arc to integrate with three sibling subpackages at once** — `edge_lifecycle`, `opportunity_ranking`, and `autonomous_orchestrator` are all read directly, and the first whose every sibling integration is strictly read-only (`assemble_*`/`get_*`/`list_*` only, never a mutator).
- **Four entities**: `Explanation` (lifecycle-bearing, four states), `ExplanationSection` (immutable, one row per structurally-applicable section — `summary` mandatory), `ExplanationEvidence` (immutable, opaque snapshot pointers with caller-supplied `contribution_score`). `ExplanationHistory` is the public, assembled form of the explanation's own append-only event log (mirrors `EdgeLifecycleEvent`'s precedent) — satisfies "Retrieve Explanation History" directly.
- **Four-state lifecycle**, `archived` reachable from every non-terminal status via one universal `archive_explanation()`. `generated → superseded` is a legal direct skip, mirroring `opportunity_ranking.evaluate_opportunity`'s/`autonomous_orchestrator.schedule_task`'s identical precedent.
- **All four event kinds are named directly by the instruction** — `ExplanationGenerated`, `ExplanationPublished`, `ExplanationSuperseded`, `ExplanationArchived` — no ADR invention needed beyond the universal archive escape hatch itself.
- **Every fact-bearing section is read directly from governed sibling data at generation time** — `Health`/`Ranking`/`Scheduling` are never caller-supplied summaries. The sole caller-supplied input is Evidence contribution weighting (`EvidenceInput`), since judging what contributed is an editorial call this module cannot derive without performing the analytics its own instruction forbids.
- **`KNOWN_ANALYSIS_TYPES` is imported directly from `edge_lifecycle`**, not reimplemented — a disclosed departure from the `compute_age_in_days`-style "reimplement independently" convention, since a bare parameterless label set has no legitimate way to diverge between modules.
- **Section applicability and Confidence's own denominator are both target-type-dependent and deterministic** — `edge`: `{evidence, health, historical_changes}`; `opportunity`: `{evidence, health, ranking, historical_changes}`; `research_task`: `{evidence, scheduling, historical_changes}`; `summary`/`confidence` are unconditional.
- **`target_status_at_generation`** — an ADR-added field capturing the target's own status once, at generation time, eliminating any need to replay a sibling's historical event log to answer "what was the status back then."
- **Comparison is a pure, read-only function, never its own table** — `compare_explanations` diffs two already-persisted `Explanation` snapshots; the same underlying diff helper (`comparison.build_comparison`) is reused internally to build each new explanation's own `historical_changes` section against its immediate predecessor.
- **Supersession key is `(target_type, target_id)`** — the coarsest-grained key this arc has used, since exactly one "current" explanation per target object is the correct invariant here.
- **`lifecycle.py`**: `ExplanationStatus` (four-value `Literal`), `ExplanationEventKind` (four-value `Literal`), `ExplanationTargetType`/`ExplanationSectionType` (both closed, structurally validated), `_EXPLANATION_TRANSITIONS`, `assert_legal_explanation_transition`.
- **`models.py`** reuses `research.models.Base` directly — `ExplanationRow`/`ExplanationEventRow`/`ExplanationSectionRow`/`ExplanationEvidenceRow`, all insert-only.
- **`events.py`**: `record_event`/`list_events_for_explanation` (reusing `research.db.session_scope` directly), plus all four event dataclasses.
- **`facts.py`**: `gather_edge_facts`/`gather_opportunity_facts`/`gather_research_task_facts` — the sole point of contact with the three siblings, read-only.
- **`sections.py`**: pure `dict[str, str]` section-content builders, plus `APPLICABLE_OPTIONAL_SECTIONS`.
- **`generation.py`**: `generate_explanation` — the sole creation entry point, with per-target-key supersession.
- **`lifecycle_ops.py`**: `publish_explanation`, `archive_explanation` (universal escape hatch).
- **`comparison.py`**: `ExplanationComparison`, `build_comparison`, `comparison_to_section_content`, `compare_explanations`.
- **`repository.py`**: assembly for all three persisted entities (same monotonic status-index technique as every prior milestone), plus queries by edge/opportunity/task, version, status, and current-for-target lookups.
- **`monitoring.py`**: count, latest, most-revised, average evidence/size, age, publication/target-type distribution.

See ADR-0049 and `docs/65-explainability-engine.md` for the full design record.

### Local setup

No new environment variable — reuses `AURUM_RESEARCH_DATABASE_URL` (Milestone 3) directly, since this is the same schema/role as its own siblings `edge_lifecycle`/`opportunity_ranking`/`autonomous_orchestrator`.
