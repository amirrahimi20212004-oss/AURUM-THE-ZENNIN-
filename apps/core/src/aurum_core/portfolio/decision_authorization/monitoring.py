"""Decision-authorization monitoring queries (`docs/68` §10, ADR-0052).
All queries here read already-persisted `Decision`/`DecisionEventRow`
rows -- no new statistics, no ML, no optimisation, purely deterministic
aggregation. Whole-history aggregates delegate to a direct SQL
`COUNT`/`AVG`/`GROUP BY`/column-select rather than an in-Python scan
over every decision's own full event-log resolution -- a proactive
application of the disclosed, found-and-fixed Milestone 47 performance
lesson (`[[aurum-test-isolation-pattern]]`), the same discipline
`risk_governance.monitoring` already established one milestone ago.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select

from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.decision_authorization.models import (
    DecisionEventRow,
    DecisionRow,
)
from aurum_core.portfolio.decision_authorization.repository import (
    get_latest_decision_for_allocation_set,
)


def compute_approval_rate() -> Decimal | None:
    """`docs/68` §10: fraction of all decisions ever rendered with
    outcome `"approved"` -- `None` if no decision has ever been
    rendered."""
    return _outcome_rate("approved")


def compute_conditional_approval_rate() -> Decimal | None:
    """`docs/68` §10: fraction of all decisions ever rendered with
    outcome `"approved_with_conditions"`."""
    return _outcome_rate("approved_with_conditions")


def compute_rejection_rate() -> Decimal | None:
    """`docs/68` §10: fraction of all decisions ever rendered with
    outcome `"rejected"`."""
    return _outcome_rate("rejected")


def _outcome_rate(outcome: str) -> Decimal | None:
    with session_scope() as session:
        total = session.execute(
            select(func.count()).select_from(DecisionRow)
        ).scalar_one()
        if total == 0:
            return None
        matching = session.execute(
            select(func.count())
            .select_from(DecisionRow)
            .where(DecisionRow.outcome == outcome)
        ).scalar_one()
    return Decimal(matching) / Decimal(total)


def compute_average_decision_score() -> Decimal | None:
    """`docs/68` §10: mean `overall_decision_score` across every decision
    ever created -- `None` if none exist."""
    with session_scope() as session:
        rows = (
            session.execute(select(DecisionRow.overall_decision_score)).scalars().all()
        )
    if not rows:
        return None
    return sum(rows, Decimal(0)) / Decimal(len(rows))


def _confidence_bucket(value: Decimal) -> str:
    """`docs/68` §10: closed-form step function -- never a subjective
    judgement, mirrors `risk_governance.constraints._severity_for_ratio`'s
    identical bucketing discipline."""
    if value >= Decimal("0.80"):
        return "high"
    if value >= Decimal("0.50"):
        return "medium"
    return "low"


def compute_decision_confidence_distribution() -> dict[str, int]:
    """`docs/68` §10: count of decisions ever rendered, bucketed by
    their own `decision_confidence` assessment dimension. A single
    direct column select, never a full per-row status resolution."""
    with session_scope() as session:
        rows = session.execute(select(DecisionRow.assessments)).scalars().all()
    counts: dict[str, int] = {}
    for assessments in rows:
        value = Decimal(assessments.get("decision_confidence", "0"))
        bucket = _confidence_bucket(value)
        counts[bucket] = counts.get(bucket, 0) + 1
    return counts


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionTrendPoint:
    decision_id: str
    created_at: datetime
    overall_decision_score: Decimal


def compute_decision_trend(limit: int) -> tuple[DecisionTrendPoint, ...]:
    """`docs/68` §10: the `limit` most recent decisions' own overall
    decision score, chronological (oldest of the selected window
    first)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionRow).order_by(DecisionRow.created_at.desc()).limit(limit)
            )
            .scalars()
            .all()
        )
    points = [
        DecisionTrendPoint(
            decision_id=row.decision_id,
            created_at=row.created_at,
            overall_decision_score=row.overall_decision_score,
        )
        for row in rows
    ]
    points.reverse()
    return tuple(points)


def compute_portfolio_readiness() -> Decimal | None:
    """`docs/68` §10: fraction of allocation sets whose own *current*
    (highest-version) decision has an outcome other than `"rejected"` --
    a status-based platform-health metric, deliberately distinct from
    `compute_average_governance_score`-style dimension averaging.
    `None` if no decision has ever been rendered."""
    with session_scope() as session:
        allocation_set_ids = tuple(
            session.execute(select(DecisionRow.allocation_set_id).distinct())
            .scalars()
            .all()
        )
    if not allocation_set_ids:
        return None
    ready = 0
    for allocation_set_id in allocation_set_ids:
        latest = get_latest_decision_for_allocation_set(allocation_set_id)
        if latest is not None and latest.outcome != "rejected":
            ready += 1
    return Decimal(ready) / Decimal(len(allocation_set_ids))


def compute_governance_completion() -> Decimal | None:
    """`docs/68` §10: mean `governance_readiness` assessment dimension
    across every decision ever created -- how thorough upstream
    governance tends to be, in aggregate, mirrors `risk_governance
    .monitoring.compute_average_governance_score`'s identical precedent
    applied to a different named dimension."""
    with session_scope() as session:
        rows = session.execute(select(DecisionRow.assessments)).scalars().all()
    if not rows:
        return None
    values = [
        Decimal(assessments.get("governance_readiness", "0")) for assessments in rows
    ]
    return sum(values, Decimal(0)) / Decimal(len(values))


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicationHistoryPoint:
    decision_id: str
    published_at: datetime


def compute_publication_history(limit: int) -> tuple[PublicationHistoryPoint, ...]:
    """`docs/68` §10: the `limit` most recent `DecisionPublished` events,
    chronological (oldest of the selected window first)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    with session_scope() as session:
        rows = session.execute(
            select(DecisionEventRow.decision_id, DecisionEventRow.recorded_at)
            .where(DecisionEventRow.kind == "DecisionPublished")
            .order_by(DecisionEventRow.recorded_at.desc())
            .limit(limit)
        ).all()
    points = [
        PublicationHistoryPoint(decision_id=row[0], published_at=row[1]) for row in rows
    ]
    points.reverse()
    return tuple(points)


def compute_decision_count() -> int:
    """A direct `COUNT(*)` -- mirrors `risk_governance.monitoring
    .compute_review_count`'s identical precedent."""
    with session_scope() as session:
        return session.execute(
            select(func.count()).select_from(DecisionRow)
        ).scalar_one()


def compute_outcome_distribution() -> dict[str, int]:
    """`docs/68` §10: count of decisions ever rendered per `outcome` --
    a finer-grained sibling of `compute_approval_rate`/
    `compute_conditional_approval_rate`/`compute_rejection_rate`."""
    with session_scope() as session:
        rows = session.execute(
            select(DecisionRow.outcome, func.count()).group_by(DecisionRow.outcome)
        ).all()
    return {row[0]: row[1] for row in rows}
