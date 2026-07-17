"""Every lifecycle-driving operation from `accepted` onward (`docs/46`
§5.2/§5.3): acceptance, validation start, confirmation, rejection,
archival, and periodic re-validation of an already-`confirmed`
hypothesis. Mirrors `relationship_discovery.monitoring`'s exact split
(`hypotheses.create_hypothesis` reaches only `proposed`; everything
else lives here).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.hypothesis_engine import events, repository
from aurum_core.hypothesis_engine.lifecycle import (
    LifecycleError,
    assert_legal_transition,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    hypothesis_id: str
    status: str
    confidence_score: Decimal | None
    priority_score: Decimal | None
    validation_count: int
    failure_count: int
    last_review_at: datetime | None


def accept_hypothesis(
    *, hypothesis_id: str, at: datetime, accepted_by: str
) -> repository.Hypothesis:
    """`docs/46` §5.1: `proposed` -> `accepted`. Human/programmatic-
    identity-gated, mirroring `challenger.promote_challenger`/
    `discovery.approve_research_unit`/`relationship_discovery.
    activate_relationship`'s identical human-gated-promotion pattern."""
    if not accepted_by.strip():
        raise ValueError("accepted_by must be a non-empty string")
    current = repository.assemble_hypothesis(hypothesis_id)
    assert_legal_transition(current.status, "accepted")
    events.record_event(
        hypothesis_id=hypothesis_id,
        kind="ACCEPTED",
        payload={"accepted_by": accepted_by},
        recorded_at=at,
    )
    return repository.assemble_hypothesis(hypothesis_id)


def start_validation(*, hypothesis_id: str, at: datetime) -> repository.Hypothesis:
    """`docs/46` §5.1: `accepted` -> `under_validation`. Increments
    `validation_count`."""
    current = repository.assemble_hypothesis(hypothesis_id)
    assert_legal_transition(current.status, "under_validation")
    events.record_event(
        hypothesis_id=hypothesis_id,
        kind="VALIDATION_STARTED",
        payload={},
        recorded_at=at,
    )
    return repository.assemble_hypothesis(hypothesis_id)


def confirm_hypothesis(
    *, hypothesis_id: str, at: datetime, confidence_score: Decimal | None = None
) -> repository.Hypothesis:
    """`docs/46` §5.1: `under_validation` -> `confirmed`."""
    current = repository.assemble_hypothesis(hypothesis_id)
    assert_legal_transition(current.status, "confirmed")
    events.record_event(
        hypothesis_id=hypothesis_id,
        kind="CONFIRMED",
        payload={
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            )
        },
        recorded_at=at,
    )
    return repository.assemble_hypothesis(hypothesis_id)


def reject_hypothesis(
    *, hypothesis_id: str, reason: str, at: datetime
) -> repository.Hypothesis:
    """`docs/46` §5.1: `proposed`/`accepted`/`under_validation` ->
    `rejected`. Increments `failure_count` regardless of source status
    -- a rejection is a rejection (ADR-0030 Decision)."""
    current = repository.assemble_hypothesis(hypothesis_id)
    assert_legal_transition(current.status, "rejected")
    events.record_event(
        hypothesis_id=hypothesis_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_hypothesis(hypothesis_id)


def archive_hypothesis(
    *, hypothesis_id: str, reason: str, at: datetime
) -> repository.Hypothesis:
    """`docs/46` §5.1: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    `research_scheduler.cancel()`/`relationship_discovery.
    retire_relationship()`'s identical precedent (never an ambiguous
    multi-function shared target)."""
    current = repository.assemble_hypothesis(hypothesis_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        hypothesis_id=hypothesis_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_hypothesis(hypothesis_id)


def revalidate_hypothesis(
    *,
    hypothesis_id: str,
    passed: bool,
    at: datetime,
    confidence_score: Decimal | None = None,
) -> repository.Hypothesis:
    """`docs/46` §5.1: periodic re-confirmation of an already-
    `confirmed` hypothesis. Only legal while `confirmed` -- never
    relies on the shared transition-legality table alone (the exact
    ambiguity class `research_scheduler.retry()` had to fix, ADR-0028);
    this function checks `current.status` explicitly instead. On
    failure, `failure_count` increments but the hypothesis is **never
    automatically demoted** -- an operator decides whether to
    `reject_hypothesis`/`archive_hypothesis` explicitly (ADR-0030
    Consequences item 4)."""
    current = repository.assemble_hypothesis(hypothesis_id)
    if current.status != "confirmed":
        raise LifecycleError(
            f"revalidate_hypothesis requires status 'confirmed', got "
            f"{current.status!r}"
        )
    if passed:
        events.record_event(
            hypothesis_id=hypothesis_id,
            kind="REVALIDATED",
            payload={
                "confidence_score": (
                    str(confidence_score) if confidence_score is not None else None
                )
            },
            recorded_at=at,
        )
    else:
        events.record_event(
            hypothesis_id=hypothesis_id,
            kind="REVALIDATION_FAILED",
            payload={},
            recorded_at=at,
        )
    return repository.assemble_hypothesis(hypothesis_id)


def summarize_monitoring(hypothesis_id: str) -> MonitoringSnapshot:
    """`docs/46` §5.1: a read-only snapshot assembled from the event
    log, no separate monitoring table."""
    hypothesis = repository.assemble_hypothesis(hypothesis_id)
    return MonitoringSnapshot(
        hypothesis_id=hypothesis.hypothesis_id,
        status=hypothesis.status,
        confidence_score=hypothesis.confidence_score,
        priority_score=hypothesis.priority_score,
        validation_count=hypothesis.validation_count,
        failure_count=hypothesis.failure_count,
        last_review_at=hypothesis.last_review_at,
    )
