"""Every Relationship lifecycle-driving operation after discovery
(`docs/50` §5.3): validation, review, activation, weakening, decay, and
retirement. Mirrors every prior module's exact split
(`discovery.discover_relationship` reaches only `discovered`; everything
else lives here). `weaken_relationship`/`decay_relationship` contain no
threshold-comparison logic -- the caller decides the transition and
supplies the fresh scores; this module only checks legality and records
the fact (ADR-0034 Context/Consequences item 3).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.market_universe import events, repository
from aurum_core.market_universe.lifecycle import LifecycleError, assert_legal_transition
from aurum_core.market_universe.validation import (
    validate_confidence_score,
    validate_half_life,
    validate_stability_score,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    relationship_id: str
    status: str
    confidence_score: Decimal | None
    stability_score: Decimal | None
    half_life: Decimal | None
    evidence_count: int
    last_validated_at: datetime | None


def _validate_scores(
    confidence_score: Decimal | None,
    stability_score: Decimal | None,
    half_life: Decimal | None,
) -> None:
    if confidence_score is not None:
        validate_confidence_score(confidence_score)
    if stability_score is not None:
        validate_stability_score(stability_score)
    if half_life is not None:
        validate_half_life(half_life)


def _score_payload(
    confidence_score: Decimal | None,
    stability_score: Decimal | None,
    half_life: Decimal | None,
) -> dict[str, str | None]:
    return {
        "confidence_score": (
            str(confidence_score) if confidence_score is not None else None
        ),
        "stability_score": (
            str(stability_score) if stability_score is not None else None
        ),
        "half_life": str(half_life) if half_life is not None else None,
    }


def validate_relationship(
    *,
    relationship_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
    stability_score: Decimal | None = None,
    half_life: Decimal | None = None,
) -> repository.Relationship:
    """`docs/50` §5.3: `discovered` -> `validated`. Always succeeds once
    legal -- no statistical gate (ADR-0034 Context)."""
    _validate_scores(confidence_score, stability_score, half_life)
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "validated")
    events.record_relationship_event(
        relationship_id=relationship_id,
        kind="VALIDATED",
        payload=_score_payload(confidence_score, stability_score, half_life),
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def review_relationship(
    *,
    relationship_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
    stability_score: Decimal | None = None,
    half_life: Decimal | None = None,
) -> repository.Relationship:
    """`docs/50` §5.3: repeatable, status-preserving check-in. Legal
    from `validated`/`active`/`weakening`/`decayed` -- updates
    `last_validated_at` and may revise scores (latest wins), mirrors
    `relationship_discovery`'s own `REVALIDATED` precedent (ADR-0029),
    applied here under the instruction's own `REVIEWED` name."""
    _validate_scores(confidence_score, stability_score, half_life)
    current = repository.assemble_relationship(relationship_id)
    if current.status in ("discovered", "retired"):
        raise LifecycleError(
            "review_relationship requires status 'validated', 'active', "
            f"'weakening', or 'decayed', got {current.status!r}"
        )
    events.record_relationship_event(
        relationship_id=relationship_id,
        kind="REVIEWED",
        payload=_score_payload(confidence_score, stability_score, half_life),
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def activate_relationship(
    *, relationship_id: str, at: datetime, activated_by: str
) -> repository.Relationship:
    """`docs/50` §5.3: `validated` -> `active`. Human/programmatic-
    identity-gated, mirroring `relationship_discovery.
    activate_relationship`'s identical human-gated-promotion pattern."""
    if not activated_by.strip():
        raise ValueError("activated_by must be a non-empty string")
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "active")
    events.record_relationship_event(
        relationship_id=relationship_id,
        kind="ACTIVATED",
        payload={"activated_by": activated_by},
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def weaken_relationship(
    *,
    relationship_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
    stability_score: Decimal | None = None,
    half_life: Decimal | None = None,
) -> repository.Relationship:
    """`docs/50` §5.3: `active` -> `weakening`. Caller-driven fact, no
    threshold logic in this module."""
    _validate_scores(confidence_score, stability_score, half_life)
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "weakening")
    events.record_relationship_event(
        relationship_id=relationship_id,
        kind="WEAKENED",
        payload=_score_payload(confidence_score, stability_score, half_life),
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def decay_relationship(
    *,
    relationship_id: str,
    at: datetime,
    confidence_score: Decimal | None = None,
    stability_score: Decimal | None = None,
    half_life: Decimal | None = None,
) -> repository.Relationship:
    """`docs/50` §5.3: `weakening` -> `decayed`. Caller-driven fact, no
    threshold logic in this module."""
    _validate_scores(confidence_score, stability_score, half_life)
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "decayed")
    events.record_relationship_event(
        relationship_id=relationship_id,
        kind="DECAYED",
        payload=_score_payload(confidence_score, stability_score, half_life),
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def retire_relationship(
    *, relationship_id: str, at: datetime, reason: str
) -> repository.Relationship:
    """`docs/50` §5.3: any non-terminal status -> `retired`. Legal from
    every non-terminal status via this one operation."""
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "retired")
    events.record_relationship_event(
        relationship_id=relationship_id,
        kind="RETIRED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def summarize_monitoring(relationship_id: str) -> MonitoringSnapshot:
    """`docs/50` §5.3: a read-only snapshot assembled from the event
    log, no separate monitoring table."""
    relationship = repository.assemble_relationship(relationship_id)
    return MonitoringSnapshot(
        relationship_id=relationship.relationship_id,
        status=relationship.status,
        confidence_score=relationship.confidence_score,
        stability_score=relationship.stability_score,
        half_life=relationship.half_life,
        evidence_count=len(relationship.evidence_references),
        last_validated_at=relationship.last_validated_at,
    )
