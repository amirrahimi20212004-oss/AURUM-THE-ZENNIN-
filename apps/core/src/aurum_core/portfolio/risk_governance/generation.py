"""`register_risk_review` -- the sole creation entry point this
milestone's own Repositories list names "Register Risk Review"
(`docs/67` §5.2, ADR-0051). A single, atomic call -- mirrors
`capital_allocation.register_allocation_set`'s own identical single-
entry-point shape, extended one step further: since the Governance
Decision is itself a fully deterministic function of the evaluation
(never a separate, deliberate human "publish" act, unlike M47/M48's own
`publish_*` operations), `register_risk_review` carries a review all
the way from `draft` to its final `approved`/`rejected` status within
one call -- "Risk decisions are independent" (the instruction's own
Governance Philosophy) means a decision is rendered the moment
evaluation completes, never held back pending a separate approval step
that a downstream component could race past.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.portfolio.risk_governance import events, repository
from aurum_core.portfolio.risk_governance.constraints import (
    ConstraintCheckResult,
    ViolationRecord,
    build_violations,
    evaluate_risk_constraints,
)
from aurum_core.portfolio.risk_governance.decision import determine_governance_decision
from aurum_core.portfolio.risk_governance.facts import gather_allocation_set_facts
from aurum_core.portfolio.risk_governance.scoring import (
    RiskGovernanceParameters,
    compute_base_assessment_scores,
    compute_constraint_compliance_score,
    compute_overall_governance_score,
    default_risk_governance_parameters,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReviewResult:
    risk_review: repository.RiskReview
    constraints: tuple[repository.RiskConstraint, ...]
    violations: tuple[repository.RiskViolation, ...]
    decision: repository.RiskDecision


def register_risk_review(
    *,
    allocation_set_id: str,
    at: datetime,
    parameters: RiskGovernanceParameters | None = None,
    risk_review_id: str | None = None,
) -> RiskReviewResult:
    """`docs/67` §5.2. Raises `LookupError` if `allocation_set_id` does
    not exist. Creates a new `RiskReview` (status `approved` or
    `rejected` by the time it returns), fires `RiskReviewCreated` then
    `RiskReviewCompleted`, writes one `RiskConstraint` row per check
    performed (`ConstraintEvaluated` per row), one `RiskViolation` row
    per breached check (`RiskViolationRecorded` per row), exactly one
    `RiskDecision` (`RiskApproved`/`RiskApprovedWithWarnings`/
    `RiskRejected`), one `RiskReviewHistory` row if a prior
    supersedable review exists for this allocation set, and supersedes
    that prior review, if any (per-`allocation_set_id` key, never a
    `rejected` prior -- ADR-0051 Context)."""
    require_utc(at, field_name="at")
    params = parameters or default_risk_governance_parameters()

    facts = gather_allocation_set_facts(allocation_set_id)

    base_assessments = compute_base_assessment_scores(
        allocations=[context.allocation for context in facts.allocation_contexts],
        snapshot=facts.snapshot,
    )

    snapshot = facts.snapshot
    constraint_results: tuple[ConstraintCheckResult, ...] = evaluate_risk_constraints(
        allocation_contexts=facts.allocation_contexts,
        snapshot_exposure_by_asset=(
            dict(snapshot.exposure_by_asset) if snapshot is not None else {}
        ),
        snapshot_exposure_by_sector=(
            dict(snapshot.exposure_by_sector) if snapshot is not None else {}
        ),
        snapshot_exposure_by_strategy=(
            dict(snapshot.exposure_by_strategy) if snapshot is not None else {}
        ),
        concentration_index=(
            snapshot.concentration_index if snapshot is not None else Decimal(0)
        ),
        cash_reserve_weight=facts.allocation_set.cash_reserve_weight,
        parameters=params,
    )
    breached_count = sum(1 for result in constraint_results if result.breached)
    constraint_compliance = compute_constraint_compliance_score(
        breached_count=breached_count, total_count=len(constraint_results)
    )

    assessments = dict(base_assessments)
    assessments["constraint_compliance"] = constraint_compliance
    overall_governance_score = compute_overall_governance_score(
        assessments=assessments, parameters=params
    )

    violations: tuple[ViolationRecord, ...] = build_violations(constraint_results)
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=overall_governance_score,
        violations=violations,
        parameters=params,
    )

    latest = repository.get_latest_risk_review_for_allocation_set(allocation_set_id)
    version = 1 if latest is None else latest.version + 1
    prior = repository.get_current_risk_review_for_allocation_set(allocation_set_id)

    resolved_risk_review_id = risk_review_id or new_id()

    repository.insert_risk_review(
        risk_review_id=resolved_risk_review_id,
        allocation_set_id=allocation_set_id,
        version=version,
        parameters_version=params.version,
        overall_governance_score=overall_governance_score,
        assessments=assessments,
        created_at=at,
    )
    events.record_event(
        risk_review_id=resolved_risk_review_id,
        kind="RiskReviewCreated",
        payload={"allocation_set_id": allocation_set_id, "version": version},
        recorded_at=at,
    )
    events.record_event(
        risk_review_id=resolved_risk_review_id,
        kind="RiskReviewCompleted",
        payload={"overall_governance_score": str(overall_governance_score)},
        recorded_at=at,
    )

    constraint_rows: list[repository.RiskConstraint] = []
    for result in constraint_results:
        risk_constraint_id = new_id()
        repository.insert_risk_constraint(
            risk_constraint_id=risk_constraint_id,
            risk_review_id=resolved_risk_review_id,
            constraint_type=result.constraint_type,
            target_reference=result.target_reference,
            limit_value=result.limit_value,
            observed_value=result.observed_value,
            breached=result.breached,
            created_at=at,
        )
        events.record_event(
            risk_review_id=resolved_risk_review_id,
            kind="ConstraintEvaluated",
            payload={
                "risk_constraint_id": risk_constraint_id,
                "constraint_type": result.constraint_type,
                "breached": result.breached,
            },
            recorded_at=at,
        )
        constraint_rows.append(repository.assemble_risk_constraint(risk_constraint_id))

    violation_rows: list[repository.RiskViolation] = []
    for violation in violations:
        risk_violation_id = new_id()
        repository.insert_risk_violation(
            risk_violation_id=risk_violation_id,
            risk_review_id=resolved_risk_review_id,
            constraint_type=violation.constraint_type,
            observed_value=violation.observed_value,
            threshold=violation.threshold,
            severity=violation.severity,
            recommendation=violation.recommendation,
            created_at=at,
        )
        events.record_event(
            risk_review_id=resolved_risk_review_id,
            kind="RiskViolationRecorded",
            payload={
                "risk_violation_id": risk_violation_id,
                "constraint_type": violation.constraint_type,
                "severity": violation.severity,
            },
            recorded_at=at,
        )
        violation_rows.append(repository.assemble_risk_violation(risk_violation_id))

    risk_decision_id = new_id()
    repository.insert_risk_decision(
        risk_decision_id=risk_decision_id,
        risk_review_id=resolved_risk_review_id,
        outcome=outcome,
        reasoning=reasoning,
        created_at=at,
    )
    if outcome == "approved":
        events.record_event(
            risk_review_id=resolved_risk_review_id,
            kind="RiskApproved",
            payload={},
            recorded_at=at,
        )
    elif outcome == "approved_with_warnings":
        events.record_event(
            risk_review_id=resolved_risk_review_id,
            kind="RiskApprovedWithWarnings",
            payload={"violation_count": len(violations)},
            recorded_at=at,
        )
    else:
        events.record_event(
            risk_review_id=resolved_risk_review_id,
            kind="RiskRejected",
            payload={"reason": reasoning},
            recorded_at=at,
        )

    if prior is not None:
        prior_decision = repository.get_decision_for_review(prior.risk_review_id)
        repository.insert_risk_review_history(
            risk_review_history_id=new_id(),
            allocation_set_id=allocation_set_id,
            previous_risk_review_id=prior.risk_review_id,
            new_risk_review_id=resolved_risk_review_id,
            previous_governance_score=prior.overall_governance_score,
            new_governance_score=overall_governance_score,
            previous_outcome=(
                prior_decision.outcome if prior_decision is not None else "unknown"
            ),
            new_outcome=outcome,
            new_version=version,
            recorded_at=at,
        )
        events.record_event(
            risk_review_id=prior.risk_review_id,
            kind="RiskReviewSuperseded",
            payload={"superseded_by_risk_review_id": resolved_risk_review_id},
            recorded_at=at,
        )

    return RiskReviewResult(
        risk_review=repository.assemble_risk_review(resolved_risk_review_id),
        constraints=tuple(constraint_rows),
        violations=tuple(violation_rows),
        decision=repository.assemble_risk_decision(risk_decision_id),
    )
