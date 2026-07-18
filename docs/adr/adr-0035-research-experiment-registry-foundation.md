# ADR-0035 — Research Experiment Registry Foundation (Milestone 33)

| Field | Value |
|---|---|
| ADR ID | ADR-0035 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`research_registry` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M33 marked built) |
| Creates | `docs/51-research-experiment-registry.md`; `aurum_core.research_registry` (new schema `research_registry`, new role `aurum_research_registry`) |
| Concerns | Milestone 33, exactly the scope the instruction approved — no research, no optimisation, no AI, no statistical calculations |

## Context

**Why Aurum needs permanent research memory.** Six research modules now exist (`relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `market_universe`), each with its own local lifecycle and event log — but none of them is a cross-cutting ledger of *what research was actually performed, by which module, referencing which hypothesis, relationship, or strategy*. Without a shared registry, there is no single place to answer "what has Aurum ever tried" across the whole platform, and no way to prevent the same research question being re-run from scratch by a future module that has no visibility into a sibling's prior attempts. `research_registry` is that ledger — the instruction's own framing, "the permanent institutional memory of Aurum," is read literally: every module eventually records a completed piece of research here via an open, caller-supplied `source_module` field, never a fixed enumeration.

**Why this module owns research provenance — and why it is not a duplicate of `research.experiments` or `registry`.** Two existing, similarly-named systems could be mistaken for this one:
- `aurum_core.research.experiments` (Milestone 4, DOC-15 §9.1) is a narrow, tightly-coupled experiment tracker for exactly one pipeline: it structurally refuses to create an experiment for an unregistered/draft hypothesis, computes its own `trial_number`, and is wired directly into `research.execution.TradeResult`/`research.hypotheses`/`research.metrics` — real backtest/walk-forward/robustness output, not an arbitrary cross-module fact.
- `aurum_core.registry` (Milestone 1) is an entirely different concern: immutable strategy/config/risk-profile *versions* and promotion states — deployable-artifact versioning, not research provenance.

`research_registry` is deliberately the first truly module-agnostic research ledger in the platform: `source_module` is an open string precisely because it must describe research performed by any module, including ones that do not exist yet — the same open-field resolution `hypothesis_engine.research_domain` (ADR-0030) and `market_universe.relationship_type` (ADR-0034) already established for "must support future X." Neither `research.experiments` nor `registry` is imported by this module, and neither imports it back.

**Why experiments are immutable historical records, and why failed experiments are preserved.** The `research_experiments` row is inserted once and never updated (docs/02 P-06) — every subsequent fact (status, timestamps, evidence) is resolved fresh from `experiment_events` at read time, the same append-only discipline every module since Milestone 26 already follows. Because the schema-owning role has no UPDATE or DELETE grant, a `rejected` or `archived` experiment cannot be scrubbed from history even by application-layer code choosing to — a failed piece of research is exactly as durable a fact as a successful one, and remains queryable (`list_rejected`, `list_archived`) so a future researcher can see it was already tried and why it did not pan out, rather than silently re-running it.

**Why results are separate entities.** An experiment's identity — what was attempted, by which module, against which hypothesis/relationship/strategy/dataset/parameter set — is fixed at creation and never changes. The *analytical outcome* of that attempt (confidence, validation status, a human-readable summary) is a distinct fact that may be recorded once an experiment reaches `completed`, and nothing in the instruction suggests exactly one result may ever exist per experiment (`ExperimentResult` carries its own `UUID`, distinct from `experiment_id`, and a dedicated `ResultRepository` is named alongside `ExperimentRepository`). Splitting `ResearchExperiment` (the attempt) from `ExperimentResult` (the outcome, one-to-many) mirrors `monte_carlo_scenario_engine`'s own Simulation/Scenario two-entity split (ADR-0032): distinct concerns get distinct tables, not overloaded fields on one row.

**`ExperimentResult` has no event log or lifecycle of its own — a first for this arc.** Every other entity introduced since Milestone 26 pairs an immutable identity row with an append-only `*_events` table so its current state can be "reconstructed from the event log." `ExperimentResult` breaks that pattern deliberately: the instruction gives it no lifecycle diagram, no status field, and no repeatable transition — it is a single immutable fact, recorded once via `record_result` and never revised. Recording a *second* result for the same experiment (e.g., a later re-analysis) is legal and simply produces a second `ExperimentResultRow` with its own `result_id` — `list_results_by_experiment` returns every result ever recorded, oldest first.

**Evidence References resolves an apparent field/event mismatch.** The instruction's Experiment Result field list includes "Evidence References," but the named event `EvidenceAttached` is not scoped to any one entity, and every prior evidence-attachment precedent in this arc (`hypothesis_engine`, `behavioural_finance`, `market_universe`) attaches evidence to the *lifecycle-bearing* aggregate, gated by "legal any time before the terminal status" — a gate `ExperimentResult`, having no lifecycle, cannot express. This ADR resolves the tension by giving **both** entities their own `evidence_references`: on `ResearchExperiment`, it is mutable and growing, assembled fresh from `EVIDENCE_ATTACHED` events on the experiment's own event log (attached via `attach_evidence`, legal any time before `archived`); on `ExperimentResult`, it is an immutable snapshot of whatever references the caller already has in hand at the moment `record_result` is called, stored directly on the row (JSONB), never revised afterward.

**All nine of the instruction's own named events map directly onto event kinds — a third consecutive milestone with this property.** Seven map 1:1 onto the seven lifecycle statuses (`CREATED`→`created`, `STARTED`→`running`, `COMPLETED`→`completed`, `REVIEWED`→`reviewed`, `APPROVED`→`approved`, `REJECTED`→`rejected`, `ARCHIVED`→`archived`); the remaining two (`RESULT_RECORDED`, `EVIDENCE_ATTACHED`) are bookkeeping-only, exactly as named, changing nothing about status. Zero additive kinds were invented, matching `behavioural_finance` (ADR-0033) and `market_universe` (ADR-0034).

**`archived` is extended to be reachable from every non-terminal status, not only from `approved`/`rejected` as literally drawn.** The instruction's own diagram shows a strictly linear chain (`created → running → completed → reviewed → approved/rejected → archived`) with no early-abandonment branch. Every module in this arc since Milestone 26 (`research_scheduler.cancel`, `relationship_discovery`/`market_universe.retire_relationship`, `hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance.archive_*`) reads its own brief's lifecycle diagram as the happy path, not an exhaustive transition enumeration, and extends the terminal status to be reachable from every non-terminal status via one single operation — an experiment abandoned while still `running`, or never reviewed, is a realistic and common outcome this registry must be able to record. `archive_experiment` is that one single operation; no other function reaches `archived`, so this extension introduces no shared-target-status ambiguity (the exact bug class `research_scheduler.retry()` had to fix, ADR-0028).

**`record_result` is gated to `completed` status only, not any post-completion status.** The instruction's own flat Repositories list orders "Complete experiment, Record result, Attach evidence, Review experiment, Approve experiment, Reject experiment, Archive experiment" — read literally as the intended pipeline order, a result is the immediate analytical output of completing an experiment, produced before review. `attach_evidence`, by contrast, keeps the established "legal any time before the terminal status" precedent (not further restricted to one window), since the instruction's own Evidence section language matches every prior milestone's identical wording.

**Only `approve_experiment` is human/programmatic-identity-gated (`approved_by`), not `review_experiment` or `reject_experiment`.** Mirrors the unbroken precedent that only the final *positive*-verdict operation in this arc requires an identity (`challenger.promote_challenger`, `discovery.approve_research_unit`, `relationship_discovery.activate_relationship`, `hypothesis_engine.accept_hypothesis`, `behavioural_finance.accept_observation`) — intermediate review steps and rejections never have.

**`related_hypothesis`/`related_relationship`/`related_strategy`/`dataset_reference`/`parameter_reference` are opaque, never dereferenced — but `record_result`'s `experiment_id` is validated to exist.** The five related-* fields point at entities owned by other modules (`hypothesis_engine`, `relationship_discovery`/`market_universe`, `registry`/`strategies`, `marketdata`, `registry.parameters`) this common-only module has no import path to, so they are stored, never resolved — the same discipline this entire arc has followed since Milestone 26. `experiment_id`, by contrast, is validated at `record_result` time because `ResearchExperiment` is owned by *this same module* — the identical safe, intra-context referential-integrity check `market_universe.discover_relationship` already performs against its own `Market` repository (ADR-0034 Consequences item 4).

**`experiment_type`, `outcome`, and `validation_status` are all open strings with no fixed vocabulary — the instruction names none.** Unlike `behavioural_finance.observation_type` (12 named categories) or `market_universe.relationship_type` (9 named categories), this instruction gives no illustrative list for any of the three, so no `KNOWN_*` documentation set is published for them either — each is a plain, unvalidated `str`. `validation_status` in particular is a caller-supplied descriptive label, not a real grade computed by `validation_evidence_engine` (which this module cannot import) — a caller who already has a real grade may pass it through as a string, but this module neither computes nor validates one.

## Decision

### Module, schema, and import contract

Add `aurum_core.research_registry` — new schema `research_registry`, new least-privilege role `aurum_research_registry` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `experiments` — one immutable row per experiment: `experiment_id`, `experiment_name`, `experiment_type`, `source_module`, `related_hypothesis`, `related_relationship`, `related_strategy`, `dataset_reference`, `parameter_reference`, `notes`, `created_at` (an ADR-added structural field, not in the instruction's literal field list — every insert-only row in this arc needs one immutable base timestamp; `started_at`/`completed_at` remain separate, nullable, event-derived fields exactly as named). Never updated.
- `experiment_events` — a generic, append-only, `kind`-discriminated log. An experiment's `status`/`started_at`/`completed_at`/`evidence_references` are always resolved fresh from this log — never mutable columns.
- `experiment_results` — one immutable row per recorded result: `result_id`, `experiment_id`, `outcome`, `confidence`, `validation_status`, `summary`, `evidence_references` (JSONB, a fixed snapshot), `created_at`. Never updated, no companion event log (see Context).

### Lifecycle

```
created   -> {running, archived}
running   -> {completed, archived}
completed -> {reviewed, archived}
reviewed  -> {approved, rejected, archived}
approved  -> {archived}
rejected  -> {archived}
archived  -> {}                        # terminal
```

`archived` reachable from every non-terminal status via the *same* single `archive_experiment()` operation (see Context). Nine event kinds, all named by the instruction itself, zero additive kinds needed — a third consecutive milestone with this property.

### Evidence (store references only, never evaluate)

```python
EvidenceKind = str  # open; KNOWN_EVIDENCE_KINDS published for documentation only
KNOWN_EVIDENCE_KINDS = frozenset({
    "relationship_discovery", "hypothesis_engine", "validation_evidence_engine",
    "monte_carlo_scenario_engine", "behavioural_finance", "market_universe",
})
```

`EvidenceReference(kind, reference_id, description)` — attaches to `ResearchExperiment` via `attach_evidence` (legal any time before `archived`); a separate, immutable snapshot of the same shape is captured directly on `ExperimentResult` at `record_result` time.

### Module split (mirrors every prior module in this arc)

`experiments.py` reaches only the first status (`create_experiment` → `created`, always registers, no gate). `results.py` owns `record_result` (requires `completed` status). `evidence.py` owns `attach_evidence`. `monitoring.py` owns every transition from `running` onward (`start_experiment`, `complete_experiment`, `review_experiment`, `approve_experiment`, `reject_experiment`, `archive_experiment`, `summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Experiment execution, optimisation algorithms, AI, strategy generation, research, statistical calculations.

## Consequences

1. **No additive event kind was needed** — all nine of the instruction's own named events map directly, the third consecutive milestone after `behavioural_finance` and `market_universe` with this property.
2. **`ExperimentResult` has no lifecycle or event log of its own** — a first for this arc; recording multiple results per experiment is legal and expected, not an error.
3. **`experiment_type`, `outcome`, and `validation_status` are all open, unvalidated `str`s with no published `KNOWN_*` set** — the instruction names no illustrative values for any of the three, unlike `behavioural_finance`/`market_universe`'s own open fields.
4. **`archived` is reachable from every non-terminal status, not only from `approved`/`rejected` as literally drawn** — read as the happy path, not an exhaustive enumeration, mirroring the unbroken precedent since Milestone 26.
5. **`record_result` is gated strictly to `completed` status** — a disclosed, narrower reading than `attach_evidence`'s "any time before archived," justified by the instruction's own ordered Repositories list.
6. **Only `approve_experiment` requires a non-empty identity (`approved_by`)** — `review_experiment`/`reject_experiment` do not, mirroring the unbroken "only the positive verdict is identity-gated" precedent.
7. **Zero changes to any existing module.** `research_registry` imports only `common`; no existing module imports it back — including `research.experiments` and `registry`, despite the conceptual proximity disclosed above.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 33 completion report. No commit is made until the user requests one.
