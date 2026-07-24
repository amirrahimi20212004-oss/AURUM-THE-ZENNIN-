"""The assembled `Decision`/`DecisionReason`/`DecisionSnapshot`/
`DecisionHistory`/`DecisionAudit` read models (`docs/68` §4/§9).
`Decision` mirrors `risk_governance.RiskReview`'s own "immutable row +
status resolved fresh from the event log" assembly, using
`lifecycle.resolve_decision_status`'s own priority-ordered resolution
(not a flat monotonic index, since this module's own lifecycle also
genuinely branches -- ADR-0052 Context) rather than a plain `max(...)`.
`DecisionReason`/`DecisionSnapshot`/`DecisionHistory`/`DecisionAudit`
are plain immutable rows -- none has a lifecycle diagram of its own.

Supersession key is `allocation_set_id` -- mirrors `risk_governance
.RiskReview`'s identical per-target key precedent, since a `Decision`
targets one specific, individually-addressable `AllocationSet`.
`rejected` is deliberately excluded from the "current, supersedable"
status set (ADR-0052 Context, lifecycle.py) -- a rejected decision
stays rejected until archived, never silently superseded.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.decision_authorization.events import (
    list_events_for_decision,
)
from aurum_core.portfolio.decision_authorization.lifecycle import (
    DecisionStatus,
    resolve_decision_status,
)
from aurum_core.portfolio.decision_authorization.models import (
    DecisionAuditRow,
    DecisionHistoryRow,
    DecisionReasonRow,
    DecisionRow,
    DecisionSnapshotRow,
)

_SUPERSEDABLE_STATUSES: frozenset[str] = frozenset(
    {"draft", "evaluated", "approved", "published"}
)
"""Never `"rejected"` -- lifecycle.py's own module docstring, ADR-0052
Context: rejection is a deliberate governance judgement, not a stale
draft to be quietly swept aside."""


class DuplicateDecisionError(ValueError):
    """Raised when `insert_decision` is asked to create a `decision_id`
    that already exists -- a fact, never silently overwritten (docs/02
    P-06)."""


class DuplicateDecisionReasonError(ValueError):
    """Raised when `insert_decision_reason` is asked to create a
    `decision_reason_id` that already exists."""


class DuplicateDecisionSnapshotError(ValueError):
    """Raised when `insert_decision_snapshot` is asked to create a
    `decision_snapshot_id` that already exists."""


class DuplicateDecisionHistoryError(ValueError):
    """Raised when `insert_decision_history` is asked to create a
    `decision_history_id` that already exists."""


class DuplicateDecisionAuditError(ValueError):
    """Raised when `insert_decision_audit` is asked to create a
    `decision_audit_id` that already exists."""


def _components_to_decimal(raw: dict[str, Any]) -> dict[str, Decimal]:
    return {key: Decimal(value) for key, value in raw.items()}


@dataclass(frozen=True, slots=True, kw_only=True)
class Decision:
    decision_id: str
    allocation_set_id: str
    risk_review_id: str
    version: int
    status: DecisionStatus
    parameters_version: str
    overall_decision_score: Decimal
    assessments: dict[str, Decimal]
    outcome: str
    reasoning: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionReason:
    decision_reason_id: str
    decision_id: str
    reason_type: str
    value: Decimal
    narrative: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionSnapshot:
    decision_snapshot_id: str
    decision_id: str
    summary: str
    supporting_evidence: dict[str, Decimal]
    allocation_summary: str
    risk_summary: str
    decision_reasoning: str
    publication_status: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionHistory:
    decision_history_id: str
    allocation_set_id: str
    previous_decision_id: str
    new_decision_id: str
    previous_score: Decimal
    new_score: Decimal
    previous_outcome: str
    new_outcome: str
    new_version: int
    recorded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionAudit:
    decision_audit_id: str
    decision_id: str
    allocation_set_id: str
    allocation_set_version: int
    risk_review_id: str
    risk_review_version: int
    opportunity_ranking_count: int
    recorded_at: datetime


# --- Decision -------------------------------------------------


def insert_decision(
    *,
    decision_id: str,
    allocation_set_id: str,
    risk_review_id: str,
    version: int,
    parameters_version: str,
    overall_decision_score: Decimal,
    assessments: dict[str, Decimal],
    outcome: str,
    reasoning: str,
    created_at: datetime,
) -> None:
    if not decision_id.strip():
        raise ValueError("decision_id must be a non-empty string")
    if not allocation_set_id.strip():
        raise ValueError("allocation_set_id must be a non-empty string")
    if not risk_review_id.strip():
        raise ValueError("risk_review_id must be a non-empty string")
    if version < 1:
        raise ValueError(f"version must be at least 1, got {version}")
    if not parameters_version.strip():
        raise ValueError("parameters_version must be a non-empty string")
    if not (Decimal(0) <= overall_decision_score <= Decimal(1)):
        raise ValueError("overall_decision_score must be in [0, 1]")
    if not outcome.strip():
        raise ValueError("outcome must be a non-empty string")
    if not reasoning.strip():
        raise ValueError("reasoning must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(DecisionRow, decision_id) is not None:
            raise DuplicateDecisionError(f"decision_id {decision_id!r} already exists")
        session.add(
            DecisionRow(
                decision_id=decision_id,
                allocation_set_id=allocation_set_id,
                risk_review_id=risk_review_id,
                version=version,
                parameters_version=parameters_version,
                overall_decision_score=overall_decision_score,
                assessments={k: str(v) for k, v in assessments.items()},
                outcome=outcome,
                reasoning=reasoning,
                created_at=created_at,
            )
        )


def get_decision_row(decision_id: str) -> DecisionRow | None:
    with session_scope() as session:
        return session.get(DecisionRow, decision_id)


def assemble_decision(decision_id: str) -> Decision:
    row = get_decision_row(decision_id)
    if row is None:
        raise LookupError(f"no decision {decision_id!r}")
    events = list_events_for_decision(decision_id)
    fired_kinds = frozenset(event.kind for event in events)
    status = resolve_decision_status(fired_kinds)

    return Decision(
        decision_id=row.decision_id,
        allocation_set_id=row.allocation_set_id,
        risk_review_id=row.risk_review_id,
        version=row.version,
        status=status,
        parameters_version=row.parameters_version,
        overall_decision_score=row.overall_decision_score,
        assessments=_components_to_decimal(row.assessments),
        outcome=row.outcome,
        reasoning=row.reasoning,
        created_at=row.created_at,
    )


def _list_all_decision_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(DecisionRow).order_by(DecisionRow.created_at))
            .scalars()
            .all()
        )
        return tuple(row.decision_id for row in rows)


def list_all_decisions() -> tuple[Decision, ...]:
    """Every decision ever created, oldest first -- the shared base
    every other status/monitoring query filters or sorts from."""
    return tuple(assemble_decision(did) for did in _list_all_decision_ids())


def list_decisions_by_status(status: DecisionStatus) -> tuple[Decision, ...]:
    return tuple(d for d in list_all_decisions() if d.status == status)


def list_decisions_for_allocation_set(allocation_set_id: str) -> tuple[Decision, ...]:
    """`docs/68` §9: "Retrieve Decisions by Allocation Set" -- every
    version ever generated for this allocation set, oldest first."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionRow)
                .where(DecisionRow.allocation_set_id == allocation_set_id)
                .order_by(DecisionRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.decision_id for row in rows)
    return tuple(assemble_decision(did) for did in ids)


def get_latest_decision() -> Decision | None:
    """`docs/68` §9: "Retrieve Latest Decision" -- the most recently
    created decision platform-wide, regardless of allocation set or
    status. A direct, single-row query (`ORDER BY created_at DESC LIMIT
    1`) -- proactively applying the disclosed, found-and-fixed
    Milestone 47 performance lesson (`[[aurum-test-isolation-pattern]]`)
    from the start."""
    with session_scope() as session:
        row = session.execute(
            select(DecisionRow).order_by(DecisionRow.created_at.desc()).limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        decision_id = row.decision_id
    return assemble_decision(decision_id)


def get_latest_decision_for_allocation_set(allocation_set_id: str) -> Decision | None:
    """The highest-`version` decision for one allocation set, regardless
    of status. A direct, single-row query for the identical reason
    `get_latest_decision` documents."""
    with session_scope() as session:
        row = session.execute(
            select(DecisionRow)
            .where(DecisionRow.allocation_set_id == allocation_set_id)
            .order_by(DecisionRow.version.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        decision_id = row.decision_id
    return assemble_decision(decision_id)


def get_current_decision_for_allocation_set(
    allocation_set_id: str, *, exclude_decision_id: str | None = None
) -> Decision | None:
    """The single supersedable (`draft`/`evaluated`/`approved`/
    `published` -- deliberately never `rejected`) decision for one
    allocation set, if any. Scans candidate ids newest-first and stops
    at the first supersedable one found -- the same proactive
    bounded-scan technique `risk_governance
    .get_current_risk_review_for_allocation_set` already established."""
    with session_scope() as session:
        candidate_ids = tuple(
            session.execute(
                select(DecisionRow.decision_id)
                .where(DecisionRow.allocation_set_id == allocation_set_id)
                .order_by(DecisionRow.version.desc())
            )
            .scalars()
            .all()
        )
    for decision_id in candidate_ids:
        if decision_id == exclude_decision_id:
            continue
        candidate = assemble_decision(decision_id)
        if candidate.status in _SUPERSEDABLE_STATUSES:
            return candidate
    return None


def get_decision_by_version(allocation_set_id: str, version: int) -> Decision | None:
    for decision in list_decisions_for_allocation_set(allocation_set_id):
        if decision.version == version:
            return decision
    return None


def list_decisions_by_outcome(outcome: str) -> tuple[Decision, ...]:
    """`docs/68` §9: "Retrieve Decisions by Outcome"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionRow)
                .where(DecisionRow.outcome == outcome)
                .order_by(DecisionRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.decision_id for row in rows)
    return tuple(assemble_decision(did) for did in ids)


def list_published_decisions() -> tuple[Decision, ...]:
    """`docs/68` §9: "Retrieve Published Decisions" -- status
    `"published"` specifically, not merely outcome `"approved"` (a
    Decision can be approved without yet being published)."""
    return list_decisions_by_status("published")


def list_rejected_decisions() -> tuple[Decision, ...]:
    """`docs/68` §9: "Retrieve Rejected Decisions"."""
    return list_decisions_by_outcome("rejected")


# --- DecisionReason -------------------------------------------------


def insert_decision_reason(
    *,
    decision_reason_id: str,
    decision_id: str,
    reason_type: str,
    value: Decimal,
    narrative: str,
    created_at: datetime,
) -> None:
    if not decision_reason_id.strip():
        raise ValueError("decision_reason_id must be a non-empty string")
    if not reason_type.strip():
        raise ValueError("reason_type must be a non-empty string")
    if not narrative.strip():
        raise ValueError("narrative must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(DecisionReasonRow, decision_reason_id) is not None:
            raise DuplicateDecisionReasonError(
                f"decision_reason_id {decision_reason_id!r} already exists"
            )
        session.add(
            DecisionReasonRow(
                decision_reason_id=decision_reason_id,
                decision_id=decision_id,
                reason_type=reason_type,
                value=value,
                narrative=narrative,
                created_at=created_at,
            )
        )


def get_decision_reason_row(decision_reason_id: str) -> DecisionReasonRow | None:
    with session_scope() as session:
        return session.get(DecisionReasonRow, decision_reason_id)


def assemble_decision_reason(decision_reason_id: str) -> DecisionReason:
    row = get_decision_reason_row(decision_reason_id)
    if row is None:
        raise LookupError(f"no decision reason {decision_reason_id!r}")
    return DecisionReason(
        decision_reason_id=row.decision_reason_id,
        decision_id=row.decision_id,
        reason_type=row.reason_type,
        value=row.value,
        narrative=row.narrative,
        created_at=row.created_at,
    )


def list_reasons_for_decision(decision_id: str) -> tuple[DecisionReason, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionReasonRow)
                .where(DecisionReasonRow.decision_id == decision_id)
                .order_by(DecisionReasonRow.decision_reason_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.decision_reason_id for row in rows)
    return tuple(assemble_decision_reason(rid) for rid in ids)


# --- DecisionSnapshot -------------------------------------------------


def insert_decision_snapshot(
    *,
    decision_snapshot_id: str,
    decision_id: str,
    summary: str,
    supporting_evidence: dict[str, Decimal],
    allocation_summary: str,
    risk_summary: str,
    decision_reasoning: str,
    publication_status: str,
    created_at: datetime,
) -> None:
    if not decision_snapshot_id.strip():
        raise ValueError("decision_snapshot_id must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(DecisionSnapshotRow, decision_snapshot_id) is not None:
            raise DuplicateDecisionSnapshotError(
                f"decision_snapshot_id {decision_snapshot_id!r} already exists"
            )
        session.add(
            DecisionSnapshotRow(
                decision_snapshot_id=decision_snapshot_id,
                decision_id=decision_id,
                summary=summary,
                supporting_evidence={k: str(v) for k, v in supporting_evidence.items()},
                allocation_summary=allocation_summary,
                risk_summary=risk_summary,
                decision_reasoning=decision_reasoning,
                publication_status=publication_status,
                created_at=created_at,
            )
        )


def get_decision_snapshot_row(
    decision_snapshot_id: str,
) -> DecisionSnapshotRow | None:
    with session_scope() as session:
        return session.get(DecisionSnapshotRow, decision_snapshot_id)


def assemble_decision_snapshot(decision_snapshot_id: str) -> DecisionSnapshot:
    row = get_decision_snapshot_row(decision_snapshot_id)
    if row is None:
        raise LookupError(f"no decision snapshot {decision_snapshot_id!r}")
    return DecisionSnapshot(
        decision_snapshot_id=row.decision_snapshot_id,
        decision_id=row.decision_id,
        summary=row.summary,
        supporting_evidence=_components_to_decimal(row.supporting_evidence),
        allocation_summary=row.allocation_summary,
        risk_summary=row.risk_summary,
        decision_reasoning=row.decision_reasoning,
        publication_status=row.publication_status,
        created_at=row.created_at,
    )


def get_snapshot_for_decision(decision_id: str) -> DecisionSnapshot | None:
    with session_scope() as session:
        row = session.execute(
            select(DecisionSnapshotRow).where(
                DecisionSnapshotRow.decision_id == decision_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        decision_snapshot_id = row.decision_snapshot_id
    return assemble_decision_snapshot(decision_snapshot_id)


# --- DecisionHistory -------------------------------------------------


def insert_decision_history(
    *,
    decision_history_id: str,
    allocation_set_id: str,
    previous_decision_id: str,
    new_decision_id: str,
    previous_score: Decimal,
    new_score: Decimal,
    previous_outcome: str,
    new_outcome: str,
    new_version: int,
    recorded_at: datetime,
) -> None:
    if not decision_history_id.strip():
        raise ValueError("decision_history_id must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if session.get(DecisionHistoryRow, decision_history_id) is not None:
            raise DuplicateDecisionHistoryError(
                f"decision_history_id {decision_history_id!r} already exists"
            )
        session.add(
            DecisionHistoryRow(
                decision_history_id=decision_history_id,
                allocation_set_id=allocation_set_id,
                previous_decision_id=previous_decision_id,
                new_decision_id=new_decision_id,
                previous_score=previous_score,
                new_score=new_score,
                previous_outcome=previous_outcome,
                new_outcome=new_outcome,
                new_version=new_version,
                recorded_at=recorded_at,
            )
        )


def get_decision_history_row(decision_history_id: str) -> DecisionHistoryRow | None:
    with session_scope() as session:
        return session.get(DecisionHistoryRow, decision_history_id)


def assemble_decision_history(decision_history_id: str) -> DecisionHistory:
    row = get_decision_history_row(decision_history_id)
    if row is None:
        raise LookupError(f"no decision history {decision_history_id!r}")
    return DecisionHistory(
        decision_history_id=row.decision_history_id,
        allocation_set_id=row.allocation_set_id,
        previous_decision_id=row.previous_decision_id,
        new_decision_id=row.new_decision_id,
        previous_score=row.previous_score,
        new_score=row.new_score,
        previous_outcome=row.previous_outcome,
        new_outcome=row.new_outcome,
        new_version=row.new_version,
        recorded_at=row.recorded_at,
    )


def list_decision_history_for_allocation_set(
    allocation_set_id: str,
) -> tuple[DecisionHistory, ...]:
    """`docs/68` §9: "Retrieve Decision History" -- the denormalized
    score/outcome delta log for one allocation set, chronological."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionHistoryRow)
                .where(DecisionHistoryRow.allocation_set_id == allocation_set_id)
                .order_by(DecisionHistoryRow.new_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.decision_history_id for row in rows)
    return tuple(assemble_decision_history(hid) for hid in ids)


# --- DecisionAudit -------------------------------------------------


def insert_decision_audit(
    *,
    decision_audit_id: str,
    decision_id: str,
    allocation_set_id: str,
    allocation_set_version: int,
    risk_review_id: str,
    risk_review_version: int,
    opportunity_ranking_count: int,
    recorded_at: datetime,
) -> None:
    if not decision_audit_id.strip():
        raise ValueError("decision_audit_id must be a non-empty string")
    if opportunity_ranking_count < 0:
        raise ValueError("opportunity_ranking_count must be non-negative")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if session.get(DecisionAuditRow, decision_audit_id) is not None:
            raise DuplicateDecisionAuditError(
                f"decision_audit_id {decision_audit_id!r} already exists"
            )
        session.add(
            DecisionAuditRow(
                decision_audit_id=decision_audit_id,
                decision_id=decision_id,
                allocation_set_id=allocation_set_id,
                allocation_set_version=allocation_set_version,
                risk_review_id=risk_review_id,
                risk_review_version=risk_review_version,
                opportunity_ranking_count=opportunity_ranking_count,
                recorded_at=recorded_at,
            )
        )


def get_decision_audit_row(decision_audit_id: str) -> DecisionAuditRow | None:
    with session_scope() as session:
        return session.get(DecisionAuditRow, decision_audit_id)


def assemble_decision_audit(decision_audit_id: str) -> DecisionAudit:
    row = get_decision_audit_row(decision_audit_id)
    if row is None:
        raise LookupError(f"no decision audit {decision_audit_id!r}")
    return DecisionAudit(
        decision_audit_id=row.decision_audit_id,
        decision_id=row.decision_id,
        allocation_set_id=row.allocation_set_id,
        allocation_set_version=row.allocation_set_version,
        risk_review_id=row.risk_review_id,
        risk_review_version=row.risk_review_version,
        opportunity_ranking_count=row.opportunity_ranking_count,
        recorded_at=row.recorded_at,
    )


def get_audit_for_decision(decision_id: str) -> DecisionAudit | None:
    """`docs/68` §9: "Retrieve Decision Audit"."""
    with session_scope() as session:
        row = session.execute(
            select(DecisionAuditRow).where(DecisionAuditRow.decision_id == decision_id)
        ).scalar_one_or_none()
        if row is None:
            return None
        decision_audit_id = row.decision_audit_id
    return assemble_decision_audit(decision_audit_id)


__all__ = [
    "Decision",
    "DecisionAudit",
    "DecisionHistory",
    "DecisionReason",
    "DecisionSnapshot",
    "DuplicateDecisionAuditError",
    "DuplicateDecisionError",
    "DuplicateDecisionHistoryError",
    "DuplicateDecisionReasonError",
    "DuplicateDecisionSnapshotError",
    "assemble_decision",
    "assemble_decision_audit",
    "assemble_decision_history",
    "assemble_decision_reason",
    "assemble_decision_snapshot",
    "get_audit_for_decision",
    "get_current_decision_for_allocation_set",
    "get_decision_audit_row",
    "get_decision_by_version",
    "get_decision_history_row",
    "get_decision_reason_row",
    "get_decision_row",
    "get_decision_snapshot_row",
    "get_latest_decision",
    "get_latest_decision_for_allocation_set",
    "get_snapshot_for_decision",
    "insert_decision",
    "insert_decision_audit",
    "insert_decision_history",
    "insert_decision_reason",
    "insert_decision_snapshot",
    "list_all_decisions",
    "list_decision_history_for_allocation_set",
    "list_decisions_by_outcome",
    "list_decisions_by_status",
    "list_decisions_for_allocation_set",
    "list_published_decisions",
    "list_reasons_for_decision",
    "list_rejected_decisions",
]
