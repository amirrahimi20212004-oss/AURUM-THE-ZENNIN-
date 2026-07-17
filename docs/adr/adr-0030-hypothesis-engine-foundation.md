# ADR-0030 — Hypothesis Engine Foundation (Milestone 28)

| Field | Value |
|---|---|
| ADR ID | ADR-0030 |
| Status | **Approved** — one naming correction made against the instruction as literally implied (see Context) |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`hypothesis_engine` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M28 marked built) |
| Creates | `docs/46-hypothesis-engine.md`; `aurum_core.hypothesis_engine` (new schema `hypothesis_engine`, new role `aurum_hypothesis_engine`) |
| Concerns | Milestone 28, exactly the scope the instruction approved — no AI, no ML, no LLMs, no trading logic, no signal generation, no execution logic |

## Context

**Naming correction: `hypothesis_engine`, not the bare `hypotheses`.** The instruction never states a literal top-level package name (unlike Milestone 26's explicit `src/aurum/research_scheduler/`), but "The Hypothesis Engine" and "hypothesis"/"hypotheses" are used throughout, and the obvious module name would be `aurum_core.hypotheses`. That name is already taken in spirit: `aurum_core.research.hypotheses` (Milestone 1/3, DOC-15 §4) already defines a `Hypothesis` ORM model, a `register_hypothesis()` function, and its own status vocabulary (`draft`/`registered`/`in_progress`/`accepted`/`rejected`/`insufficient_evidence`) — and `discovery.register_research_unit` already calls it directly, using `unit_id` as the `hypothesis_id`, per this project's established "one identity, never two ids" discipline. That older system is a **structural gate** ("no experiment may touch data before its hypothesis and metrics are registered") — a much narrower, different concern than this milestone's richer, evidence-and-priority-bearing research hypothesis model. Naming the new module the bare `aurum_core.hypotheses` would not collide at the Python level (different qualified paths), but would be genuinely confusing for every future reader — two different "Hypothesis" concepts, two different `hypothesis_id` semantics, discoverable only by knowing which import path was used. This ADR names the new module `aurum_core.hypothesis_engine` instead, and disclosed the correction here rather than silently building the collision or silently avoiding it without comment (the same discipline ADR-0028 used for its own path correction). The suggested submodule filename `hypotheses.py` is kept as-is inside the new package — `aurum_core.hypothesis_engine.hypotheses` does not collide with `aurum_core.research.hypotheses` at all, since only the top-level name was ambiguous.

**No integration point named for actual import, same situation as Milestones 26/27.** The Objective's framing ("transforms validated observations from the Relationship Discovery Engine") describes the system's eventual purpose, but the Evidence Association section is explicit about this milestone's own scope: "Store references only. Do not perform validation." That sentence is a structural instruction, not a stylistic one — it means this module must not import `relationship_discovery`/`knowledge_graph` to check that a referenced id is real, so it gets the same common-only import contract `research_scheduler`/`relationship_discovery` already have. "Relationship confidence" (one of five named priority inputs) is therefore modelled as an optional, caller-supplied `Decimal`, never fetched — the same "explicit input, never autonomously fetched" discipline `risk.AccountState`/`research_scheduler.priorities`/`relationship_discovery.monitoring` already established.

**`research_domain` is an open `str`, not a closed `Literal` — unlike every other closed vocabulary in this module.** The instruction lists five domains (Intraday, Systematic Macro, Statistical Arbitrage, Behavioural Finance, Cross-Asset Relationships) but explicitly requires "The architecture must allow additional research domains without modification" — and `research_domain` is a required stored field, unlike Milestone 27's asset classes (which were never a field at all, resolved by making the *fields* open strings). Here, the field itself must exist and must also be infinitely extensible, so `research_domain: str` carries no enforced closed set; the five named domains are published only as `KNOWN_RESEARCH_DOMAINS`, a documented reference set, never a validation gate. This deliberately differs from `Origin`/`HypothesisStatus`/`EventKind`, which stay closed `Literal`s, because the instruction imposes the "without modification" requirement on research domains only, not on origins or lifecycle states.

## Decision

### Module, schema, and import contract

Add `aurum_core.hypothesis_engine` — new schema `hypothesis_engine`, new least-privilege role `aurum_hypothesis_engine` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `research_scheduler`/`relationship_discovery` already have.

One file beyond the instruction's own "suggested modules" list is added: `db.py` (engine/session-scope helper), matching every sibling module's shape (same disclosed precedent ADR-0029 already set).

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `hypotheses` — one immutable row per hypothesis: `hypothesis_id`, `title`, `description`, `research_domain`, `origin`, `related_assets` (JSONB array), `related_relationships` (JSONB array of `relationship_discovery.relationship_id` values — stored, never dereferenced), `created_at`, `notes`. Never updated.
- `hypothesis_events` — a generic, append-only, `kind`-discriminated log (mirrors every other module's `*_events` table exactly). A hypothesis's current `status`, `evidence_references`, `confidence_score`, `priority_score`, `validation_count`, `failure_count`, and `last_review_at` are always resolved fresh from this log at read time — never mutable columns.

### Lifecycle

```
proposed          -> {accepted, rejected, archived}
accepted          -> {under_validation, rejected, archived}
under_validation  -> {confirmed, rejected, archived}
confirmed         -> {archived}
rejected          -> {archived}
archived          -> {}                                  # terminal
```

`archived` is reachable from every non-terminal status via the *same* single `archive_hypothesis()` operation — mirrors `research_scheduler.cancel()`/`relationship_discovery.retire_relationship()`'s identical "one unambiguous universal-terminal operation" precedent, not several ambiguous ones. Ten event kinds: the six named (`CREATED`→proposed, `ACCEPTED`→accepted, `VALIDATION_STARTED`→under_validation, `CONFIRMED`→confirmed, `REJECTED`→rejected, `ARCHIVED`→archived) plus four additive, disclosed bookkeeping-only kinds that never change status (same disclosure class ADR-0028/ADR-0029 already used for their own additive event kinds): `REVALIDATED`/`REVALIDATION_FAILED` (periodic re-confirmation of an already-`confirmed` hypothesis — increments `validation_count`/`failure_count` without ever un-confirming it, no automatic demotion, mirroring `relationship_discovery`'s identical "no automatic recovery" philosophy in the opposite direction), `EVIDENCE_ASSOCIATED` (Evidence Association pipeline stage — appends evidence references, no status change), and `PRIORITY_ASSIGNED` (Priority Assignment pipeline stage — records a freshly computed `priority_score`, no status change).

`REJECTED` increments `failure_count` regardless of which status it fires from (a rejection is a rejection); `VALIDATION_STARTED`/`REVALIDATED` increment `validation_count`.

### Module split (mirrors `relationship_discovery`'s exact precedent)

`hypotheses.py` reaches only the **first** status (`create_hypothesis` → `proposed`) plus `assign_priority` (Priority Assignment is framed as part of getting a hypothesis pipeline-ready, before acceptance). `evidence.py` owns `associate_evidence` (Evidence Association — legal any time before `archived`). `monitoring.py` owns every status transition from the **second** status onward (`accept_hypothesis`, `start_validation`, `confirm_hypothesis`, `reject_hypothesis`, `archive_hypothesis`, `revalidate_hypothesis`, `summarize_monitoring`) — the identical split `relationship_discovery.discovery`(candidate only)/`relationship_discovery.monitoring`(everything else) already established.

`create_hypothesis` always registers — unlike `relationship_discovery.discover_relationship`'s structural refusal of statistically insignificant candidates, there is no significance threshold to gate against here: the actual validation work is explicitly the job of a future, separate Validation Engine (out of scope this milestone), so nothing here decides pass/fail at creation time.

### Priority (deterministic, closed-form, no ML/AI/randomness)

```
priority_score = manual_weight                * manual_priority
               + evidence_strength_weight      * evidence_strength        (0 if not supplied)
               + relationship_confidence_weight * relationship_confidence  (0 if not supplied)
               + freshness_weight              * research_freshness_days
               + observation_count_weight      * supporting_observation_count
```

`research_freshness_days` (days since `created_at`) and `supporting_observation_count` (`len(evidence_references)`) are derived internally by `hypotheses.assign_priority` from the hypothesis's own already-persisted state — no external input needed for either, the same internal-derivation discipline `research_scheduler.priorities` already established for its own freshness/staleness factors. `evidence_strength`/`relationship_confidence` are optional, caller-supplied `Decimal`s (never fetched). All five weights (HP-01–05) are disclosed, reasoned, unvalidated research-default round numbers, plain dataclass fields, not routed through `aurum_core.registry` — the same precedent ADR-0028/ADR-0029 already set for their own PS-xx/RD-xx registers.

Unlike `research_scheduler`'s `effective_priority` (always recomputed on demand, never stored), `priority_score` here **is** a stored, event-sourced field — the instruction lists "Priority Score" as a required field of the hypothesis record itself, and frames "Priority Assignment" as its own explicit pipeline stage distinct from creation, so this ADR records it via a `PRIORITY_ASSIGNED` event rather than always recomputing fresh. Callers who want the current priority reflected must call `assign_priority` again with up-to-date factors.

### Evidence (store references only, never validate)

```python
EvidenceKind = Literal[
    "relationship", "statistical_metric", "market_observation",
    "research_note", "knowledge_graph_entity",
]
```

`EvidenceReference(kind, reference_id, description)` — a plain, opaque pointer. `associate_evidence` appends to the event log; nothing in this module ever dereferences a `reference_id` against `relationship_discovery`/`knowledge_graph`/anything else, per the instruction's own "do not perform validation."

### "Validation Queue Registration," resolved structurally

The instruction's own suggested module list has no `queue.py` (unlike `research_scheduler`, which needed one). This ADR resolves "Validation Queue Registration" as a pipeline label for a fact that is already true once a hypothesis exists with a queryable `status`: a future Research Scheduler/Validation Engine discovers work via `repository.list_by_status("accepted")` (or its own domain-specific pull), exactly as `research_scheduler` itself already demonstrates for a different domain. No new queue table or status is introduced.

### Explicitly out of scope (restated from the instruction, binding)

AI, machine learning, LLMs, trading signals, execution logic, an actual statistical/Monte Carlo validation engine (a future, separate milestone), a continuous worker.

## Consequences

1. **Two different "Hypothesis" concepts now exist in this codebase** (`research.hypotheses.Hypothesis`/`register_hypothesis` from Milestone 1/3, and `hypothesis_engine.repository.Hypothesis`/`create_hypothesis` from this milestone) — disclosed and deliberately kept apart by package name; neither imports the other (`hypothesis_engine` is common-only; `research` does not import `hypothesis_engine`).
2. **`create_hypothesis` never refuses** — no significance gate exists this milestone, unlike `relationship_discovery.discover_relationship`.
3. **`priority_score` is event-sourced, not always-fresh** — a deliberate difference from `research_scheduler`'s own priority design, driven by the instruction's explicit "Priority Score" field requirement and separate "Priority Assignment" pipeline stage.
4. **No automatic recovery for `REVALIDATION_FAILED`** — a confirmed hypothesis that fails a later re-check stays `confirmed` (visible via a rising `failure_count`), never auto-demoted; an operator decides whether to `reject_hypothesis`/`archive_hypothesis` explicitly.
5. **Zero changes to any existing module.** `hypothesis_engine` imports only `common`; no existing module imports it back.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 28 completion report. No commit is made per instruction.
