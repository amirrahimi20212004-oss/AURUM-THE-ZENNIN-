"""Domain events for `RiskReview` (`docs/67` §3.4, ADR-0051) -- seven
kinds named directly by the instruction's own Events section
(`RiskReviewCreated`, `RiskReviewCompleted`, `RiskApproved`,
`RiskApprovedWithWarnings`, `RiskRejected`, `RiskViolationRecorded`,
`ConstraintEvaluated`) plus two ADR-added events
(`RiskReviewSuperseded`, `RiskReviewArchived`) filling the instruction's
own undrawn-but-required lifecycle gaps. `record_event`/
`list_events_for_risk_review` are the low-level append-only primitives
every other function in this subpackage writes/reads through -- a
dedicated `risk_review_events` log, mirroring
`capital_allocation.events`'s identical shape."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.risk_governance.lifecycle import (
    ALL_RISK_REVIEW_EVENT_KINDS,
    RiskReviewEventKind,
)
from aurum_core.portfolio.risk_governance.models import RiskReviewEventRow


def record_event(
    *,
    risk_review_id: str,
    kind: RiskReviewEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_RISK_REVIEW_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_RISK_REVIEW_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            RiskReviewEventRow(
                risk_review_id=risk_review_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_risk_review(
    risk_review_id: str,
) -> tuple[RiskReviewEventRow, ...]:
    """Every event ever recorded for `risk_review_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskReviewEventRow)
                .where(RiskReviewEventRow.risk_review_id == risk_review_id)
                .order_by(RiskReviewEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReviewCreated:
    risk_review_id: str
    allocation_set_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReviewCompleted:
    risk_review_id: str
    overall_governance_score: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstraintEvaluated:
    risk_review_id: str
    risk_constraint_id: str
    constraint_type: str
    breached: bool
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskViolationRecorded:
    risk_review_id: str
    risk_violation_id: str
    constraint_type: str
    severity: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskApproved:
    risk_review_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskApprovedWithWarnings:
    risk_review_id: str
    violation_count: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskRejected:
    risk_review_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReviewSuperseded:
    risk_review_id: str
    superseded_by_risk_review_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReviewArchived:
    risk_review_id: str
    reason: str
    at: datetime
