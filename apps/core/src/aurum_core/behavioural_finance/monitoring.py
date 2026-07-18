"""Every lifecycle-driving operation from `reviewed` onward (`docs/49`
§5.2/§5.3): reviewing, accepting, rejecting, and archiving. Mirrors
every prior module's exact split (`observations.register_observation`
reaches only `observed`; everything else lives here).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.behavioural_finance import events, repository
from aurum_core.behavioural_finance.classification import validate_confidence_score
from aurum_core.behavioural_finance.lifecycle import assert_legal_transition


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    observation_id: str
    status: str
    confidence_score: Decimal | None
    evidence_count: int
    last_review_at: datetime


def review_observation(
    *,
    observation_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
) -> repository.Observation:
    """`docs/49` §5.1: `observed` -> `reviewed`. May revise
    `confidence_score` (latest wins, mirrors `hypothesis_engine`'s own
    handling)."""
    if confidence_score is not None:
        validate_confidence_score(confidence_score)
    current = repository.assemble_observation(observation_id)
    assert_legal_transition(current.status, "reviewed")
    events.record_event(
        observation_id=observation_id,
        kind="REVIEWED",
        payload={
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            )
        },
        recorded_at=at,
    )
    return repository.assemble_observation(observation_id)


def accept_observation(
    *,
    observation_id: str,
    at: datetime,
    accepted_by: str,
    confidence_score: Decimal | None = None,
) -> repository.Observation:
    """`docs/49` §5.1: `reviewed` -> `accepted`. Human/programmatic-
    identity-gated, mirroring `challenger.promote_challenger`/
    `discovery.approve_research_unit`/`relationship_discovery.
    activate_relationship`/`hypothesis_engine.accept_hypothesis`'s
    identical human-gated-promotion pattern (ADR-0033 Context)."""
    if not accepted_by.strip():
        raise ValueError("accepted_by must be a non-empty string")
    if confidence_score is not None:
        validate_confidence_score(confidence_score)
    current = repository.assemble_observation(observation_id)
    assert_legal_transition(current.status, "accepted")
    events.record_event(
        observation_id=observation_id,
        kind="ACCEPTED",
        payload={
            "accepted_by": accepted_by,
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            ),
        },
        recorded_at=at,
    )
    return repository.assemble_observation(observation_id)


def reject_observation(
    *, observation_id: str, at: datetime, reason: str
) -> repository.Observation:
    """`docs/49` §5.1: `reviewed` -> `rejected`."""
    current = repository.assemble_observation(observation_id)
    assert_legal_transition(current.status, "rejected")
    events.record_event(
        observation_id=observation_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_observation(observation_id)


def archive_observation(
    *, observation_id: str, at: datetime, reason: str
) -> repository.Observation:
    """`docs/49` §5.1: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent."""
    current = repository.assemble_observation(observation_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        observation_id=observation_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_observation(observation_id)


def summarize_monitoring(observation_id: str) -> MonitoringSnapshot:
    """`docs/49` §5.1: a read-only snapshot assembled from the event
    log, no separate monitoring table."""
    observation = repository.assemble_observation(observation_id)
    return MonitoringSnapshot(
        observation_id=observation.observation_id,
        status=observation.status,
        confidence_score=observation.confidence_score,
        evidence_count=len(observation.evidence_references),
        last_review_at=observation.last_review_at,
    )
