"""Every Decision/Recommendation lifecycle-driving operation after
creation (`docs/56` §5.3): evaluation start, approval/rejection,
review/accept/decline, and archival. Mirrors every prior module's exact
split (`decisions.create_decision` reaches only `created`; everything
else lives here). Only `approve_decision`/`accept_recommendation` are
identity-gated (`approved_by`/`accepted_by`) -- the two human-verdict-
shaped operations this milestone; `reject_decision`/
`decline_recommendation` each require a `reason` instead.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.decision_engine import events, repository
from aurum_core.decision_engine.lifecycle import (
    assert_legal_decision_transition,
    assert_legal_recommendation_transition,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    decision_id: str
    status: str
    evidence_count: int
    recommendation_count: int


def begin_evaluation(*, decision_id: str, at: datetime) -> repository.Decision:
    """`docs/56` §5.3: `created` -> `evaluating`."""
    current = repository.assemble_decision(decision_id)
    assert_legal_decision_transition(current.status, "evaluating")
    events.record_event(
        decision_id=decision_id, kind="EVALUATION_STARTED", payload={}, recorded_at=at
    )
    return repository.assemble_decision(decision_id)


def approve_decision(
    *, decision_id: str, at: datetime, approved_by: str
) -> repository.Decision:
    """`docs/56` §5.3: `recommended` -> `approved`. Requires a
    non-empty `approved_by` identity. Deliberately independent of any
    specific recommendation's own acceptance/decline (ADR-0040
    Context/Consequences item 2)."""
    if not approved_by.strip():
        raise ValueError("approved_by must be a non-empty string")
    current = repository.assemble_decision(decision_id)
    assert_legal_decision_transition(current.status, "approved")
    events.record_event(
        decision_id=decision_id,
        kind="APPROVED",
        payload={"approved_by": approved_by},
        recorded_at=at,
    )
    return repository.assemble_decision(decision_id)


def reject_decision(
    *, decision_id: str, at: datetime, reason: str
) -> repository.Decision:
    """`docs/56` §5.3: `recommended` -> `rejected`. Requires a
    non-empty `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_decision(decision_id)
    assert_legal_decision_transition(current.status, "rejected")
    events.record_event(
        decision_id=decision_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_decision(decision_id)


def archive_decision(
    *, decision_id: str, at: datetime, reason: str
) -> repository.Decision:
    """`docs/56` §5.3: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent. Also swept, at
    read time, into every recommendation under this decision (`docs/56`
    §5.1 Recommendation lifecycle; ADR-0040 Context/Consequences item
    4) -- but never into evidence, which remains a historical fact."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_decision(decision_id)
    assert_legal_decision_transition(current.status, "archived")
    events.record_event(
        decision_id=decision_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_decision(decision_id)


def review_recommendation(
    *, recommendation_id: str, at: datetime
) -> repository.DecisionRecommendation:
    """`docs/56` §5.3: recommendation `generated` -> `reviewed`."""
    current = repository.assemble_recommendation(recommendation_id)
    assert_legal_recommendation_transition(current.status, "reviewed")
    events.record_event(
        decision_id=current.decision_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=at,
    )
    return repository.assemble_recommendation(recommendation_id)


def accept_recommendation(
    *, recommendation_id: str, at: datetime, accepted_by: str
) -> repository.DecisionRecommendation:
    """`docs/56` §5.3: recommendation `reviewed` -> `accepted`. Requires
    a non-empty `accepted_by` identity."""
    if not accepted_by.strip():
        raise ValueError("accepted_by must be a non-empty string")
    current = repository.assemble_recommendation(recommendation_id)
    assert_legal_recommendation_transition(current.status, "accepted")
    events.record_event(
        decision_id=current.decision_id,
        kind="ACCEPTED",
        payload={"recommendation_id": recommendation_id, "accepted_by": accepted_by},
        recorded_at=at,
    )
    return repository.assemble_recommendation(recommendation_id)


def decline_recommendation(
    *, recommendation_id: str, at: datetime, reason: str
) -> repository.DecisionRecommendation:
    """`docs/56` §5.3: recommendation `reviewed` -> `declined`. Requires
    a non-empty `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_recommendation(recommendation_id)
    assert_legal_recommendation_transition(current.status, "declined")
    events.record_event(
        decision_id=current.decision_id,
        kind="DECLINED",
        payload={"recommendation_id": recommendation_id, "reason": reason},
        recorded_at=at,
    )
    return repository.assemble_recommendation(recommendation_id)


def summarize_monitoring(decision_id: str) -> MonitoringSnapshot:
    """`docs/56` §5.3/§7: a read-only snapshot assembled from the event
    log plus the evidence/recommendation repositories, no separate
    monitoring table."""
    decision = repository.assemble_decision(decision_id)
    evidence = repository.list_evidence_by_decision(decision_id)
    recommendations = repository.list_recommendations_by_decision(decision_id)
    return MonitoringSnapshot(
        decision_id=decision.decision_id,
        status=decision.status,
        evidence_count=len(evidence),
        recommendation_count=len(recommendations),
    )
