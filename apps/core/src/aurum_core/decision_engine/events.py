"""Domain events (`docs/56` §3.6) -- `DecisionCreated`,
`DecisionEvaluationStarted`, `EvidenceAttached`, `RecommendationGenerated`,
`RecommendationReviewed`, `RecommendationAccepted`, `RecommendationDeclined`,
`DecisionApproved`, `DecisionRejected`, `DecisionArchived` are real,
importable dataclasses, not just string labels in a log. All ten of the
instruction's own named events map onto event kinds -- zero additive
kinds needed, the ninth consecutive milestone with this property
(ADR-0040 Consequences item 1). `record_event`/`list_events_for_decision`
are the low-level append-only primitives every other function in this
package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.decision_engine.db import session_scope
from aurum_core.decision_engine.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.decision_engine.models import DecisionEventRow


def record_event(
    *,
    decision_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            DecisionEventRow(
                decision_id=decision_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_decision(decision_id: str) -> tuple[DecisionEventRow, ...]:
    """Every event ever recorded for `decision_id`, in `id` (insertion)
    order -- the same "append order is the natural, honest order"
    convention every other module's `list_events_for_*` already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionEventRow)
                .where(DecisionEventRow.decision_id == decision_id)
                .order_by(DecisionEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionCreated:
    decision_id: str
    decision_name: str
    decision_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionEvaluationStarted:
    decision_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceAttached:
    decision_id: str
    evidence_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationGenerated:
    decision_id: str
    recommendation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationReviewed:
    decision_id: str
    recommendation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationAccepted:
    decision_id: str
    recommendation_id: str
    accepted_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationDeclined:
    decision_id: str
    recommendation_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionApproved:
    decision_id: str
    approved_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionRejected:
    decision_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionArchived:
    decision_id: str
    reason: str
    at: datetime
