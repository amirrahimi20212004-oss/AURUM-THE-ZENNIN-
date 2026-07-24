"""`register_decision` -- the sole creation entry point this
milestone's own Repositories list names "Register Decision" (`docs/68`
§5.2, ADR-0052). Carries a Decision from `draft` through its final
`approved`/`rejected` status atomically -- mirrors `risk_governance
.register_risk_review`'s identical single-call shape -- but
deliberately, unlike `risk_governance`, stops short of `published`:
"Execution may consume only Published Decisions" (the instruction's own
Governance Philosophy) means publication is a distinct, later,
separately-invoked act (`lifecycle_ops.publish_decision`), not
something `register_decision` decides on the evaluating module's own
behalf -- mirroring `capital_allocation.register_allocation_set`'s own
"stop at the pre-publish status, publish separately" shape instead.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.portfolio.decision_authorization import events, repository
from aurum_core.portfolio.decision_authorization.conditions import (
    DecisionConditionResult,
    evaluate_decision_conditions,
)
from aurum_core.portfolio.decision_authorization.decision import (
    determine_decision_outcome,
)
from aurum_core.portfolio.decision_authorization.facts import gather_decision_facts
from aurum_core.portfolio.decision_authorization.reasons import (
    DecisionReasonRecord,
    build_decision_reasons,
)
from aurum_core.portfolio.decision_authorization.scoring import (
    DecisionParameters,
    compute_base_assessment_scores,
    compute_overall_decision_score,
    default_decision_parameters,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionResult:
    decision: repository.Decision
    reasons: tuple[repository.DecisionReason, ...]
    conditions: tuple[DecisionConditionResult, ...]
    snapshot: repository.DecisionSnapshot
    audit: repository.DecisionAudit


def register_decision(
    *,
    allocation_set_id: str,
    risk_review_id: str,
    at: datetime,
    parameters: DecisionParameters | None = None,
    decision_id: str | None = None,
) -> DecisionResult:
    """`docs/68` §5.2. Raises `LookupError` if `allocation_set_id`/
    `risk_review_id` does not exist, or `ValueError` if the referenced
    Risk Review does not itself target `allocation_set_id`. Creates a
    new `Decision` (status `approved` or `rejected` by the time it
    returns), fires `DecisionCreated` then `DecisionEvaluated`, writes
    all ten `DecisionReason` rows, exactly one `DecisionSnapshot`,
    exactly one `DecisionAudit`, one `DecisionHistory` row if a prior
    supersedable decision exists for this allocation set, and supersedes
    that prior decision, if any (per-`allocation_set_id` key, never a
    `rejected` prior -- ADR-0052 Context)."""
    require_utc(at, field_name="at")
    params = parameters or default_decision_parameters()

    facts = gather_decision_facts(
        allocation_set_id=allocation_set_id, risk_review_id=risk_review_id
    )

    total_considered = facts.allocation_set.total_opportunities_considered
    total_allocated = facts.allocation_set.total_opportunities_allocated
    assessments = compute_base_assessment_scores(
        contexts=facts.allocation_contexts,
        total_considered=total_considered,
        total_allocated=total_allocated,
        risk_review=facts.risk_review,
        risk_decision_rendered=facts.risk_decision is not None,
    )
    overall_decision_score = compute_overall_decision_score(
        assessments=assessments, parameters=params
    )
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=assessments, parameters=params
    )
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=overall_decision_score,
        conditions=conditions,
        parameters=params,
    )
    reasons: tuple[DecisionReasonRecord, ...] = build_decision_reasons(
        contexts=facts.allocation_contexts,
        assessments=assessments,
        risk_review=facts.risk_review,
    )

    latest = repository.get_latest_decision_for_allocation_set(allocation_set_id)
    version = 1 if latest is None else latest.version + 1
    prior = repository.get_current_decision_for_allocation_set(allocation_set_id)

    resolved_decision_id = decision_id or new_id()

    repository.insert_decision(
        decision_id=resolved_decision_id,
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        version=version,
        parameters_version=params.version,
        overall_decision_score=overall_decision_score,
        assessments=assessments,
        outcome=outcome,
        reasoning=reasoning,
        created_at=at,
    )
    events.record_event(
        decision_id=resolved_decision_id,
        kind="DecisionCreated",
        payload={"allocation_set_id": allocation_set_id, "version": version},
        recorded_at=at,
    )
    events.record_event(
        decision_id=resolved_decision_id,
        kind="DecisionEvaluated",
        payload={"overall_decision_score": str(overall_decision_score)},
        recorded_at=at,
    )

    reason_rows: list[repository.DecisionReason] = []
    for reason in reasons:
        decision_reason_id = new_id()
        repository.insert_decision_reason(
            decision_reason_id=decision_reason_id,
            decision_id=resolved_decision_id,
            reason_type=reason.reason_type,
            value=reason.value,
            narrative=reason.narrative,
            created_at=at,
        )
        reason_rows.append(repository.assemble_decision_reason(decision_reason_id))

    if outcome == "approved":
        events.record_event(
            decision_id=resolved_decision_id,
            kind="DecisionApproved",
            payload={},
            recorded_at=at,
        )
    elif outcome == "approved_with_conditions":
        unmet_count = sum(1 for condition in conditions if not condition.satisfied)
        events.record_event(
            decision_id=resolved_decision_id,
            kind="DecisionApprovedWithConditions",
            payload={"unmet_condition_count": unmet_count},
            recorded_at=at,
        )
    else:
        events.record_event(
            decision_id=resolved_decision_id,
            kind="DecisionRejected",
            payload={"reason": reasoning},
            recorded_at=at,
        )

    decision_row = repository.assemble_decision(resolved_decision_id)

    summary = (
        f"Decision {resolved_decision_id} for allocation set "
        f"{allocation_set_id} (version {version}): {outcome} -- overall "
        f"decision score {overall_decision_score}."
    )
    allocation_summary = (
        f"{total_allocated} of {total_considered} opportunities allocated, "
        f"cash reserve weight {facts.allocation_set.cash_reserve_weight}."
    )
    risk_summary = (
        f"Risk Review {risk_review_id} (version {facts.risk_review.version}): "
        f"overall governance score {facts.risk_review.overall_governance_score}, "
        f"{len(facts.risk_violations)} violation(s) recorded."
    )
    supporting_evidence = {reason.reason_type: reason.value for reason in reasons}

    decision_snapshot_id = new_id()
    repository.insert_decision_snapshot(
        decision_snapshot_id=decision_snapshot_id,
        decision_id=resolved_decision_id,
        summary=summary,
        supporting_evidence=supporting_evidence,
        allocation_summary=allocation_summary,
        risk_summary=risk_summary,
        decision_reasoning=reasoning,
        publication_status=decision_row.status,
        created_at=at,
    )
    snapshot_row = repository.assemble_decision_snapshot(decision_snapshot_id)

    opportunity_ranking_count = sum(
        1 for context in facts.allocation_contexts if context.ranking is not None
    )
    decision_audit_id = new_id()
    repository.insert_decision_audit(
        decision_audit_id=decision_audit_id,
        decision_id=resolved_decision_id,
        allocation_set_id=allocation_set_id,
        allocation_set_version=facts.allocation_set.version,
        risk_review_id=risk_review_id,
        risk_review_version=facts.risk_review.version,
        opportunity_ranking_count=opportunity_ranking_count,
        recorded_at=at,
    )
    audit_row = repository.assemble_decision_audit(decision_audit_id)

    if prior is not None:
        repository.insert_decision_history(
            decision_history_id=new_id(),
            allocation_set_id=allocation_set_id,
            previous_decision_id=prior.decision_id,
            new_decision_id=resolved_decision_id,
            previous_score=prior.overall_decision_score,
            new_score=overall_decision_score,
            previous_outcome=prior.outcome,
            new_outcome=outcome,
            new_version=version,
            recorded_at=at,
        )
        events.record_event(
            decision_id=prior.decision_id,
            kind="DecisionSuperseded",
            payload={"superseded_by_decision_id": resolved_decision_id},
            recorded_at=at,
        )

    return DecisionResult(
        decision=decision_row,
        reasons=tuple(reason_rows),
        conditions=conditions,
        snapshot=snapshot_row,
        audit=audit_row,
    )
