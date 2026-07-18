"""The assembled `Decision`/`DecisionEvidence`/`DecisionRecommendation`
read models (`docs/56` §4/§7). `Decision` mirrors every prior primary
aggregate's "immutable row + fields resolved fresh from the event log"
assembly, including the cross-entity dual-role derivation (ADR-0040
Context): `GENERATED` advances `evaluating` -> `recommended` on a
decision's first recommendation. `DecisionEvidence` has a fixed,
single-value status (`"attached"`, never transitioning this milestone
-- mirrors `market_universe.Market`'s precedent).
`DecisionRecommendation` extends `research_orchestrator.WorkflowStep`/
`portfolio_intelligence.PortfolioPosition`/`.PortfolioRecommendation`'s
"secondary entity derives status from the parent's shared event log"
pattern, additionally reading the parent's own `ARCHIVED` event as an
unconditional sweep, regardless of the recommendation's own prior
status (ADR-0040 Context/Consequences item 4).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.decision_engine.db import session_scope
from aurum_core.decision_engine.events import list_events_for_decision
from aurum_core.decision_engine.lifecycle import (
    DecisionStatus,
    EvidenceStatus,
    RecommendationStatus,
)
from aurum_core.decision_engine.models import (
    DecisionEvidenceRow,
    DecisionRecommendationRow,
    DecisionRow,
)


class DuplicateDecisionError(ValueError):
    """Raised when `insert_decision` is asked to create a
    `decision_id` that already exists -- a decision is a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateEvidenceError(ValueError):
    """Raised when `insert_evidence` is asked to create an
    `evidence_id` that already exists."""


class DuplicateRecommendationError(ValueError):
    """Raised when `insert_recommendation` is asked to create a
    `recommendation_id` that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Decision:
    decision_id: str
    decision_name: str
    decision_type: str
    priority: int
    overall_confidence: Decimal
    evidence_grade: str
    status: DecisionStatus
    notes: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionEvidence:
    evidence_id: str
    decision_id: str
    source_module: str
    source_reference: str
    evidence_type: str
    weight: Decimal
    status: EvidenceStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionRecommendation:
    recommendation_id: str
    decision_id: str
    portfolio_id: str | None
    alpha_candidate_id: str | None
    strategy_id: str | None
    recommendation: str
    suggested_allocation: Decimal
    status: RecommendationStatus
    notes: str | None
    created_at: datetime


def insert_decision(
    *,
    decision_id: str,
    decision_name: str,
    decision_type: str,
    priority: int,
    overall_confidence: Decimal,
    evidence_grade: str,
    created_at: datetime,
    notes: str | None = None,
) -> None:
    if not decision_id.strip():
        raise ValueError("decision_id must be a non-empty string")
    if not decision_name.strip():
        raise ValueError("decision_name must be a non-empty string")
    if not decision_type.strip():
        raise ValueError("decision_type must be a non-empty string")
    if not evidence_grade.strip():
        raise ValueError("evidence_grade must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(DecisionRow, decision_id) is not None:
            raise DuplicateDecisionError(f"decision_id {decision_id!r} already exists")
        session.add(
            DecisionRow(
                decision_id=decision_id,
                decision_name=decision_name,
                decision_type=decision_type,
                priority=priority,
                overall_confidence=overall_confidence,
                evidence_grade=evidence_grade,
                notes=notes,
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

    status: DecisionStatus = "created"
    for event in events:
        if event.kind == "EVALUATION_STARTED":
            status = "evaluating"
        elif event.kind == "GENERATED":
            if status == "evaluating":
                status = "recommended"
        elif event.kind == "APPROVED":
            status = "approved"
        elif event.kind == "REJECTED":
            status = "rejected"
        elif event.kind == "ARCHIVED":
            status = "archived"

    return Decision(
        decision_id=row.decision_id,
        decision_name=row.decision_name,
        decision_type=row.decision_type,
        priority=row.priority,
        overall_confidence=row.overall_confidence,
        evidence_grade=row.evidence_grade,
        status=status,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_decisions(
    *,
    status: DecisionStatus | None = None,
    decision_type: str | None = None,
    priority: int | None = None,
) -> tuple[Decision, ...]:
    """Generic filter query the named monitoring queries (`docs/56` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(DecisionRow)
        if decision_type is not None:
            query = query.where(DecisionRow.decision_type == decision_type)
        if priority is not None:
            query = query.where(DecisionRow.priority == priority)
        query = query.order_by(DecisionRow.created_at)
        rows = session.execute(query).scalars().all()
        decision_ids = tuple(row.decision_id for row in rows)

    decisions = tuple(assemble_decision(decision_id) for decision_id in decision_ids)
    if status is not None:
        decisions = tuple(d for d in decisions if d.status == status)
    return decisions


def list_decisions_by_status(status: DecisionStatus) -> tuple[Decision, ...]:
    return list_decisions(status=status)


def list_decisions_by_priority(priority: int) -> tuple[Decision, ...]:
    return list_decisions(priority=priority)


def list_active_decisions() -> tuple[Decision, ...]:
    """`docs/56` §7: every decision not yet archived -- "active" has no
    single literal status match among the six, resolved as every
    decision in `created`/`evaluating`/`recommended`/`approved`/
    `rejected` (ADR-0040 Context)."""
    return tuple(d for d in list_decisions() if d.status != "archived")


def list_approved_decisions() -> tuple[Decision, ...]:
    return list_decisions_by_status("approved")


def list_rejected_decisions() -> tuple[Decision, ...]:
    return list_decisions_by_status("rejected")


def list_archived_decisions() -> tuple[Decision, ...]:
    return list_decisions_by_status("archived")


def insert_evidence(
    *,
    evidence_id: str,
    decision_id: str,
    source_module: str,
    source_reference: str,
    evidence_type: str,
    weight: Decimal,
    created_at: datetime,
) -> None:
    if not evidence_id.strip():
        raise ValueError("evidence_id must be a non-empty string")
    if not source_module.strip():
        raise ValueError("source_module must be a non-empty string")
    if not source_reference.strip():
        raise ValueError("source_reference must be a non-empty string")
    if not evidence_type.strip():
        raise ValueError("evidence_type must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(DecisionEvidenceRow, evidence_id) is not None:
            raise DuplicateEvidenceError(f"evidence_id {evidence_id!r} already exists")
        session.add(
            DecisionEvidenceRow(
                evidence_id=evidence_id,
                decision_id=decision_id,
                source_module=source_module,
                source_reference=source_reference,
                evidence_type=evidence_type,
                weight=weight,
                created_at=created_at,
            )
        )


def get_evidence_row(evidence_id: str) -> DecisionEvidenceRow | None:
    with session_scope() as session:
        return session.get(DecisionEvidenceRow, evidence_id)


def assemble_evidence(evidence_id: str) -> DecisionEvidence:
    row = get_evidence_row(evidence_id)
    if row is None:
        raise LookupError(f"no evidence {evidence_id!r}")
    return DecisionEvidence(
        evidence_id=row.evidence_id,
        decision_id=row.decision_id,
        source_module=row.source_module,
        source_reference=row.source_reference,
        evidence_type=row.evidence_type,
        weight=row.weight,
        status="attached",
        created_at=row.created_at,
    )


def list_evidence_by_decision(decision_id: str) -> tuple[DecisionEvidence, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionEvidenceRow)
                .where(DecisionEvidenceRow.decision_id == decision_id)
                .order_by(DecisionEvidenceRow.created_at)
            )
            .scalars()
            .all()
        )
        evidence_ids = tuple(row.evidence_id for row in rows)
    return tuple(assemble_evidence(evidence_id) for evidence_id in evidence_ids)


def list_evidence_by_source_module(source_module: str) -> tuple[DecisionEvidence, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionEvidenceRow).where(
                    DecisionEvidenceRow.source_module == source_module
                )
            )
            .scalars()
            .all()
        )
        evidence_ids = tuple(row.evidence_id for row in rows)
    return tuple(assemble_evidence(evidence_id) for evidence_id in evidence_ids)


def insert_recommendation(
    *,
    recommendation_id: str,
    decision_id: str,
    recommendation: str,
    suggested_allocation: Decimal,
    created_at: datetime,
    portfolio_id: str | None = None,
    alpha_candidate_id: str | None = None,
    strategy_id: str | None = None,
    notes: str | None = None,
) -> None:
    if not recommendation_id.strip():
        raise ValueError("recommendation_id must be a non-empty string")
    if not recommendation.strip():
        raise ValueError("recommendation must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(DecisionRecommendationRow, recommendation_id) is not None:
            raise DuplicateRecommendationError(
                f"recommendation_id {recommendation_id!r} already exists"
            )
        session.add(
            DecisionRecommendationRow(
                recommendation_id=recommendation_id,
                decision_id=decision_id,
                portfolio_id=portfolio_id,
                alpha_candidate_id=alpha_candidate_id,
                strategy_id=strategy_id,
                recommendation=recommendation,
                suggested_allocation=suggested_allocation,
                notes=notes,
                created_at=created_at,
            )
        )


def get_recommendation_row(recommendation_id: str) -> DecisionRecommendationRow | None:
    with session_scope() as session:
        return session.get(DecisionRecommendationRow, recommendation_id)


def assemble_recommendation(recommendation_id: str) -> DecisionRecommendation:
    row = get_recommendation_row(recommendation_id)
    if row is None:
        raise LookupError(f"no recommendation {recommendation_id!r}")
    events = list_events_for_decision(row.decision_id)

    status: RecommendationStatus = "generated"
    for event in events:
        if event.kind == "REVIEWED" and event.payload.get("recommendation_id") == (
            recommendation_id
        ):
            status = "reviewed"
        if event.kind == "ACCEPTED" and event.payload.get("recommendation_id") == (
            recommendation_id
        ):
            status = "accepted"
        if event.kind == "DECLINED" and event.payload.get("recommendation_id") == (
            recommendation_id
        ):
            status = "declined"
        if event.kind == "ARCHIVED":
            status = "archived"

    return DecisionRecommendation(
        recommendation_id=row.recommendation_id,
        decision_id=row.decision_id,
        portfolio_id=row.portfolio_id,
        alpha_candidate_id=row.alpha_candidate_id,
        strategy_id=row.strategy_id,
        recommendation=row.recommendation,
        suggested_allocation=row.suggested_allocation,
        status=status,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_recommendations_by_decision(
    decision_id: str,
) -> tuple[DecisionRecommendation, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(DecisionRecommendationRow)
                .where(DecisionRecommendationRow.decision_id == decision_id)
                .order_by(DecisionRecommendationRow.created_at)
            )
            .scalars()
            .all()
        )
        recommendation_ids = tuple(row.recommendation_id for row in rows)
    return tuple(
        assemble_recommendation(recommendation_id)
        for recommendation_id in recommendation_ids
    )


def list_recommendations_awaiting_review() -> tuple[DecisionRecommendation, ...]:
    """`docs/56` §7: every recommendation still awaiting its first
    review (`generated`, not yet `reviewed`/`accepted`/`declined`/
    `archived`)."""
    with session_scope() as session:
        rows = session.execute(select(DecisionRecommendationRow)).scalars().all()
        recommendation_ids = tuple(row.recommendation_id for row in rows)
    recommendations = tuple(
        assemble_recommendation(recommendation_id)
        for recommendation_id in recommendation_ids
    )
    return tuple(r for r in recommendations if r.status == "generated")


__all__ = [
    "Decision",
    "DecisionEvidence",
    "DecisionRecommendation",
    "DuplicateDecisionError",
    "DuplicateEvidenceError",
    "DuplicateRecommendationError",
    "assemble_decision",
    "assemble_evidence",
    "assemble_recommendation",
    "get_decision_row",
    "get_evidence_row",
    "get_recommendation_row",
    "insert_decision",
    "insert_evidence",
    "insert_recommendation",
    "list_active_decisions",
    "list_approved_decisions",
    "list_archived_decisions",
    "list_decisions",
    "list_decisions_by_priority",
    "list_decisions_by_status",
    "list_evidence_by_decision",
    "list_evidence_by_source_module",
    "list_recommendations_awaiting_review",
    "list_recommendations_by_decision",
    "list_rejected_decisions",
]
