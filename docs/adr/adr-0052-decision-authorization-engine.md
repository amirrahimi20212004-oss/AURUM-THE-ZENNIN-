# ADR-0052 — Decision Engine (Milestone 50)

| Field | Value |
|---|---|
| ADR ID | ADR-0052 |
| Status | **Approved** |
| Date | 2026-07-24 |
| Amends | `docs/03-system-architecture.md` §2/§3 (`portfolio` extension, no new module row); `docs/41-self-improving-research-operating-system.md` §11 (M50 marked built) |
| Creates | `docs/68-decision-authorization-engine.md`; `aurum_core.portfolio.decision_authorization` (new subpackage, same schema `portfolio`, same role `aurum_portfolio` — **no new bounded context**) |
| Concerns | Milestone 50, exactly the scope the instruction approved — no trade execution, no broker APIs, no order routing, no portfolio optimisation, no machine learning, no analytics, no research generation, no risk calculations |

## Context

**Governance Philosophy, extended one final step.** ADR-0050/ADR-0051 already established "Research proposes. Allocation recommends. Risk governs." This milestone's own instruction extends it: "**Decision authorizes.** Execution (future milestone) may consume only Published Decisions. Rejected Decisions terminate the workflow." Every structural decision below traces back to this four-clause philosophy.

**Why the Decision Engine belongs after Risk Governance, and why it extends `portfolio` a third time.** By Milestone 49 the platform can independently evaluate whether an `AllocationSet` is *safe* — but nothing yet decides whether it is *eligible for adoption*, integrating Research, Allocation, and Risk outputs into one final, deterministic authorization. That is a portfolio-decision question, not a research/allocation/risk question, so it belongs in `aurum_core.portfolio` alongside `capital_allocation` (Milestone 48) and `risk_governance` (Milestone 49), reading both subpackages' already-governed facts exactly as `risk_governance` itself reads `capital_allocation`'s.

**A sharp, literal naming collision — the sharpest one word-for-word this arc has produced.** The instruction's own title, "Decision Engine," is *verbatim* `aurum_core.decision_engine`'s own existing self-description (Milestone 38): a wholly separate, `common`-only, top-level bounded context with its own `Decision`/`DecisionEvidence`/`DecisionRecommendation` entities, its own six-state `created`/`evaluating`/`recommended`/`approved`/`rejected`/`archived` lifecycle, and its own schema/role — built two milestones before `capital_allocation`/`risk_governance` existed, with zero integration into either. Even the *entity name* collides: both call their root entity `Decision`. Resolved exactly as every prior sharp collision in this arc (`capital_allocation` vs. `portfolio.allocation`; `risk_governance` vs. `aurum_core.risk`): a distinct subpackage name, `decision_authorization`, chosen to reflect the instruction's own closing sentence ("Decision authorizes") rather than merely restating "decision." No Python-identifier collision at the *module* level (`aurum_core.decision_engine.Decision` vs. `aurum_core.portfolio.decision_authorization.Decision` are different, never co-imported unqualified in one file), but the instruction's own literal title cannot be reused as the subpackage's own directory name without a genuine conceptual confusion — disclosed here rather than left unexplained. No import path exists between the two in either direction (`test_no_decision_authorization_file_imports_top_level_decision_engine`/`test_top_level_decision_engine_does_not_import_decision_authorization` prove both directions).

**"No downstream component may bypass a rejected Risk Review" (ADR-0051) is honored by an unconditional short-circuit, mirroring `risk_governance.decision`'s own identical discipline one level up.** `determine_decision_outcome` checks whether the referenced Risk Review was itself approved *before* consulting any score — a Decision can never "outvote" a rejected Risk Review by accumulating a high score elsewhere. This is the structural expression of "Risk governs. Decision authorizes" — Decision authorizes *within* what Risk has already permitted, it never overrides it.

**Publication is a distinct, separately-invoked act — mirroring `capital_allocation`'s own "register, then publish separately" shape, not `risk_governance`'s own "atomic straight through to final decision" shape.** `risk_governance.register_risk_review` completes atomically because Risk's own decision *is* the terminal governance act, with no further downstream consumer role to protect. Decision is different: the instruction's own philosophy states "Execution (future milestone) may consume only Published Decisions" — meaning `approved` alone is not sufficient for downstream consumption; explicit publication is a deliberate, later gate. `register_decision` therefore stops at `approved`/`rejected` (mirroring `register_risk_review`'s atomic evaluation-through-outcome shape), and a separate `publish_decision` (mirroring `capital_allocation.publish_allocation_set`'s identical precedent) advances `approved -> published`.

**Nine assessment dimensions, four of which are disclosed direct reuses of `RiskReview.assessments`.** `portfolio_stability`, `portfolio_diversification` (reusing `RiskReview`'s own `diversification`), `capital_preservation`, and `constraint_compliance` are read directly from the referenced Risk Review, never recomputed — Decision does not re-derive risk facts, it consumes them, mirroring "Risk governs. Decision authorizes" structurally. `risk_approval` reuses `RiskReview.overall_governance_score` directly as a fifth reused value. Only four dimensions (`research_completeness`, `allocation_completeness`, `governance_readiness`, `decision_confidence`) are genuinely new closed-form computations this module introduces, each a completeness ratio or weighted average over already-governed `capital_allocation`/`research.opportunity_ranking` facts — no analytics, no statistics beyond arithmetic mean.

**Ten named `DecisionReason`s, several deliberately sharing an underlying value with a scoring dimension or with each other — disclosed exactly as `risk_governance`'s own "several named constraints share one underlying observed value" precedent, one level up the governance stack.** `risk_governance`/`constraint_compliance`/`diversification`/`liquidity`/`capital_preservation` each read directly from `RiskReview`'s own facts (the first four already-reused scoring dimensions, `liquidity` a fifth, newly-introduced-here reuse of `RiskReview.assessments["liquidity"]`); `research_evidence`/`opportunity_ranking` reuse `research_completeness`/`decision_confidence` respectively; `portfolio_health` is a genuine new composite (the unweighted average of three already-computed dimensions); `edge_health`/`allocation_quality` are genuinely new weighted averages over `Allocation.components["edge_health"]`/`Allocation.allocation_score` respectively — a real, honest portfolio-governance practice (the same underlying number answering several independently-framed questions), not duplication.

**Six named publish conditions are evaluated but never persisted as their own table.** The instruction's own five-entity list (`Decision`, `DecisionReason`, `DecisionSnapshot`, `DecisionHistory`, `DecisionAudit`) names no sixth "DecisionCondition" entity — resolved by treating conditions as a transient, in-memory evaluation feeding directly into `determine_decision_outcome`'s own reasoning text and `DecisionSnapshot.supporting_evidence`, never a persisted row of their own. This mirrors the instruction's own literal entity enumeration precisely rather than inventing an unlisted table.

**`DecisionAudit` is a genuine, non-redundant provenance record — disclosed here since it is the one entity this milestone had to design without a direct sibling-milestone precedent.** It is neither the narrative `DecisionSnapshot` (human-readable explanation text) nor the raw `DecisionEventRow` log (a bare lifecycle timeline) — it is the precise, structured record of *which upstream governed facts* (the exact `AllocationSet`/`RiskReview` version numbers, and how many allocations carried a real `OpportunityRanking`) were consulted to reach this Decision, exactly one row per Decision, answering "prove exactly what data this decision was based on" in a way neither sibling entity does.

**`Decision` itself carries its own `outcome`/`reasoning` directly, unlike `risk_governance`'s own split `RiskReview`/`RiskDecision` pair.** The instruction's own entity list names `Decision` as the root, outcome-bearing entity with no separate "DecisionOutcome" child — resolved by storing `outcome`/`reasoning` as fixed-at-creation-time columns directly on `DecisionRow` itself (mirroring how `overall_governance_score` is fixed-at-creation on `RiskReviewRow`), while `status` remains resolved fresh from the event log exactly as every prior milestone's own lifecycle-bearing entity.

**A second, genuinely branching lifecycle in this arc, extended one rung further than `risk_governance`'s own.** `evaluated` still forks into `approved`/`rejected` (mirroring ADR-0051's own first-branching precedent exactly), but `approved` itself now has a real successor (`published`) that `RiskReview` never needed — resolved via the identical priority-ordered, most-terminal-first event lookup `risk_governance.lifecycle` established, extended with one more rung between `approved` and `superseded`/`archived`/`rejected`.

**A proactively-applied Milestone 47 performance lesson, again applied from the first draft.** Every "get latest"/"get current" repository function (`get_latest_decision`, `get_latest_decision_for_allocation_set`, `get_current_decision_for_allocation_set`) is a direct bounded query from the start; whole-history monitoring aggregates delegate to direct SQL `COUNT`/`AVG`/`GROUP BY`/column-select rather than an in-Python scan over every decision's own full event-log resolution.

**A genuine, more severe variant of a Milestone-49-discovered testing gotcha, found while writing this milestone's own generation tests.** `capital_allocation.AllocationSet` is a *global singleton* (ADR-0050 Context: "there is exactly one portfolio") — registering a second, unrelated `AllocationSet` anywhere in the same test session supersedes whichever other set is currently non-terminal platform-wide, *even an already-published one*. A naive "three independent module-level allocation-set fixtures, one per test scenario" design silently invalidated the *earliest*-registered fixture's own `"published"` status by the time its own tests actually ran, since later fixture registrations in the same module supersede it. Fixed by making fixture-registration order load-bearing: the one scenario whose own test assertions depend on `AllocationSet.status == "published"` is registered *last*, after every other fixture registration in the file, since nothing registered afterward can supersede it. See `[[aurum-test-isolation-pattern]]` Milestone 50 addendum.

## Decision

### Module, schema, and import contract (extends the existing `portfolio` schema/role)

Extend `aurum_core.portfolio` with a new subpackage `aurum_core.portfolio.decision_authorization` — **same schema `portfolio`, same role `aurum_portfolio`, same import contract** (`portfolio` already permits `common/registry/risk/edge/challenger/discovery/execution_analysis/research`, covering everything this subpackage needs — `research.opportunity_ranking` via the existing `research` allowance; `capital_allocation`/`risk_governance` are intra-`portfolio` imports). No new migration role, no new import-linter contract.

### Data model (insert-only/append-only throughout, `docs/02` P-06)

- `decisions` — `decision_id`, `allocation_set_id`, `risk_review_id`, `version` (sequential, per-allocation-set), `parameters_version`, `overall_decision_score`, `assessments` (JSONB, all nine dimensions), `outcome` (`approved`/`approved_with_conditions`/`rejected`, fixed at creation), `reasoning` (deterministic template string, fixed at creation), `created_at`. `status` resolved from `decision_events`.
- `decision_events` — dedicated, append-only, `kind`-discriminated log scoped to `decision_id`.
- `decision_reasons` — `decision_reason_id`, `decision_id`, `reason_type` (open string, documented via `KNOWN_DECISION_REASON_TYPES`), `value`, `narrative` (fixed template), `created_at`. Always exactly ten rows per Decision.
- `decision_snapshots` — `decision_snapshot_id`, `decision_id` (unique — one per Decision), `summary`, `supporting_evidence` (JSONB, the ten reason values), `allocation_summary`, `risk_summary`, `decision_reasoning`, `publication_status` (frozen at snapshot-creation time), `created_at`.
- `decision_history` — `decision_history_id`, `allocation_set_id`, `previous_decision_id`, `new_decision_id`, `previous_score`, `new_score`, `previous_outcome`, `new_outcome`, `new_version`, `recorded_at`. Written only when a supersedable prior decision exists for the same allocation set.
- `decision_audits` — `decision_audit_id`, `decision_id` (unique — one per Decision), `allocation_set_id`, `allocation_set_version`, `risk_review_id`, `risk_review_version`, `opportunity_ranking_count`, `recorded_at`.

### Lifecycle (second genuinely branching lifecycle in this arc)

```
draft      -> {evaluated, archived}
evaluated  -> {approved, rejected, superseded, archived}
approved   -> {published, superseded, archived}
published  -> {superseded, archived}
superseded -> {archived}
rejected   -> {archived}
archived   -> {}                                          # terminal
```

Matches the instruction's own two lifecycle diagrams exactly (`draft->evaluated->approved->published->superseded->archived` OR `draft->evaluated->rejected->archived`), with `evaluated -> superseded`/`approved -> superseded` legal direct skips mirroring every prior milestone's identical precedent. All seven named events map directly from the instruction's own Events section; `DecisionSuperseded` is the one ADR-added lifecycle-completion event.

### Generation, decision logic, and publication (`decision_authorization/facts.py`, `scoring.py`, `reasons.py`, `conditions.py`, `decision.py`, `generation.py`, `lifecycle_ops.py` — pure `Decimal`, no floats, no seeded randomness, no ML)

- `facts.py` — `gather_decision_facts(allocation_set_id, risk_review_id)`: reads `capital_allocation`/`risk_governance`/`research.opportunity_ranking` through their own public interfaces only. Raises `ValueError` if the referenced `RiskReview` does not itself target `allocation_set_id` — "every Decision references exactly one Allocation Set, one Risk Review" is a structural invariant, checked, not merely assumed.
- `scoring.py` — `DecisionParameters` (assessment weights + two independently-configurable floors + approval/rejection score floors), `compute_base_assessment_scores` (all nine dimensions).
- `reasons.py` — `build_decision_reasons` (all ten named reasons, always in the same declared order).
- `conditions.py` — `evaluate_decision_conditions` (all six named conditions, transient, never persisted).
- `decision.py` — `determine_decision_outcome`: risk-review-approved short-circuit, then critical-violation short-circuit, then score-floor checks, then condition-vs-clean approval.
- `generation.py` — `register_decision(allocation_set_id, risk_review_id, at, parameters=None, decision_id=None)`: the sole creation entry point, atomic from `draft` through the final `approved`/`rejected` outcome, with per-allocation-set supersession.
- `lifecycle_ops.py` — `publish_decision` (`approved -> published`, mirrors `capital_allocation.publish_allocation_set`), `archive_decision` (universal escape hatch, requires a `reason`).

### Module split

`decision_authorization/lifecycle.py` (`DecisionStatus`, `DecisionEventKind`, `DecisionOutcome`, transition table, priority-ordered status resolution), `decision_authorization/models.py` (reuses `portfolio.models.Base`), `decision_authorization/events.py`, `decision_authorization/repository.py`, `decision_authorization/facts.py`, `decision_authorization/scoring.py`, `decision_authorization/reasons.py`, `decision_authorization/conditions.py`, `decision_authorization/decision.py`, `decision_authorization/generation.py`, `decision_authorization/lifecycle_ops.py`, `decision_authorization/monitoring.py`.

### Explicitly out of scope (restated from the instruction, binding)

Trade execution, broker APIs, order routing, portfolio optimisation, machine learning, analytics, research generation, risk calculations. `decision_authorization` never enforces or reshapes any weight or risk fact — it only integrates already-governed outputs into a final deterministic authorization.

## Consequences

1. **No new bounded context, no new schema, no new role, no new import-linter contract** — purely additive within the existing `portfolio` schema/role/contract, alongside `capital_allocation`/`risk_governance` and the pre-existing flat `portfolio` submodules.
2. **The sharpest, most literal naming collision this arc has produced (the instruction's own title *is* the pre-existing `aurum_core.decision_engine`'s own self-description), resolved by the `decision_authorization` subpackage name and proven untouched in both directions.**
3. **Decision authorizes within what Risk has already permitted, never overrides it** — a rejected Risk Review (or one carrying a critical violation) forces `rejected` unconditionally, before any score is consulted.
4. **Publication is a distinct, separately-invoked act**, mirroring `capital_allocation`'s own precedent rather than `risk_governance`'s atomic-through-final-decision shape — honoring "Execution may consume only Published Decisions."
5. **Nine assessment dimensions, five of which are disclosed direct reuses of already-governed `RiskReview` facts** — Decision never re-derives risk facts.
6. **Ten named reasons, several deliberately sharing an underlying value**, disclosed exactly as the established multi-milestone precedent for this pattern.
7. **Six named publish conditions are evaluated but never persisted as their own table** — the instruction's own five-entity list names no sixth entity for them.
8. **`DecisionAudit` is a genuine, non-redundant provenance record**, distinct from both the narrative `DecisionSnapshot` and the raw event log.
9. **The second genuinely branching lifecycle in this arc**, extended one rung past `risk_governance`'s own precedent.
10. **A newly-discovered, more severe variant of an existing testing gotcha (`AllocationSet`'s own global-singleton supersession silently invalidating an earlier test fixture's status) found and fixed via fixture-registration ordering**, documented as a new `[[aurum-test-isolation-pattern]]` addendum.
11. **All mathematically or structurally invalid requests are rejected via `ValueError`/`DecisionLifecycleError`/`LookupError`/`DuplicateDecisionError` (and sibling duplicate errors) before any row is written.**
12. **Zero changes to any existing module**, including every pre-existing `portfolio` submodule's own files, `capital_allocation`, `risk_governance`, and every `research` sibling this module reads from.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 50 completion report. No commit is made until the user requests one.
