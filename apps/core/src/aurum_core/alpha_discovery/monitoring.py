"""Every alpha candidate lifecycle-driving operation after creation
(`docs/53` §5.3): reviewing, submitting for review, validating,
approving, rejecting, and archiving. Mirrors every prior module's exact
split (`candidates.register_alpha_candidate` reaches only `discovered`;
everything else lives here). `review_alpha` is an ADR-added function
name closing the `discovered -> candidate` gap the instruction's own
Repositories list leaves unnamed (ADR-0037 Context).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.alpha_discovery import events, repository
from aurum_core.alpha_discovery.classification import validate_confidence
from aurum_core.alpha_discovery.lifecycle import assert_legal_transition


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    alpha_candidate_id: str
    status: str
    confidence_score: Decimal | None
    evidence_count: int
    assessment_count: int


def review_alpha(
    *,
    alpha_candidate_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
) -> repository.AlphaCandidate:
    """`docs/53` §5.3: `discovered` -> `candidate`. May revise
    `confidence_score` (latest wins)."""
    if confidence_score is not None:
        validate_confidence(confidence_score)
    current = repository.assemble_candidate(alpha_candidate_id)
    assert_legal_transition(current.status, "candidate")
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="REVIEWED",
        payload={
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            )
        },
        recorded_at=at,
    )
    return repository.assemble_candidate(alpha_candidate_id)


def submit_for_review(
    *, alpha_candidate_id: str, at: datetime
) -> repository.AlphaCandidate:
    """`docs/53` §5.3: `candidate` -> `under_review`. Not identity-
    gated -- only the positive verdict (`approve_alpha`) requires one,
    mirroring the unbroken precedent every prior module's own
    intermediate review step has already set."""
    current = repository.assemble_candidate(alpha_candidate_id)
    assert_legal_transition(current.status, "under_review")
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="SUBMITTED",
        payload={},
        recorded_at=at,
    )
    return repository.assemble_candidate(alpha_candidate_id)


def validate_alpha(
    *,
    alpha_candidate_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
) -> repository.AlphaCandidate:
    """`docs/53` §5.3: `under_review` -> `validated`. Sets
    `validated_at`. May revise `confidence_score` (latest wins)."""
    if confidence_score is not None:
        validate_confidence(confidence_score)
    current = repository.assemble_candidate(alpha_candidate_id)
    assert_legal_transition(current.status, "validated")
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="VALIDATED",
        payload={
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            )
        },
        recorded_at=at,
    )
    return repository.assemble_candidate(alpha_candidate_id)


def approve_alpha(
    *, alpha_candidate_id: str, at: datetime, approved_by: str
) -> repository.AlphaCandidate:
    """`docs/53` §5.3: `validated` -> `approved`. Human/programmatic-
    identity-gated, mirroring every prior "acceptance"-shaped promotion
    in this codebase (`challenger.promote_challenger`, `discovery.
    approve_research_unit`, `relationship_discovery.
    activate_relationship`, `hypothesis_engine.accept_hypothesis`,
    `behavioural_finance.accept_observation`, `research_registry.
    approve_experiment`, `strategy_evolution.promote_strategy`)."""
    if not approved_by.strip():
        raise ValueError("approved_by must be a non-empty string")
    current = repository.assemble_candidate(alpha_candidate_id)
    assert_legal_transition(current.status, "approved")
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="APPROVED",
        payload={"approved_by": approved_by},
        recorded_at=at,
    )
    return repository.assemble_candidate(alpha_candidate_id)


def reject_alpha(
    *, alpha_candidate_id: str, at: datetime, reason: str
) -> repository.AlphaCandidate:
    """`docs/53` §5.3: `validated` -> `rejected`."""
    current = repository.assemble_candidate(alpha_candidate_id)
    assert_legal_transition(current.status, "rejected")
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_candidate(alpha_candidate_id)


def archive_alpha(
    *, alpha_candidate_id: str, at: datetime, reason: str
) -> repository.AlphaCandidate:
    """`docs/53` §5.3: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent (ADR-0037
    Context)."""
    current = repository.assemble_candidate(alpha_candidate_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_candidate(alpha_candidate_id)


def summarize_monitoring(alpha_candidate_id: str) -> MonitoringSnapshot:
    """`docs/53` §5.3: a read-only snapshot assembled from the event
    log plus the evidence/assessment repositories, no separate
    monitoring table."""
    candidate = repository.assemble_candidate(alpha_candidate_id)
    evidence = repository.list_evidence_by_candidate(alpha_candidate_id)
    assessments = repository.list_assessments_by_candidate(alpha_candidate_id)
    return MonitoringSnapshot(
        alpha_candidate_id=candidate.alpha_candidate_id,
        status=candidate.status,
        confidence_score=candidate.confidence_score,
        evidence_count=len(evidence),
        assessment_count=len(assessments),
    )
