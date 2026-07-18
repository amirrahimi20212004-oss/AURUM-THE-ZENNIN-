# ADR-0033 — Behavioural Finance Engine Foundation (Milestone 31)

| Field | Value |
|---|---|
| ADR ID | ADR-0033 |
| Status | **Approved** |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`behavioural_finance` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M31 marked built) |
| Creates | `docs/49-behavioural-finance-engine.md`; `aurum_core.behavioural_finance` (new schema `behavioural_finance`, new role `aurum_behavioural_finance`) |
| Concerns | Milestone 31, exactly the scope the instruction approved — no AI, no ML, no LLMs, no trading logic, no signal generation |

## Context

**Naming: no collision, so the bare `behavioural_finance` is used — unlike ADR-0030/0031/0032.** No existing module is named `behavioural_finance`, `behaviour`, or similar; the closest adjacent concept is `hypothesis_engine.Origin`'s existing `"behavioural_observation"` value (ADR-0030) — a label this new module's future output is expected to feed, not a competing implementation. This mirrors ADR-0029's own resolution for `relationship_discovery` (kept the bare name because no real collision existed) rather than ADR-0030/0031/0032's "keep 'Engine' in the name" correction (which was needed only because a genuine, already-implemented, confusable system existed under a near-identical bare name in each of those three cases).

**No integration point named for actual import, same situation as Milestones 26–30.** "Related Relationships," "Related Hypotheses," and "Supporting Evidence References" are required fields, but the Documentation section's own closing instruction — "Document future integration with: Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Knowledge Graph, Research Scheduler, Decision Engine ... **without implementing those systems**" — is the identical phrasing every prior ADR in this arc already used to mean no actual import this milestone. `related_relationships`/`related_hypotheses` are therefore opaque, caller-supplied `str` tuples, never dereferenced — the same "store references only" discipline ADR-0030 established for its own `related_relationships` field, now extended with a sixth evidence kind, `validation_record` (pointing at `validation_evidence_engine.Validation` records — a natural evidence source that did not exist when ADR-0030's five kinds were fixed).

**`observation_type` (the behavioural category) and `market_regime` are open `str` fields, not closed vocabularies — mirrors the ADR-0030 resolution exactly, twice over.** The instruction lists twelve named categories and requires "future categories without modification" — the identical "supported X... but must allow future X without modification" pattern already resolved for `hypothesis_engine.research_domain`. `market_regime` gets the same treatment for a second, independent reason: `intelligence.RegimeEngine` already owns a real, closed regime-classification vocabulary, and this common-only module has no import path to it and should not hardcode a second, independently-drifting copy of that vocabulary. Both fields are therefore plain, unvalidated `str`s; the twelve named categories are published only as `KNOWN_BEHAVIOURAL_CATEGORIES`, a documented reference set, never a gate.

**Review is required before a verdict.** The instruction separates "Review workflow" from registration and lists `Reviewed` as its own status between `Observed` and `Accepted`/`Rejected` — this ADR reads that as substantive, not decorative: an observation cannot be accepted or rejected without first being reviewed, mirroring `validation_evidence_engine`'s own `pending`→`running`→{`passed`,`failed`} shape (ADR-0031) exactly, applied here as `observed`→`reviewed`→{`accepted`,`rejected`}.

**Acceptance is human/programmatic-identity-gated, an ADR-added requirement beyond the instruction's literal text.** The instruction names no `accepted_by`-style field, but every prior "acceptance"-shaped promotion in this codebase (`challenger.promote_challenger`, `discovery.approve_research_unit`, `relationship_discovery.activate_relationship`, `hypothesis_engine.accept_hypothesis`) requires a non-empty identity string. This ADR applies the same precedent here rather than silently omitting it.

## Decision

### Module, schema, and import contract

Add `aurum_core.behavioural_finance` — new schema `behavioural_finance`, new least-privilege role `aurum_behavioural_finance` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine` already have.

One file beyond the instruction's own "suggested modules" list is added: `db.py` (engine/session-scope helper), matching every sibling module's shape (same disclosed precedent every prior milestone's own ADR already set).

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `observations` — one immutable row per observation: `observation_id`, `observation_type` (open), `description`, `related_assets` (JSONB array), `market_regime` (open, nullable), `related_relationships` (JSONB array, opaque), `related_hypotheses` (JSONB array, opaque), `observed_at`, `notes`. Never updated.
- `observation_events` — a generic, append-only, `kind`-discriminated log (mirrors every other module's `*_events` table exactly). An observation's current `status`, `confidence_score`, `evidence_references`, and `last_review_at` are always resolved fresh from this log at read time — never mutable columns.

### Lifecycle

```
observed -> {reviewed, archived}
reviewed -> {accepted, rejected, archived}
accepted -> {archived}
rejected -> {archived}
archived -> {}                        # terminal
```

`archived` reachable from every non-terminal status via the *same* single `archive_observation()` operation — mirrors every prior module's universal-terminal precedent. **Five event kinds, all named by the instruction itself, and — a first for this arc — no additive creation event is needed**: `OBSERVED` (→observed) is itself the instruction's own first named event, unlike every prior milestone in this session (M26–M30), each of which needed to invent an additive `CREATED`/`DISCOVERED` kind because none of that milestone's own named events reached the first status. `REVIEWED` (→reviewed, optionally updates `confidence_score`), `ACCEPTED` (→accepted, identity-gated, optionally updates `confidence_score`), `REJECTED` (→rejected), `ARCHIVED` (→archived) round out the five. One additive, disclosed kind remains necessary: `EVIDENCE_ASSOCIATED` (bookkeeping only, no status change) — the identical "Evidence Association" seam `hypothesis_engine.evidence` already established.

### Evidence (store references only, never evaluate)

```python
EvidenceKind = Literal[
    "statistical_observation", "market_observation", "relationship",
    "knowledge_graph_entity", "validation_record", "research_note",
]
```

`EvidenceReference(kind, reference_id, description)` — a plain, opaque pointer, identical shape to `hypothesis_engine.EvidenceReference`, extended with `validation_record` as a sixth kind (`validation_evidence_engine` did not exist when ADR-0030 fixed its own five). `associate_evidence` only appends to the event log; nothing in this module ever dereferences a `reference_id`, per the instruction's own "do not evaluate evidence."

### Module split (mirrors every prior module in this arc)

`observations.py` reaches only the first status (`register_observation` → `observed`, always registers, no gate — there is no significance test here either). `evidence.py` owns `associate_evidence` (legal any time before `archived`). `monitoring.py` owns every transition from `reviewed` onward (`review_observation`, `accept_observation`, `reject_observation`, `archive_observation`, `summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

AI, machine learning, LLMs, trading signals, execution logic, a continuous worker.

## Consequences

1. **No additive creation event was needed** — the instruction's own `BehaviourObserved` already reaches the first status, unlike M26–M30, each of which had to disclose an invented `CREATED`/`DISCOVERED` kind.
2. **`observation_type`/`market_regime` are both open, unvalidated `str`s** — twelve named categories and any regime label are accepted without a closed-vocabulary gate, satisfying "without modification" literally for both.
3. **`register_observation` never refuses** — no significance gate exists this milestone, mirroring `hypothesis_engine.create_hypothesis`/`validation_evidence_engine.create_validation`/`monte_carlo_scenario_engine.create_simulation`, not `relationship_discovery.discover_relationship`'s structural refusal.
4. **Acceptance requires a non-empty identity** (`accepted_by`) — an ADR-added requirement, not in the instruction's literal field list, justified by every prior "acceptance" precedent in this codebase.
5. **Zero changes to any existing module.** `behavioural_finance` imports only `common`; no existing module imports it back.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 31 completion report. No commit is made per instruction.
