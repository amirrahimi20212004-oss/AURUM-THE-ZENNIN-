hypothesis_engine — the Hypothesis Engine foundation: creates, manages, and tracks structured research hypotheses (Milestone 28; ADR-0030; `docs/46`). Owns schema `hypothesis_engine`. **Not a trading signal generator, not execution logic, not AI/ML/LLM.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler`/`relationship_discovery` already have.

## Status (Milestone 28 — Hypothesis Engine foundation)

`hypothesis_engine` is new this milestone.

- **Naming note**: named `hypothesis_engine`, not the bare `hypotheses`, to avoid collision with the pre-existing `aurum_core.research.hypotheses` (Milestone 1/3, DOC-15 §4) — a different, narrower system (a structural "no experiment may touch data before its hypothesis is registered" gate). See ADR-0030 Context for the full rationale. Neither module imports the other.
- **`lifecycle.py`**: `research_domain` is a deliberately **open** `str` (not a closed `Literal`) — the instruction requires "additional research domains without modification," and five known domains (`intraday`, `systematic_macro`, `statistical_arbitrage`, `behavioural_finance`, `cross_asset_relationships`) are published as `KNOWN_RESEARCH_DOMAINS` for documentation only, never a validation gate. `Origin` (5 values) and `HypothesisStatus` (6 values) stay closed `Literal`s, with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`, mirroring `challenger.lifecycle`/`discovery.lifecycle`/`research_scheduler.vocabulary`/`relationship_discovery.lifecycle`.
- **`models.py`, `db.py`**: `HypothesisRow` (insert-only) + `HypothesisEventRow` (append-only, `kind`-discriminated) + engine/session, mirrors every other module's shape.
- **`events.py`**: the low-level `record_event`/`list_events_for_hypothesis` primitives, plus the six named domain-event dataclasses the brief asked for (`HypothesisCreated`/`Accepted`/`ValidationStarted`/`Confirmed`/`Rejected`/`Archived`) as real, importable types.
- **`priorities.py`**: `compute_effective_priority` — a closed-form weighted sum (manual priority, evidence strength, relationship confidence, research freshness, supporting-observation count). No ML, no AI, no randomness. Unlike `research_scheduler`'s always-recomputed `effective_priority`, the resulting `priority_score` here is recorded as a stored, event-sourced field via `PRIORITY_ASSIGNED` (ADR-0030 Decision).
- **`evidence.py`**: `associate_evidence` — appends `EvidenceReference` pointers (kind + reference_id + optional description) to the event log. Store references only, never validate — no import path to `relationship_discovery`/`knowledge_graph` exists to validate against even if it wanted to.
- **`repository.py`**: `Hypothesis` — the assembled read model (immutable row + every derived field resolved fresh from the event log at read time), mirroring `relationship_discovery.Relationship`/`research_scheduler.ResearchJob`'s identical assembly pattern. Query functions: `list_by_domain`, `list_by_status`, `list_by_related_asset`, `list_by_relationship`, `list_by_priority`.
- **`hypotheses.py`**: `create_hypothesis` (reaches only `proposed` — always registers, no significance gate) and `assign_priority`.
- **`monitoring.py`**: `accept_hypothesis` (human/programmatic-identity-gated, mirrors `challenger.promote_challenger`), `start_validation`, `confirm_hypothesis`, `reject_hypothesis`, `archive_hypothesis`, `revalidate_hypothesis` (periodic re-confirmation of an already-`confirmed` hypothesis — never auto-demotes on failure), `summarize_monitoring`.

**Future integration** (`docs/46` §9): Relationship Discovery Engine (M27) supplies `related_relationships`/evidence references/`relationship_confidence` as plain caller-supplied values; a future Validation Engine drives `start_validation`/`confirm_hypothesis`/`reject_hypothesis`; a future Monte Carlo Engine supplies `statistical_metric` evidence; Research Scheduler (M26) could implement a `ResearchJobExecutor` for a hypothesis-generation domain — none of this is wired up yet.

See the Milestone 28 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_HYPOTHESIS_ENGINE_DATABASE_URL` (defaults to the `aurum_hypothesis_engine` role). `priorities.py` is a pure, in-memory function — no database connection needed to use it directly.
