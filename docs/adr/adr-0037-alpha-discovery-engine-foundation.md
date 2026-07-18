# ADR-0037 — Alpha Discovery Engine Foundation (Milestone 35)

| Field | Value |
|---|---|
| ADR ID | ADR-0037 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`alpha_discovery` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M35 marked built) |
| Creates | `docs/53-alpha-discovery-engine.md`; `aurum_core.alpha_discovery` (new schema `alpha_discovery`, new role `aurum_alpha_discovery`) |
| Concerns | Milestone 35, exactly the scope the instruction approved — no alpha generation algorithms, no statistical calculations, no ML/AI, no trading decisions, no portfolio optimisation, no backtesting |

## Context

**This module fulfils a promise made by three prior ADRs.** `market_universe` (ADR-0034 §8), `research_registry` (ADR-0035 §8), and `strategy_evolution` (ADR-0036, which the instruction itself required to explain "Future ownership by Alpha Discovery") each named "Alpha Discovery" as a future consumer of their own repository without building it. This milestone is that system — but, like every foundation in this arc, it is scaffolding only: the instruction is explicit that it "does NOT perform statistical discovery, machine learning, optimisation, or trading," providing only "the deterministic domain model... required for future autonomous research."

**Why this is not a duplicate of `discovery` (Milestone 20), which already self-titles itself "Alpha Laboratory."** `discovery`'s own milestone title is "Research Discovery Framework / Alpha Laboratory," and it already runs real statistics (Information Coefficient, Mutual Information, walk-forward, bootstrap, permutation testing) over Feature Experiments tightly fused to a registered hypothesis (`unit_id == hypothesis_id`). `alpha_discovery.AlphaCandidate` performs none of that computation — every field (`signal_type`, `confidence_score`, assessment `result`/`confidence`) is caller-supplied, opaque data. The two modules answer different questions: `discovery` *validates a feature's statistical worth* with real machinery; `alpha_discovery` *tracks the lifecycle of a candidate signal* with none. Neither imports the other.

**Why alpha candidates are separate from strategies.** An `AlphaCandidate` is a raw discovered signal — an observation of a possible edge or pattern — which is conceptually upstream of a fully specified `strategy_evolution.Strategy` (which already carries a version, parameter/dataset revisions, and its own promotion lifecycle). `source_strategy` is one of four optional, equally-weighted origin pointers (alongside `source_hypothesis`, `source_relationship`, `experiment_id`) — a candidate need not have come from an existing strategy at all; alpha discovery and strategy evolution are sequential, distinct stages of the research pipeline, each with its own bounded context. Unlike `strategy_evolution.parent_strategy_id` (a same-module, validated reference) or `market_universe.market_a_id`/`market_b_id` (same-module, validated), **all four of `AlphaCandidate`'s origin fields are cross-module pointers here** — `strategy_evolution`, `hypothesis_engine`, `relationship_discovery`/`market_universe`, and `research_registry` are each a different sibling module this common-only leaf cannot import — so none is validated to exist, all are stored, never dereferenced. This is the first milestone in this sub-arc with zero intra-context reference fields to validate.

**Evidence graduates from an event-log payload to a first-class persisted entity — a genuine architectural change from every evidence design since `hypothesis_engine` (M28).** Every evidence mechanism from M28 through `strategy_evolution` (M34) stored evidence references only inside an `EVIDENCE_ATTACHED` event's JSONB payload, reconstructed by replaying the aggregate's own event log. This instruction names a distinct `EvidenceRepository` alongside `AlphaRepository`/`AssessmentRepository`, and gives `Alpha Evidence` its own field list with its own `UUID` — read literally, this requires `AlphaEvidence` to be a genuine, separately-persisted, insert-only table, not merely a payload. `attach_evidence` therefore does two things: it inserts a real `AlphaEvidenceRow` (queryable directly via `list_evidence_by_candidate`, exactly like `strategy_evolution.list_revisions_by_strategy`/`list_evaluations_by_strategy`), *and* it still records a bookkeeping-only `EVIDENCE_ATTACHED` event on the candidate's own timeline (preserving "every material fact appears somewhere in the event log"). `AlphaEvidence` has no lifecycle of its own, matching the "no event log" shape `research_registry.ExperimentResult`/`strategy_evolution.StrategyRevision`/`StrategyEvaluation` already established — it simply arrived there by a different route this time.

**Why evidence is immutable.** `AlphaEvidenceRow` is inserted once and never updated (docs/02 P-06) — a correction is always a new evidence row, preserving the complete, honest evidentiary trail for a candidate, the same append-only discipline every module since Milestone 26 uses.

**Why assessments are separate entities.** `AlphaCandidate`'s identity (name, origin pointers, signal type) is stable from creation; the *outcome* of assessing it against real validation/Monte Carlo/behavioural evidence is a distinct, potentially-repeated fact — `AlphaAssessment` carries its own UUID and, like `strategy_evolution.StrategyEvaluation` (ADR-0036 Context) before it, has no lifecycle or event log of its own. Nothing limits a candidate to exactly one assessment.

**`record_assessment`/`attach_evidence` are both legal any time before `archived` — a disclosed divergence from `strategy_evolution.record_evaluation`'s stricter `under_review`-only gate (ADR-0036 Consequences item 5).** This instruction's own ordered Repositories list places "Record assessment" and "Attach evidence" together, both *before* "Submit for review" — the opposite ordering from Milestone 34's ("Record evaluation" came after "Submit for review" there). Gating assessment to `under_review` here would contradict this instruction's own implied sequence, so both operations use the same unrestricted "not yet archived" guard every evidence-attachment operation in this arc has always used.

**Why approval is distinct from validation.** The lifecycle gives `validated` and `approved` separate statuses reached by separate operations: `validate_alpha` is the objective confirmation that assessment has occurred; `approve_alpha` is a distinct, human-identity-gated business decision to advance the candidate further, reachable only from `validated` — mirroring `strategy_evolution`'s own `validated`→`promoted` separation (ADR-0036 Context) with clearer terminology. `approved` has exactly one legal predecessor (`validated`) reached by exactly one operation, avoiding the shared-target-status ambiguity `research_scheduler.retry()` had to fix (ADR-0028).

**`AlphaReviewed` closes the one genuinely new gap in this arc's event-to-status mapping: a distinct `candidate` status between `discovered` and `under_review` with no operation named for it in the instruction's own flat Repositories list.** Unlike `strategy_evolution`'s `REVISED` (which had to serve a *dual* role because no separate event existed for `candidate→draft`, ADR-0036 Context), this instruction supplies a dedicated `AlphaReviewed` event and a dedicated `candidate` status, but no "review"/"confirm as candidate" bullet appears under Repositories. `review_alpha()` is therefore an ADR-added function name (the operation exists; the instruction simply doesn't spell out its name), mirroring the identical discretion `behavioural_finance.review_observation`/`market_universe.review_relationship` already established for an analogous gap. Because a dedicated event and status both already exist, no dual-role trick is needed here — **all nine named events map cleanly, one-to-one where a status exists, bookkeeping-only otherwise — the fifth consecutive milestone needing zero additive event kinds** (after `behavioural_finance`, `market_universe`, `research_registry`, `strategy_evolution`).

**Why rejected alpha remains permanently recorded.** The schema-owning role has no UPDATE or DELETE grant (docs/02 P-06) — a `rejected` or `archived` candidate cannot be scrubbed from history, extending the same "permanent institutional memory" reasoning `research_registry` (ADR-0035) and `strategy_evolution` (ADR-0036) already established, now applied to discovered signals specifically: a future researcher can see a signal was already tried and found wanting (`list_rejected`) rather than re-discovering it from scratch.

**Future ownership by the Decision Engine.** A "Decision Engine" was itself first named as a future consumer back in `behavioural_finance`'s own future-integration table (ADR-0033/`docs/49` §9) — this ADR is the second time this specific future system has been named, still not built. It would be the actual downstream consumer that reads `approved` alpha candidates and decides what, if anything, to act on — wiring in real decision logic this module explicitly excludes.

**`validated_at` is an ADR-added field, not in the instruction's literal `AlphaCandidate` field list.** The instruction's own Monitoring section names "Recently validated alpha" as a required query; answering it needs a timestamp of when validation occurred, resolved from the `VALIDATED` event's own `recorded_at`, mirroring `market_universe.last_validated_at`/`research_registry.completed_at`'s identical "the query requirement implies the field" precedent (ADR-0032/ADR-0034/ADR-0035's own disclosed additions).

**`signal_type`/assessment `result` are both fully open strings with no published `KNOWN_*` set**, mirroring `strategy_evolution.result`'s identical resolution (ADR-0036 Consequences item 3) — the instruction names no illustrative values for either.

## Decision

### Module, schema, and import contract

Add `aurum_core.alpha_discovery` — new schema `alpha_discovery`, new least-privilege role `aurum_alpha_discovery` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `alpha_candidates` — one immutable row per candidate: `alpha_candidate_id`, `name`, `source_strategy` (nullable, opaque), `source_hypothesis` (nullable, opaque), `source_relationship` (nullable, opaque), `experiment_id` (nullable, opaque), `signal_type`, `notes` (nullable), `created_at`. Never updated. `status`/`confidence_score`/`validated_at` are not columns — resolved from `alpha_candidate_events`.
- `alpha_candidate_events` — a generic, append-only, `kind`-discriminated log.
- `alpha_evidence` — one immutable row per evidence fact: `evidence_id`, `alpha_candidate_id` (validated to exist, same schema), `evidence_type`, `reference` (opaque), `summary`, `created_at`. Never updated, no companion event log — a first-class entity, not an event payload (see Context).
- `alpha_assessments` — one immutable row per assessment: `assessment_id`, `alpha_candidate_id` (validated to exist), `validation_reference` (opaque), `monte_carlo_reference` (opaque), `behavioural_reference` (opaque), `assessment_result`, `confidence`, `summary`, `created_at`. Never updated, no companion event log.

### Lifecycle

```
discovered   -> {candidate, archived}
candidate    -> {under_review, archived}
under_review -> {validated, archived}
validated    -> {approved, rejected, archived}
approved     -> {archived}
rejected     -> {archived}
archived     -> {}                          # terminal
```

`archived` reachable from every non-terminal status via the same single `archive_alpha()` — the fifth consecutive milestone reading its own brief's diagram as the happy path, not an exhaustive enumeration. Nine event kinds, all named by the instruction itself, zero additive kinds needed.

### Evidence (a first-class entity, store references only, never evaluate)

```python
EvidenceType = str  # open; KNOWN_EVIDENCE_TYPES published for documentation only
KNOWN_EVIDENCE_TYPES = frozenset({
    "market_universe", "relationship_discovery", "hypothesis_engine",
    "validation_evidence_engine", "monte_carlo_scenario_engine",
    "behavioural_finance", "research_registry", "strategy_evolution",
})
```

`attach_evidence` inserts a real `AlphaEvidence` row and records a bookkeeping `EVIDENCE_ATTACHED` event; legal any time before `archived`.

### Module split (mirrors every prior module in this arc)

`candidates.py` reaches only the first status (`register_alpha_candidate` → `discovered`, always registers, no gate). `assessments.py` owns `record_assessment` (legal any time before `archived`, no specific status gate — see Context). `evidence.py` owns `attach_evidence`. `monitoring.py` owns every status transition (`review_alpha`, `submit_for_review`, `validate_alpha`, `approve_alpha`, `reject_alpha`, `archive_alpha`, `summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Alpha generation algorithms, statistical calculations, machine learning, AI, trading decisions, portfolio optimisation, backtesting.

## Consequences

1. **No additive event kind was needed** — all nine of the instruction's own named events map, the fifth consecutive milestone with this property.
2. **`AlphaEvidence` is the first genuinely separately-persisted evidence entity in this arc** — a structural upgrade from the event-payload-only pattern every module from `hypothesis_engine` through `strategy_evolution` used, driven by this instruction's own explicit `EvidenceRepository`.
3. **`record_assessment`/`attach_evidence` share the same unrestricted "any time before `archived`" gate** — a disclosed divergence from `strategy_evolution.record_evaluation`'s stricter `under_review`-only gate, justified by this instruction's own different Repositories ordering.
4. **`signal_type`/`assessment_result` are both fully open, unvalidated `str`s with no published `KNOWN_*` set.**
5. **`archived` is reachable from every non-terminal status, not only from `approved`/`rejected` as literally drawn.**
6. **Only `approve_alpha` requires a non-empty identity (`approved_by`)** — `review_alpha`/`submit_for_review`/`validate_alpha`/`reject_alpha` do not, mirroring the unbroken "only the positive verdict is identity-gated" precedent.
7. **All four origin pointers on `AlphaCandidate` are cross-module and unvalidated** — the first milestone in this sub-arc with zero intra-context reference fields.
8. **Zero changes to any existing module.** `alpha_discovery` imports only `common`; no existing module imports it back — including `discovery`, despite the "Alpha Laboratory" naming proximity disclosed above.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 35 completion report. No commit is made until the user requests one.
