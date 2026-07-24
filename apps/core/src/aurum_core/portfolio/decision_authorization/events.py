"""Domain events for `Decision` (`docs/68` §8, ADR-0052) -- seven kinds
named directly by the instruction's own Events section
(`DecisionCreated`, `DecisionEvaluated`, `DecisionApproved`,
`DecisionApprovedWithConditions`, `DecisionRejected`,
`DecisionPublished`, `DecisionArchived`) plus one ADR-added event
(`DecisionSuperseded`) filling the instruction's own undrawn-but-
required supersession gap -- mirrors `risk_governance.events`'
identical "seven named, plus ADR-added lifecycle-completion events"
shape. `record_event`/`list_events_for_decision` are the low-level
append-only primitives every other function in this subpackage
writes/reads through."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.decision_authorization.lifecycle import (
    ALL_DECISION_EVENT_KINDS,
    DecisionEventKind,
)
from aurum_core.portfolio.decision_authorization.models import DecisionEventRow


def record_event(
    *,
    decision_id: str,
    kind: DecisionEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_DECISION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_DECISION_EVENT_KINDS)}, got {kind!r}"
        )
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
    allocation_set_id: str
    risk_review_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionEvaluated:
    decision_id: str
    overall_decision_score: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionApproved:
    decision_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionApprovedWithConditions:
    decision_id: str
    unmet_condition_count: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionRejected:
    decision_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionPublished:
    decision_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionSuperseded:
    decision_id: str
    superseded_by_decision_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionArchived:
    decision_id: str
    reason: str
    at: datetime
