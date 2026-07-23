"""Risk-governance monitoring queries (`docs/67` §9, ADR-0051). All
queries here read already-persisted `RiskReview`/`RiskConstraint`/
`RiskViolation`/`RiskDecision` rows -- no new statistics, no ML, no
optimisation, purely deterministic aggregation. Whole-history aggregates
(`list_most_violated_constraints`, `compute_average_portfolio_volatility`,
`compute_average_leverage`, `compute_constraint_distribution`,
`compute_violation_distribution`) delegate to a direct SQL `COUNT`/
`AVG`/`GROUP BY` rather than an in-Python scan over every review's every
constraint/violation -- a proactive application of the disclosed,
found-and-fixed Milestone 47 performance lesson
(`[[aurum-test-isolation-pattern]]`), the same discipline
`capital_allocation.monitoring` already established one milestone ago.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select

from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.risk_governance.models import (
    RiskConstraintRow,
    RiskDecisionRow,
    RiskReviewRow,
    RiskViolationRow,
)


def compute_approval_rate() -> Decimal | None:
    """`docs/67` §9: fraction of all rendered decisions that were
    `"approved"` or `"approved_with_warnings"` -- `None` if no decision
    has ever been rendered."""
    with session_scope() as session:
        total = session.execute(
            select(func.count()).select_from(RiskDecisionRow)
        ).scalar_one()
        if total == 0:
            return None
        approved = session.execute(
            select(func.count())
            .select_from(RiskDecisionRow)
            .where(RiskDecisionRow.outcome.in_(("approved", "approved_with_warnings")))
        ).scalar_one()
    return Decimal(approved) / Decimal(total)


def compute_rejection_rate() -> Decimal | None:
    """`docs/67` §9: fraction of all rendered decisions that were
    `"rejected"` -- `None` if no decision has ever been rendered."""
    with session_scope() as session:
        total = session.execute(
            select(func.count()).select_from(RiskDecisionRow)
        ).scalar_one()
        if total == 0:
            return None
        rejected = session.execute(
            select(func.count())
            .select_from(RiskDecisionRow)
            .where(RiskDecisionRow.outcome == "rejected")
        ).scalar_one()
    return Decimal(rejected) / Decimal(total)


@dataclass(frozen=True, slots=True, kw_only=True)
class MostViolatedConstraint:
    constraint_type: str
    violation_count: int


def list_most_violated_constraints(limit: int) -> tuple[MostViolatedConstraint, ...]:
    """`docs/67` §9: constraint types ranked by how many `RiskViolation`
    rows they have ever produced, descending. Backed by a single grouped
    SQL count."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    with session_scope() as session:
        rows = session.execute(
            select(RiskViolationRow.constraint_type, func.count())
            .group_by(RiskViolationRow.constraint_type)
            .order_by(func.count().desc())
            .limit(limit)
        ).all()
    return tuple(
        MostViolatedConstraint(constraint_type=row[0], violation_count=row[1])
        for row in rows
    )


def compute_average_governance_score() -> Decimal | None:
    """`docs/67` §9: mean `overall_governance_score` across every risk
    review ever created -- `None` if none exist."""
    with session_scope() as session:
        rows = (
            session.execute(select(RiskReviewRow.overall_governance_score))
            .scalars()
            .all()
        )
    if not rows:
        return None
    return sum(rows, Decimal(0)) / Decimal(len(rows))


def _average_observed_value_for_constraint_type(constraint_type: str) -> Decimal | None:
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskConstraintRow.observed_value).where(
                    RiskConstraintRow.constraint_type == constraint_type
                )
            )
            .scalars()
            .all()
        )
    if not rows:
        return None
    return sum(rows, Decimal(0)) / Decimal(len(rows))


def compute_average_portfolio_volatility() -> Decimal | None:
    """`docs/67` §9: mean observed `max_portfolio_volatility` value
    across every review that evaluated it."""
    return _average_observed_value_for_constraint_type("max_portfolio_volatility")


def compute_average_leverage() -> Decimal | None:
    """`docs/67` §9: mean observed `max_leverage` value across every
    review that evaluated it -- structurally always `<= 1` on this
    platform (ADR-0051 Context, scoring.py)."""
    return _average_observed_value_for_constraint_type("max_leverage")


def compute_constraint_distribution() -> dict[str, int]:
    """`docs/67` §9: count of `RiskConstraint` rows ever recorded, per
    `constraint_type`."""
    with session_scope() as session:
        rows = session.execute(
            select(RiskConstraintRow.constraint_type, func.count()).group_by(
                RiskConstraintRow.constraint_type
            )
        ).all()
    return {row[0]: row[1] for row in rows}


def compute_violation_distribution() -> dict[str, int]:
    """`docs/67` §9: count of `RiskViolation` rows ever recorded, per
    `severity`."""
    with session_scope() as session:
        rows = session.execute(
            select(RiskViolationRow.severity, func.count()).group_by(
                RiskViolationRow.severity
            )
        ).all()
    return {row[0]: row[1] for row in rows}


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskTrendPoint:
    risk_review_id: str
    created_at: datetime
    overall_governance_score: Decimal


def compute_risk_trend(limit: int) -> tuple[RiskTrendPoint, ...]:
    """`docs/67` §9: the `limit` most recent reviews' own overall
    governance score, chronological (oldest of the selected window
    first)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskReviewRow)
                .order_by(RiskReviewRow.created_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
    points = [
        RiskTrendPoint(
            risk_review_id=row.risk_review_id,
            created_at=row.created_at,
            overall_governance_score=row.overall_governance_score,
        )
        for row in rows
    ]
    points.reverse()
    return tuple(points)


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioHealthTrendPoint:
    risk_review_id: str
    created_at: datetime
    health_score: Decimal


_HEALTH_DIMENSIONS: tuple[str, ...] = (
    "capital_preservation",
    "diversification",
    "liquidity",
    "concentration",
)


def compute_portfolio_health_trend(limit: int) -> tuple[PortfolioHealthTrendPoint, ...]:
    """`docs/67` §9: the `limit` most recent reviews' own "portfolio
    health" -- a narrower composite than the full governance score,
    averaging only the capital-preservation/diversification/liquidity/
    concentration assessment dimensions, chronological."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskReviewRow)
                .order_by(RiskReviewRow.created_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
    points: list[PortfolioHealthTrendPoint] = []
    for row in rows:
        assessments = {k: Decimal(v) for k, v in row.assessments.items()}
        values = [assessments[d] for d in _HEALTH_DIMENSIONS if d in assessments]
        health_score = (
            sum(values, Decimal(0)) / Decimal(len(values)) if values else Decimal(0)
        )
        points.append(
            PortfolioHealthTrendPoint(
                risk_review_id=row.risk_review_id,
                created_at=row.created_at,
                health_score=health_score,
            )
        )
    points.reverse()
    return tuple(points)


def compute_review_count() -> int:
    """A direct `COUNT(*)` -- mirrors
    `capital_allocation.monitoring.compute_allocation_count`'s identical
    precedent."""
    with session_scope() as session:
        return session.execute(
            select(func.count()).select_from(RiskReviewRow)
        ).scalar_one()


def compute_outcome_distribution() -> dict[str, int]:
    """`docs/67` §9: count of rendered decisions per `outcome` -- a
    finer-grained sibling of `compute_approval_rate`/
    `compute_rejection_rate`."""
    with session_scope() as session:
        rows = session.execute(
            select(RiskDecisionRow.outcome, func.count()).group_by(
                RiskDecisionRow.outcome
            )
        ).all()
    return {row[0]: row[1] for row in rows}
