# ADR-0036 — Strategy Evolution Engine Foundation (Milestone 34)

| Field | Value |
|---|---|
| ADR ID | ADR-0036 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`strategy_evolution` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M34 marked built) |
| Creates | `docs/52-strategy-evolution-engine.md`; `aurum_core.strategy_evolution` (new schema `strategy_evolution`, new role `aurum_strategy_evolution`) |
| Concerns | Milestone 34, exactly the scope the instruction approved — no trading algorithms, no parameter optimisation, no ML/AI, no backtesting, no alpha generation, no statistical calculations |

## Context

**Why this module is not a duplicate of four pre-existing, conceptually-adjacent systems.** No literal Python-import collision exists (the instruction names the module `strategy_evolution` directly), but the *concept* of "strategy lifecycle" already exists in four different forms in this codebase, and each must be distinguished honestly before this fifth one is added:

- **`aurum_core.strategies`** (Milestone 4 onward) is the actual *executable code*: `StrategyInterface` implementations (`OpeningDriveStrategy`, `TrendPullbackStrategy`, `FailedBreakoutStrategy`) that `pipeline.UltronCoordinator` invokes live/in backtest. `strategy_evolution.Strategy` contains no code and is never invoked — it is a metadata/provenance *record* about a candidate strategy concept.
- **`aurum_core.registry` (its `strategies` submodule)** is a structural *capability catalogue* plus operational-status tracker for those same real, already-implemented `(strategy_id, version)` pairs — `record_strategy_state_event` explicitly refuses to record anything for a strategy that has not first been registered as real code (`register_strategy`). `strategy_evolution.Strategy` requires no corresponding real code to exist at all — most candidates recorded here will never graduate to an actual `aurum_core.strategies` module.
- **`aurum_core.challenger`** (Milestone 14) promotes a real, already-coded, one-parameter-different strategy variant to replace the live Champion, by directly orchestrating real backtest/walk-forward/robustness/validation-gate execution (`run_challenger_validation`). `strategy_evolution` runs none of that machinery itself — every score, result, and reference on `StrategyEvaluation` is caller-supplied, opaque data, never computed here.
- **`aurum_core.discovery`** (Milestone 20) is the closest conceptual sibling: an eight-stage research-unit promotion lifecycle (`draft→backtested→validated→shadow→candidate→approved→archived`, `rejected` a branch) that calls real `research.walkforward`/`research.robustness`/permutation-testing directly, and fuses its own identity with a hypothesis (`unit_id == hypothesis_id`). `strategy_evolution.Strategy` keeps its own independent UUID and only *points at* an optional `source_hypothesis`/`source_relationship` — an opaque reference, never a shared identity — and, like every other entity in this arc, performs zero real computation. (Note also: `discovery`'s own `"candidate"` status label and this module's own `candidate` starting status are unrelated vocabulary in two separate schemas — no shared meaning, no shared code, the same kind of coincidental label overlap ADR-0028 already flagged for `research_scheduler`'s `relationship_discovery` domain label.)

None of `strategies`, `registry`, `challenger`, or `discovery` is imported by this module, and none imports it back.

**Why strategies are versioned.** `version` (a caller-supplied label captured once at creation) and `parent_strategy_id` (an optional pointer to another `Strategy` row in this same schema) together let a strategy concept fork and branch without losing its lineage — a researcher trying an alternate direction creates a new `Strategy` row with `parent_strategy_id` set, rather than mutating or overwriting the original. Because `parent_strategy_id` is same-module, same-context data, `create_strategy` validates it exists (`LookupError` otherwise) — the same safe, intra-context referential-integrity check `market_universe.discover_relationship` already performs against its own `Market` repository (ADR-0034 Consequences item 4), distinct from the "never dereference" discipline governing every cross-module pointer (`source_hypothesis`, `source_relationship`, `experiment_id`).

**Why revisions are immutable, and why they gate the lifecycle structurally.** A `StrategyRevision` row (`reason`, `parameter_reference`, `dataset_reference`) is captured once and never edited — correcting or improving a revision is always a *new* revision, preserving the complete, honest experimentation trail (docs/02 P-06). `revision_number` is never caller-supplied: `create_revision` computes it itself as one more than the count of existing revisions for that strategy, mirroring `research.experiments.create_experiment`'s own disclosed precedent for `trial_number` ("never trusts a caller-supplied count, exactly the kind of value a researcher under pressure would be tempted to fudge"). This ADR goes one step further than that precedent: **a strategy's very first revision is what promotes it from `candidate` to `draft`** — `submit_for_review` requires `draft` status, so a strategy structurally cannot reach `under_review` without at least one concrete, referenced parameter/dataset specification. Versioning here is not mere bookkeeping; it is a load-bearing gate.

**A single event kind serving two roles — a first for this arc, extending the ADR-0029 precedent one step further.** `relationship_discovery` (ADR-0029) uses two differently-named event kinds (`VALIDATED` first, `REVALIDATED` thereafter) to distinguish a status-changing first occurrence from bookkeeping-only repeats. The instruction's own nine named events for this module have no separate name for a `candidate→draft` transition — only `StrategyRevised` exists, and it must serve *both* roles: on a strategy's first recorded revision (current status `candidate`), the very same `REVISED` event advances status to `draft`; on every subsequent revision (current status already past `candidate`), the identical event kind is bookkeeping-only, exactly as `EVIDENCE_ATTACHED`/`EVALUATION_RECORDED` already are elsewhere in this schema. This is why **all nine of the instruction's own named events still map without any additive kind invented — a fourth consecutive milestone with this property** (after `behavioural_finance`, `market_universe`, `research_registry`), even though the mapping from event to status is, for this one kind, conditional on current state rather than a static one-to-one table entry.

**Why evaluations are separate entities, and why neither `StrategyRevision` nor `StrategyEvaluation` has a lifecycle of its own.** A strategy's identity (name, version, lineage, source) is stable from creation; the *outcome* of evaluating it against real validation/Monte Carlo/behavioural evidence is a distinct, potentially-repeated fact — `StrategyEvaluation` carries its own UUID, and nothing in the instruction limits a strategy to exactly one evaluation. This mirrors `research_registry.ExperimentResult`'s identical split (ADR-0035 Context) — and, like that entity, `StrategyEvaluation` has no event log or lifecycle of its own, a pattern this milestone doubles: `StrategyRevision` has no lifecycle either. Both are single immutable facts, recorded once via `create_revision`/`record_evaluation` and never revised.

**Why promotion requires validation.** `promoted` has exactly one legal predecessor status (`validated`), reached by exactly one operation (`promote_strategy`) — enforced by the same explicit transition table and `LifecycleError` every module in this arc uses, avoiding the shared-target-status ambiguity `research_scheduler.retry()` had to fix (ADR-0028). A strategy cannot be promoted from `candidate`, `draft`, or `under_review` directly, no matter how it was created.

**`record_evaluation` is gated to `under_review` status only, mirroring `research_registry.record_result`'s identical `completed`-only gate (ADR-0035 Consequences item 5).** The instruction's own ordered Repositories list — "Submit for review, Record evaluation, Validate, Promote" — reads as the intended pipeline order: an evaluation is recorded once a strategy is under review, before the validation verdict itself.

**Why rejected strategies remain permanently recorded.** `strategy_evolution` follows the identical append-only discipline every module since Milestone 26 uses (docs/02 P-06): the schema-owning role has no UPDATE or DELETE grant, so a `rejected` or `archived` strategy cannot be scrubbed from history. This extends `research_registry`'s own "permanent institutional memory" reasoning (ADR-0035 Context) specifically to strategy concepts — a future researcher can see a strategy idea was already tried and rejected (`list_rejected`) rather than re-inventing it from scratch.

**Future ownership by Alpha Discovery.** This module supplies only the deterministic lifecycle scaffolding (candidate→draft→under_review→validated→promoted/rejected→archived) and record-keeping. A future Alpha Discovery system — already named as a future consumer in `market_universe` (ADR-0034 §8) and `research_registry` (ADR-0035 §8) — would be the actual decision-maker that creates candidate strategies, requests revisions, and records evaluations by wiring in real backtest/optimisation/statistical machinery this module explicitly excludes.

**`archived` is extended to be reachable from every non-terminal status, not only from `promoted`/`rejected` as literally drawn** — the fourth consecutive milestone reading its own brief's lifecycle diagram as the happy path, not an exhaustive enumeration (`behavioural_finance`, `market_universe`, `research_registry`). `archive_strategy` remains the single operation reaching `archived`, so no shared-target ambiguity is introduced.

**`result` on `StrategyEvaluation` is a fully open string with no published `KNOWN_*` set**, mirroring `research_registry.outcome`'s identical resolution (ADR-0035 Consequences item 3) — the instruction names no illustrative values.

**Evidence is scoped to `Strategy` only, with no field-placement ambiguity this time.** Unlike `research_registry`'s `ExperimentResult` (which the instruction's own field list named "Evidence References" on, requiring a two-entity reconciliation, ADR-0035 Context), neither `StrategyRevision` nor `StrategyEvaluation` is given an evidence-reference field here — `attach_evidence` unambiguously targets `Strategy`, the one lifecycle-bearing aggregate.

## Decision

### Module, schema, and import contract

Add `aurum_core.strategy_evolution` — new schema `strategy_evolution`, new least-privilege role `aurum_strategy_evolution` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `strategies` — one immutable row per strategy: `strategy_id`, `name`, `version`, `parent_strategy_id` (nullable, validated to exist), `source_hypothesis` (nullable, opaque), `source_relationship` (nullable, opaque), `experiment_id` (nullable, opaque), `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `strategy_events`.
- `strategy_events` — a generic, append-only, `kind`-discriminated log. A strategy's `status`/`evidence_references` are always resolved fresh from this log.
- `strategy_revisions` — one immutable row per revision: `revision_id`, `strategy_id`, `revision_number` (module-computed, never caller-supplied), `reason`, `parameter_reference` (opaque), `dataset_reference` (opaque), `created_at`. Never updated, no companion event log.
- `strategy_evaluations` — one immutable row per evaluation: `evaluation_id`, `strategy_id`, `validation_reference` (opaque), `monte_carlo_reference` (opaque), `behavioural_reference` (opaque), `result`, `confidence`, `summary`, `created_at`. Never updated, no companion event log.

### Lifecycle

```
candidate    -> {draft, archived}          # draft reached via the strategy's first StrategyRevised event
draft        -> {under_review, archived}
under_review -> {validated, archived}
validated    -> {promoted, rejected, archived}
promoted     -> {archived}
rejected     -> {archived}
archived     -> {}                          # terminal
```

`archived` reachable from every non-terminal status via the same single `archive_strategy()`. Nine event kinds, all named by the instruction itself, zero additive kinds needed — a fourth consecutive milestone with this property (see Context for how `StrategyRevised` covers both `candidate→draft` and bookkeeping-only repeats).

### Evidence (store references only, never evaluate)

```python
EvidenceKind = str  # open; KNOWN_EVIDENCE_KINDS published for documentation only
KNOWN_EVIDENCE_KINDS = frozenset({
    "relationship_discovery", "hypothesis_engine", "validation_evidence_engine",
    "monte_carlo_scenario_engine", "behavioural_finance", "market_universe",
    "research_registry",
})
```

`EvidenceReference(kind, reference_id, description)` — attaches to `Strategy` only, via `attach_evidence` (legal any time before `archived`).

### Module split (mirrors every prior module in this arc)

`strategies.py` reaches only the first status (`create_strategy` → `candidate`, always registers, no gate; validates `parent_strategy_id` exists if supplied). `revisions.py` owns `create_revision` (module-computed `revision_number`; legal any time before `archived`; conditionally advances `candidate→draft` on the first call). `evaluations.py` owns `record_evaluation` (requires `under_review` status). `evidence.py` owns `attach_evidence`. `monitoring.py` owns every remaining transition (`submit_for_review`, `validate_strategy`, `promote_strategy`, `reject_strategy`, `archive_strategy`, `summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Trading algorithms, parameter optimisation, machine learning, AI, backtesting, alpha generation, statistical calculations.

## Consequences

1. **No additive event kind was needed** — all nine of the instruction's own named events map, the fourth consecutive milestone with this property, via `StrategyRevised`'s conditional dual role (see Context).
2. **Two secondary entities in one milestone have no lifecycle or event log of their own** (`StrategyRevision`, `StrategyEvaluation`) — doubling the pattern `research_registry.ExperimentResult` first established (ADR-0035 Consequences item 2).
3. **`result` is a fully open, unvalidated `str` with no published `KNOWN_*` set** — mirrors `research_registry.outcome`'s identical resolution.
4. **`archived` is reachable from every non-terminal status, not only from `promoted`/`rejected` as literally drawn** — the fourth consecutive milestone reading its own diagram as the happy path.
5. **`record_evaluation` is gated strictly to `under_review` status** — mirrors `research_registry.record_result`'s identical `completed`-only gate and justification.
6. **Only `promote_strategy` requires a non-empty identity (`promoted_by`)** — `submit_for_review`/`validate_strategy`/`reject_strategy` do not, mirroring the unbroken "only the positive verdict is identity-gated" precedent.
7. **`parent_strategy_id` is validated to exist; `source_hypothesis`/`source_relationship`/`experiment_id` are not** — the one intra-context reference in this entity is checked, every cross-module pointer remains opaque.
8. **Zero changes to any existing module.** `strategy_evolution` imports only `common`; no existing module imports it back — including `strategies`, `registry`, `challenger`, and `discovery`, despite the conceptual proximity disclosed above.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 34 completion report. No commit is made until the user requests one.
