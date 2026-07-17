"""Every lifecycle-driving operation after discovery (`docs/45` §5.3):
repeat validation, activation, stability-driven weakening/decay, and
retirement. This module never re-fetches its own history to
auto-detect decay -- the caller drives each monitoring cycle explicitly
with fresh data, the same "explicit input, never autonomously fetched"
discipline `risk.AccountState`/`execution_analysis.
TradeExecutionRecord`/`knowledge_graph.SyncScope` already established.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.relationship_discovery import events, repository
from aurum_core.relationship_discovery.lifecycle import (
    EventKind,
    LifecycleError,
    assert_legal_transition,
)
from aurum_core.relationship_discovery.scoring import (
    compute_confidence_score,
    compute_stability_score,
    compute_strength_score,
)
from aurum_core.relationship_discovery.validation import (
    ValidationParameters,
    validate_relationship_candidate,
)

_DEFAULT_VALIDATION_PARAMS = ValidationParameters()


@dataclass(frozen=True, slots=True, kw_only=True)
class StabilityParameters:
    weakening_stability_threshold: Decimal = Decimal("0.5")
    """RD-03: below this, an `active` relationship weakens."""
    decay_stability_threshold: Decimal = Decimal("0.25")
    """RD-04: below this, a `weakening` relationship decays."""

    def __post_init__(self) -> None:
        if not (Decimal("0") <= self.decay_stability_threshold <= Decimal("1")):
            raise ValueError(
                "decay_stability_threshold must be within [0, 1], got "
                f"{self.decay_stability_threshold}"
            )
        if not (Decimal("0") <= self.weakening_stability_threshold <= Decimal("1")):
            raise ValueError(
                "weakening_stability_threshold must be within [0, 1], got "
                f"{self.weakening_stability_threshold}"
            )
        if self.decay_stability_threshold >= self.weakening_stability_threshold:
            raise ValueError(
                "decay_stability_threshold must be strictly below "
                "weakening_stability_threshold"
            )


_DEFAULT_STABILITY_PARAMS = StabilityParameters()


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    relationship_id: str
    status: str
    strength_score: Decimal | None
    stability_score: Decimal | None
    confidence_score: Decimal | None
    validation_count: int
    failure_count: int
    drift: Decimal | None
    last_validation_at: datetime | None


def revalidate_relationship(
    *,
    relationship_id: str,
    metric_value: Decimal,
    sample_size: int,
    at: datetime,
    stability_history: tuple[Decimal, ...] = (),
    validation_params: ValidationParameters = _DEFAULT_VALIDATION_PARAMS,
    confidence_target_sample_size: int = 100,
) -> repository.Relationship:
    """`docs/45` §5.3. `candidate` -> `validated` on the first success;
    bookkeeping-only `REVALIDATED`/`VALIDATION_FAILED` thereafter --
    never relies on the shared transition-legality table alone to
    decide which event kind to emit (the exact ambiguity class
    `research_scheduler.retry()` had to fix, ADR-0028); this function
    branches explicitly on `current.status` instead."""
    current = repository.assemble_relationship(relationship_id)
    if current.status in ("decayed", "retired"):
        raise LifecycleError(
            f"cannot revalidate a relationship in status {current.status!r} -- "
            "rediscover it fresh instead"
        )

    result = validate_relationship_candidate(
        metric_value=metric_value, sample_size=sample_size, params=validation_params
    )
    if not result.passed:
        events.record_event(
            relationship_id=relationship_id,
            kind="VALIDATION_FAILED",
            payload={
                "metric_value": str(metric_value),
                "sample_size": sample_size,
                "reasons": list(result.reasons),
            },
            recorded_at=at,
        )
        return repository.assemble_relationship(relationship_id)

    strength_score = compute_strength_score(metric_value)
    stability_score = compute_stability_score(stability_history)
    confidence_score = compute_confidence_score(
        sample_size, target_sample_size=confidence_target_sample_size
    )
    payload = {
        "metric_value": str(metric_value),
        "sample_size": sample_size,
        "strength_score": str(strength_score),
        "stability_score": (
            str(stability_score) if stability_score is not None else None
        ),
        "confidence_score": str(confidence_score),
    }
    kind: EventKind = "VALIDATED" if current.status == "candidate" else "REVALIDATED"
    events.record_event(
        relationship_id=relationship_id, kind=kind, payload=payload, recorded_at=at
    )
    return repository.assemble_relationship(relationship_id)


def activate_relationship(
    *, relationship_id: str, at: datetime, activated_by: str
) -> repository.Relationship:
    """`docs/45` §5.3: `validated` -> `active`. Human/programmatic-
    identity-gated, mirroring `challenger.promote_challenger`/
    `discovery.approve_research_unit`'s identical human-gated-promotion
    pattern."""
    if not activated_by.strip():
        raise ValueError("activated_by must be a non-empty string")
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "active")
    events.record_event(
        relationship_id=relationship_id,
        kind="ACTIVATED",
        payload={"activated_by": activated_by},
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


def evaluate_stability(
    *,
    relationship_id: str,
    latest_stability_score: Decimal,
    latest_strength_score: Decimal,
    at: datetime,
    params: StabilityParameters = _DEFAULT_STABILITY_PARAMS,
) -> repository.Relationship:
    """`docs/45` §5.3: threshold-crossing `active` -> `weakening` ->
    `decayed`. Only legal from `active`/`weakening` -- a relationship
    must pass through `weakening` before it can ever reach `decayed`
    (mirrors the state machine exactly; no direct `active` ->
    `decayed` jump is possible). No automatic recovery: a score back
    above threshold while already `weakening` is a no-op, not a demotion
    back to `active` (ADR-0029 Decision)."""
    current = repository.assemble_relationship(relationship_id)
    payload = {
        "stability_score": str(latest_stability_score),
        "strength_score": str(latest_strength_score),
    }
    if current.status == "active":
        if latest_stability_score < params.weakening_stability_threshold:
            events.record_event(
                relationship_id=relationship_id,
                kind="WEAKENED",
                payload=payload,
                recorded_at=at,
            )
        return repository.assemble_relationship(relationship_id)
    if current.status == "weakening":
        if latest_stability_score < params.decay_stability_threshold:
            events.record_event(
                relationship_id=relationship_id,
                kind="DECAYED",
                payload=payload,
                recorded_at=at,
            )
        return repository.assemble_relationship(relationship_id)
    raise LifecycleError(
        f"evaluate_stability requires status 'active' or 'weakening', got "
        f"{current.status!r}"
    )


def retire_relationship(
    *, relationship_id: str, reason: str, at: datetime
) -> repository.Relationship:
    """`docs/45` §5.3: any non-terminal status -> `retired`. Legal from
    every non-terminal status via this one operation -- mirrors
    `research_scheduler.cancel()`'s identical precedent (never an
    ambiguous multi-function shared target)."""
    current = repository.assemble_relationship(relationship_id)
    assert_legal_transition(current.status, "retired")
    events.record_event(
        relationship_id=relationship_id,
        kind="RETIRED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_relationship(relationship_id)


_VALIDATION_CYCLE_KINDS = frozenset(
    {"DISCOVERED", "VALIDATED", "REVALIDATED", "VALIDATION_FAILED"}
)


def summarize_monitoring(relationship_id: str) -> MonitoringSnapshot:
    """`docs/45` §5.3: stability, drift versus the first recorded
    metric, validation/failure counts, current scores -- assembled from
    the event log, no separate monitoring table."""
    relationship = repository.assemble_relationship(relationship_id)
    first_metric: Decimal | None = None
    latest_metric: Decimal | None = None
    for event in events.list_events_for_relationship(relationship_id):
        if event.kind not in _VALIDATION_CYCLE_KINDS:
            continue
        raw = event.payload.get("metric_value")
        if raw is None:
            continue
        value = Decimal(raw)
        if first_metric is None:
            first_metric = value
        latest_metric = value

    drift = (
        latest_metric - first_metric
        if first_metric is not None and latest_metric is not None
        else None
    )
    return MonitoringSnapshot(
        relationship_id=relationship.relationship_id,
        status=relationship.status,
        strength_score=relationship.strength_score,
        stability_score=relationship.stability_score,
        confidence_score=relationship.confidence_score,
        validation_count=relationship.validation_count,
        failure_count=relationship.failure_count,
        drift=drift,
        last_validation_at=relationship.last_validation_at,
    )
