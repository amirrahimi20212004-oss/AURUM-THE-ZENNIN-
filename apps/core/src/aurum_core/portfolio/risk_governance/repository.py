"""The assembled `RiskReview`/`RiskConstraint`/`RiskViolation`/
`RiskDecision`/`RiskReviewHistory` read models (`docs/67` §4/§8).
`RiskReview` mirrors `capital_allocation.AllocationSet`'s own
"immutable row + status resolved fresh from the event log" assembly,
using `lifecycle.resolve_risk_review_status`'s own priority-ordered
resolution (not a flat monotonic index, since this milestone's own
lifecycle genuinely branches -- ADR-0051 Context) rather than a plain
`max(...)`. `RiskConstraint`/`RiskViolation`/`RiskDecision`/
`RiskReviewHistory` are plain immutable rows -- none has a lifecycle
diagram of its own.

Supersession key is `allocation_set_id` -- unlike `AllocationSet`'s own
global-singleton key, a `RiskReview` targets one specific,
individually-addressable `AllocationSet`, so the natural per-target key
from Milestone 47's own `(target_type, target_id)` precedent applies
again here, simplified to a single field since there is only one target
type. `rejected` is deliberately excluded from the "current,
supersedable" status set (ADR-0051 Context, lifecycle.py) -- a rejected
review stays rejected until archived, never silently superseded.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.risk_governance.events import list_events_for_risk_review
from aurum_core.portfolio.risk_governance.lifecycle import (
    RiskReviewStatus,
    resolve_risk_review_status,
)
from aurum_core.portfolio.risk_governance.models import (
    RiskConstraintRow,
    RiskDecisionRow,
    RiskReviewHistoryRow,
    RiskReviewRow,
    RiskViolationRow,
)

_SUPERSEDABLE_STATUSES: frozenset[str] = frozenset({"draft", "evaluated", "approved"})
"""Never `"rejected"` -- lifecycle.py's own module docstring, ADR-0051
Context: rejection is a deliberate governance judgement, not a stale
draft to be quietly swept aside."""


class DuplicateRiskReviewError(ValueError):
    """Raised when `insert_risk_review` is asked to create a
    `risk_review_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateRiskConstraintError(ValueError):
    """Raised when `insert_risk_constraint` is asked to create a
    `risk_constraint_id` that already exists."""


class DuplicateRiskViolationError(ValueError):
    """Raised when `insert_risk_violation` is asked to create a
    `risk_violation_id` that already exists."""


class DuplicateRiskDecisionError(ValueError):
    """Raised when `insert_risk_decision` is asked to create a
    `risk_decision_id` that already exists."""


class DuplicateRiskReviewHistoryError(ValueError):
    """Raised when `insert_risk_review_history` is asked to create a
    `risk_review_history_id` that already exists."""


def _components_to_decimal(raw: dict[str, Any]) -> dict[str, Decimal]:
    return {key: Decimal(value) for key, value in raw.items()}


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReview:
    risk_review_id: str
    allocation_set_id: str
    version: int
    status: RiskReviewStatus
    parameters_version: str
    overall_governance_score: Decimal
    assessments: dict[str, Decimal]
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskConstraint:
    risk_constraint_id: str
    risk_review_id: str
    constraint_type: str
    target_reference: str
    limit_value: Decimal
    observed_value: Decimal
    breached: bool
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskViolation:
    risk_violation_id: str
    risk_review_id: str
    constraint_type: str
    observed_value: Decimal
    threshold: Decimal
    severity: str
    recommendation: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskDecision:
    risk_decision_id: str
    risk_review_id: str
    outcome: str
    reasoning: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReviewHistory:
    risk_review_history_id: str
    allocation_set_id: str
    previous_risk_review_id: str
    new_risk_review_id: str
    previous_governance_score: Decimal
    new_governance_score: Decimal
    previous_outcome: str
    new_outcome: str
    new_version: int
    recorded_at: datetime


# --- RiskReview -------------------------------------------------


def insert_risk_review(
    *,
    risk_review_id: str,
    allocation_set_id: str,
    version: int,
    parameters_version: str,
    overall_governance_score: Decimal,
    assessments: dict[str, Decimal],
    created_at: datetime,
) -> None:
    if not risk_review_id.strip():
        raise ValueError("risk_review_id must be a non-empty string")
    if not allocation_set_id.strip():
        raise ValueError("allocation_set_id must be a non-empty string")
    if version < 1:
        raise ValueError(f"version must be at least 1, got {version}")
    if not parameters_version.strip():
        raise ValueError("parameters_version must be a non-empty string")
    if not (Decimal(0) <= overall_governance_score <= Decimal(1)):
        raise ValueError("overall_governance_score must be in [0, 1]")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(RiskReviewRow, risk_review_id) is not None:
            raise DuplicateRiskReviewError(
                f"risk_review_id {risk_review_id!r} already exists"
            )
        session.add(
            RiskReviewRow(
                risk_review_id=risk_review_id,
                allocation_set_id=allocation_set_id,
                version=version,
                parameters_version=parameters_version,
                overall_governance_score=overall_governance_score,
                assessments={k: str(v) for k, v in assessments.items()},
                created_at=created_at,
            )
        )


def get_risk_review_row(risk_review_id: str) -> RiskReviewRow | None:
    with session_scope() as session:
        return session.get(RiskReviewRow, risk_review_id)


def assemble_risk_review(risk_review_id: str) -> RiskReview:
    row = get_risk_review_row(risk_review_id)
    if row is None:
        raise LookupError(f"no risk review {risk_review_id!r}")
    events = list_events_for_risk_review(risk_review_id)
    fired_kinds = frozenset(event.kind for event in events)
    status = resolve_risk_review_status(fired_kinds)

    return RiskReview(
        risk_review_id=row.risk_review_id,
        allocation_set_id=row.allocation_set_id,
        version=row.version,
        status=status,
        parameters_version=row.parameters_version,
        overall_governance_score=row.overall_governance_score,
        assessments=_components_to_decimal(row.assessments),
        created_at=row.created_at,
    )


def _list_all_risk_review_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(RiskReviewRow).order_by(RiskReviewRow.created_at))
            .scalars()
            .all()
        )
        return tuple(row.risk_review_id for row in rows)


def list_all_risk_reviews() -> tuple[RiskReview, ...]:
    """Every risk review ever created, oldest first -- the shared base
    every other status/monitoring query filters or sorts from."""
    return tuple(assemble_risk_review(rid) for rid in _list_all_risk_review_ids())


def list_risk_reviews_by_status(status: RiskReviewStatus) -> tuple[RiskReview, ...]:
    return tuple(r for r in list_all_risk_reviews() if r.status == status)


def list_risk_reviews_for_allocation_set(
    allocation_set_id: str,
) -> tuple[RiskReview, ...]:
    """`docs/67` §8: "Retrieve Reviews by Allocation Set" -- every
    version ever generated for this allocation set, oldest first."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskReviewRow)
                .where(RiskReviewRow.allocation_set_id == allocation_set_id)
                .order_by(RiskReviewRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.risk_review_id for row in rows)
    return tuple(assemble_risk_review(rid) for rid in ids)


def get_latest_risk_review() -> RiskReview | None:
    """`docs/67` §8: "Retrieve Latest Review" -- the most recently
    created risk review platform-wide, regardless of allocation set or
    status. A direct, single-row query (`ORDER BY created_at DESC LIMIT
    1`) -- proactively applying the disclosed, found-and-fixed
    Milestone 47 performance lesson (`[[aurum-test-isolation-pattern]]`)
    from the start."""
    with session_scope() as session:
        row = session.execute(
            select(RiskReviewRow).order_by(RiskReviewRow.created_at.desc()).limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        risk_review_id = row.risk_review_id
    return assemble_risk_review(risk_review_id)


def get_latest_risk_review_for_allocation_set(
    allocation_set_id: str,
) -> RiskReview | None:
    """The highest-`version` risk review for one allocation set,
    regardless of status. A direct, single-row query for the identical
    reason `get_latest_risk_review` documents."""
    with session_scope() as session:
        row = session.execute(
            select(RiskReviewRow)
            .where(RiskReviewRow.allocation_set_id == allocation_set_id)
            .order_by(RiskReviewRow.version.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        risk_review_id = row.risk_review_id
    return assemble_risk_review(risk_review_id)


def get_current_risk_review_for_allocation_set(
    allocation_set_id: str, *, exclude_risk_review_id: str | None = None
) -> RiskReview | None:
    """The single supersedable (`draft`/`evaluated`/`approved` --
    deliberately never `rejected`) risk review for one allocation set,
    if any. Scans candidate ids newest-first and stops at the first
    supersedable one found -- the same proactive bounded-scan technique
    `capital_allocation.get_current_allocation_set` already established."""
    with session_scope() as session:
        candidate_ids = tuple(
            session.execute(
                select(RiskReviewRow.risk_review_id)
                .where(RiskReviewRow.allocation_set_id == allocation_set_id)
                .order_by(RiskReviewRow.version.desc())
            )
            .scalars()
            .all()
        )
    for risk_review_id in candidate_ids:
        if risk_review_id == exclude_risk_review_id:
            continue
        candidate = assemble_risk_review(risk_review_id)
        if candidate.status in _SUPERSEDABLE_STATUSES:
            return candidate
    return None


def get_risk_review_by_version(
    allocation_set_id: str, version: int
) -> RiskReview | None:
    for review in list_risk_reviews_for_allocation_set(allocation_set_id):
        if review.version == version:
            return review
    return None


# --- RiskConstraint -------------------------------------------------


def insert_risk_constraint(
    *,
    risk_constraint_id: str,
    risk_review_id: str,
    constraint_type: str,
    target_reference: str,
    limit_value: Decimal,
    observed_value: Decimal,
    breached: bool,
    created_at: datetime,
) -> None:
    if not risk_constraint_id.strip():
        raise ValueError("risk_constraint_id must be a non-empty string")
    if not constraint_type.strip():
        raise ValueError("constraint_type must be a non-empty string")
    if not target_reference.strip():
        raise ValueError("target_reference must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(RiskConstraintRow, risk_constraint_id) is not None:
            raise DuplicateRiskConstraintError(
                f"risk_constraint_id {risk_constraint_id!r} already exists"
            )
        session.add(
            RiskConstraintRow(
                risk_constraint_id=risk_constraint_id,
                risk_review_id=risk_review_id,
                constraint_type=constraint_type,
                target_reference=target_reference,
                limit_value=limit_value,
                observed_value=observed_value,
                breached=breached,
                created_at=created_at,
            )
        )


def get_risk_constraint_row(risk_constraint_id: str) -> RiskConstraintRow | None:
    with session_scope() as session:
        return session.get(RiskConstraintRow, risk_constraint_id)


def assemble_risk_constraint(risk_constraint_id: str) -> RiskConstraint:
    row = get_risk_constraint_row(risk_constraint_id)
    if row is None:
        raise LookupError(f"no risk constraint {risk_constraint_id!r}")
    return RiskConstraint(
        risk_constraint_id=row.risk_constraint_id,
        risk_review_id=row.risk_review_id,
        constraint_type=row.constraint_type,
        target_reference=row.target_reference,
        limit_value=row.limit_value,
        observed_value=row.observed_value,
        breached=row.breached,
        created_at=row.created_at,
    )


def list_constraints_for_review(risk_review_id: str) -> tuple[RiskConstraint, ...]:
    """`docs/67` §8: "Retrieve Active Constraints" -- every constraint
    checked during this review's own evaluation."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskConstraintRow)
                .where(RiskConstraintRow.risk_review_id == risk_review_id)
                .order_by(RiskConstraintRow.risk_constraint_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.risk_constraint_id for row in rows)
    return tuple(assemble_risk_constraint(cid) for cid in ids)


def _assemble_risk_reviews_tolerating_orphans(
    review_ids: tuple[str, ...],
) -> list[RiskReview]:
    """A `risk_review_id` referenced by a `RiskConstraint`/`RiskDecision`
    row with no matching `RiskReview` row is possible only via a raw
    write that bypasses `register_risk_review`'s own normal path --
    skipped rather than crashing the whole platform-wide query, mirroring
    `opportunity_ranking.ranking_pass.rank_opportunities`'s own identical
    "tolerate pre-existing out-of-band data" precedent."""
    reviews: list[RiskReview] = []
    for review_id in review_ids:
        try:
            reviews.append(assemble_risk_review(review_id))
        except LookupError:
            continue
    return reviews


def list_risk_reviews_by_constraint_type(
    constraint_type: str,
) -> tuple[RiskReview, ...]:
    """`docs/67` §8: "Retrieve Reviews by Constraint" -- every review
    that evaluated a constraint of this type, oldest first."""
    with session_scope() as session:
        review_ids = tuple(
            session.execute(
                select(RiskConstraintRow.risk_review_id)
                .where(RiskConstraintRow.constraint_type == constraint_type)
                .distinct()
            )
            .scalars()
            .all()
        )
    reviews = _assemble_risk_reviews_tolerating_orphans(review_ids)
    reviews.sort(key=lambda r: r.created_at)
    return tuple(reviews)


# --- RiskViolation -------------------------------------------------


def insert_risk_violation(
    *,
    risk_violation_id: str,
    risk_review_id: str,
    constraint_type: str,
    observed_value: Decimal,
    threshold: Decimal,
    severity: str,
    recommendation: str,
    created_at: datetime,
) -> None:
    if not risk_violation_id.strip():
        raise ValueError("risk_violation_id must be a non-empty string")
    if not constraint_type.strip():
        raise ValueError("constraint_type must be a non-empty string")
    if not severity.strip():
        raise ValueError("severity must be a non-empty string")
    if not recommendation.strip():
        raise ValueError("recommendation must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(RiskViolationRow, risk_violation_id) is not None:
            raise DuplicateRiskViolationError(
                f"risk_violation_id {risk_violation_id!r} already exists"
            )
        session.add(
            RiskViolationRow(
                risk_violation_id=risk_violation_id,
                risk_review_id=risk_review_id,
                constraint_type=constraint_type,
                observed_value=observed_value,
                threshold=threshold,
                severity=severity,
                recommendation=recommendation,
                created_at=created_at,
            )
        )


def get_risk_violation_row(risk_violation_id: str) -> RiskViolationRow | None:
    with session_scope() as session:
        return session.get(RiskViolationRow, risk_violation_id)


def assemble_risk_violation(risk_violation_id: str) -> RiskViolation:
    row = get_risk_violation_row(risk_violation_id)
    if row is None:
        raise LookupError(f"no risk violation {risk_violation_id!r}")
    return RiskViolation(
        risk_violation_id=row.risk_violation_id,
        risk_review_id=row.risk_review_id,
        constraint_type=row.constraint_type,
        observed_value=row.observed_value,
        threshold=row.threshold,
        severity=row.severity,
        recommendation=row.recommendation,
        created_at=row.created_at,
    )


def list_violations_for_review(risk_review_id: str) -> tuple[RiskViolation, ...]:
    """`docs/67` §8: "Retrieve Violations"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskViolationRow)
                .where(RiskViolationRow.risk_review_id == risk_review_id)
                .order_by(RiskViolationRow.risk_violation_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.risk_violation_id for row in rows)
    return tuple(assemble_risk_violation(vid) for vid in ids)


# --- RiskDecision -------------------------------------------------


def insert_risk_decision(
    *,
    risk_decision_id: str,
    risk_review_id: str,
    outcome: str,
    reasoning: str,
    created_at: datetime,
) -> None:
    if not risk_decision_id.strip():
        raise ValueError("risk_decision_id must be a non-empty string")
    if not outcome.strip():
        raise ValueError("outcome must be a non-empty string")
    if not reasoning.strip():
        raise ValueError("reasoning must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(RiskDecisionRow, risk_decision_id) is not None:
            raise DuplicateRiskDecisionError(
                f"risk_decision_id {risk_decision_id!r} already exists"
            )
        session.add(
            RiskDecisionRow(
                risk_decision_id=risk_decision_id,
                risk_review_id=risk_review_id,
                outcome=outcome,
                reasoning=reasoning,
                created_at=created_at,
            )
        )


def get_risk_decision_row(risk_decision_id: str) -> RiskDecisionRow | None:
    with session_scope() as session:
        return session.get(RiskDecisionRow, risk_decision_id)


def assemble_risk_decision(risk_decision_id: str) -> RiskDecision:
    row = get_risk_decision_row(risk_decision_id)
    if row is None:
        raise LookupError(f"no risk decision {risk_decision_id!r}")
    return RiskDecision(
        risk_decision_id=row.risk_decision_id,
        risk_review_id=row.risk_review_id,
        outcome=row.outcome,
        reasoning=row.reasoning,
        created_at=row.created_at,
    )


def get_decision_for_review(risk_review_id: str) -> RiskDecision | None:
    with session_scope() as session:
        row = session.execute(
            select(RiskDecisionRow).where(
                RiskDecisionRow.risk_review_id == risk_review_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        risk_decision_id = row.risk_decision_id
    return assemble_risk_decision(risk_decision_id)


def list_risk_reviews_by_outcome(outcome: str) -> tuple[RiskReview, ...]:
    with session_scope() as session:
        review_ids = tuple(
            session.execute(
                select(RiskDecisionRow.risk_review_id).where(
                    RiskDecisionRow.outcome == outcome
                )
            )
            .scalars()
            .all()
        )
    reviews = _assemble_risk_reviews_tolerating_orphans(review_ids)
    reviews.sort(key=lambda r: r.created_at)
    return tuple(reviews)


def list_approved_risk_reviews() -> tuple[RiskReview, ...]:
    """`docs/67` §8: "Retrieve Approved Reviews" -- both `"approved"`
    and `"approved_with_warnings"` outcomes, since both are governance
    approvals, differing only in whether warnings were attached."""
    with session_scope() as session:
        review_ids = tuple(
            session.execute(
                select(RiskDecisionRow.risk_review_id).where(
                    RiskDecisionRow.outcome.in_(("approved", "approved_with_warnings"))
                )
            )
            .scalars()
            .all()
        )
    reviews = _assemble_risk_reviews_tolerating_orphans(review_ids)
    reviews.sort(key=lambda r: r.created_at)
    return tuple(reviews)


def list_rejected_risk_reviews() -> tuple[RiskReview, ...]:
    """`docs/67` §8: "Retrieve Rejected Reviews"."""
    return list_risk_reviews_by_outcome("rejected")


# --- RiskReviewHistory -------------------------------------------------


def insert_risk_review_history(
    *,
    risk_review_history_id: str,
    allocation_set_id: str,
    previous_risk_review_id: str,
    new_risk_review_id: str,
    previous_governance_score: Decimal,
    new_governance_score: Decimal,
    previous_outcome: str,
    new_outcome: str,
    new_version: int,
    recorded_at: datetime,
) -> None:
    if not risk_review_history_id.strip():
        raise ValueError("risk_review_history_id must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if session.get(RiskReviewHistoryRow, risk_review_history_id) is not None:
            raise DuplicateRiskReviewHistoryError(
                f"risk_review_history_id {risk_review_history_id!r} already exists"
            )
        session.add(
            RiskReviewHistoryRow(
                risk_review_history_id=risk_review_history_id,
                allocation_set_id=allocation_set_id,
                previous_risk_review_id=previous_risk_review_id,
                new_risk_review_id=new_risk_review_id,
                previous_governance_score=previous_governance_score,
                new_governance_score=new_governance_score,
                previous_outcome=previous_outcome,
                new_outcome=new_outcome,
                new_version=new_version,
                recorded_at=recorded_at,
            )
        )


def get_risk_review_history_row(
    risk_review_history_id: str,
) -> RiskReviewHistoryRow | None:
    with session_scope() as session:
        return session.get(RiskReviewHistoryRow, risk_review_history_id)


def assemble_risk_review_history(risk_review_history_id: str) -> RiskReviewHistory:
    row = get_risk_review_history_row(risk_review_history_id)
    if row is None:
        raise LookupError(f"no risk review history {risk_review_history_id!r}")
    return RiskReviewHistory(
        risk_review_history_id=row.risk_review_history_id,
        allocation_set_id=row.allocation_set_id,
        previous_risk_review_id=row.previous_risk_review_id,
        new_risk_review_id=row.new_risk_review_id,
        previous_governance_score=row.previous_governance_score,
        new_governance_score=row.new_governance_score,
        previous_outcome=row.previous_outcome,
        new_outcome=row.new_outcome,
        new_version=row.new_version,
        recorded_at=row.recorded_at,
    )


def list_risk_review_history_for_allocation_set(
    allocation_set_id: str,
) -> tuple[RiskReviewHistory, ...]:
    """`docs/67` §8: "Retrieve Review History" -- the denormalized
    governance-score/outcome delta log for one allocation set,
    chronological."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RiskReviewHistoryRow)
                .where(RiskReviewHistoryRow.allocation_set_id == allocation_set_id)
                .order_by(RiskReviewHistoryRow.new_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.risk_review_history_id for row in rows)
    return tuple(assemble_risk_review_history(hid) for hid in ids)


__all__ = [
    "DuplicateRiskConstraintError",
    "DuplicateRiskDecisionError",
    "DuplicateRiskReviewError",
    "DuplicateRiskReviewHistoryError",
    "DuplicateRiskViolationError",
    "RiskConstraint",
    "RiskDecision",
    "RiskReview",
    "RiskReviewHistory",
    "RiskViolation",
    "assemble_risk_constraint",
    "assemble_risk_decision",
    "assemble_risk_review",
    "assemble_risk_review_history",
    "assemble_risk_violation",
    "get_current_risk_review_for_allocation_set",
    "get_decision_for_review",
    "get_latest_risk_review",
    "get_latest_risk_review_for_allocation_set",
    "get_risk_constraint_row",
    "get_risk_decision_row",
    "get_risk_review_by_version",
    "get_risk_review_history_row",
    "get_risk_review_row",
    "get_risk_violation_row",
    "insert_risk_constraint",
    "insert_risk_decision",
    "insert_risk_review",
    "insert_risk_review_history",
    "insert_risk_violation",
    "list_all_risk_reviews",
    "list_approved_risk_reviews",
    "list_constraints_for_review",
    "list_rejected_risk_reviews",
    "list_risk_review_history_for_allocation_set",
    "list_risk_reviews_by_constraint_type",
    "list_risk_reviews_by_outcome",
    "list_risk_reviews_by_status",
    "list_risk_reviews_for_allocation_set",
    "list_violations_for_review",
]
