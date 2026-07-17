"""The assembled `Hypothesis` read model (`docs/46` §4.3) -- mirrors
`relationship_discovery.Relationship`/`research_scheduler.
ResearchJob`'s "immutable row + fields resolved fresh from the event
log" assembly exactly. Every derived field (`status`,
`evidence_references`, `confidence_score`, `priority_score`,
`validation_count`, `failure_count`, `last_review_at`) is recomputed
from `hypothesis_events` at read time -- never cached, never a mutable
column (P-06).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.hypothesis_engine.db import session_scope
from aurum_core.hypothesis_engine.events import list_events_for_hypothesis
from aurum_core.hypothesis_engine.lifecycle import (
    HypothesisStatus,
    Origin,
    is_valid_origin,
)
from aurum_core.hypothesis_engine.models import HypothesisRow

if TYPE_CHECKING:
    # Avoids a real circular import: `evidence.py` imports this module
    # for `Hypothesis`/`assemble_hypothesis`; this module only needs
    # `EvidenceReference` for static typing, never at runtime.
    from aurum_core.hypothesis_engine.evidence import EvidenceReference

_STATUS_BY_KIND: dict[str, HypothesisStatus] = {
    "CREATED": "proposed",
    "ACCEPTED": "accepted",
    "VALIDATION_STARTED": "under_validation",
    "CONFIRMED": "confirmed",
    "REJECTED": "rejected",
    "ARCHIVED": "archived",
}
"""`REVALIDATED`/`REVALIDATION_FAILED`/`EVIDENCE_ASSOCIATED`/
`PRIORITY_ASSIGNED` are deliberately absent -- none changes status
(ADR-0030 Decision)."""

_VALIDATION_COUNT_KINDS = frozenset({"VALIDATION_STARTED", "REVALIDATED"})


class DuplicateHypothesisError(ValueError):
    """Raised when `insert_hypothesis` is asked to create a
    `hypothesis_id` that already exists -- a hypothesis is a fact,
    never silently overwritten (docs/02 P-06, mirrors
    `relationship_discovery.DuplicateRelationshipError`'s identical
    discipline)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Hypothesis:
    hypothesis_id: str
    title: str
    description: str
    research_domain: str
    origin: Origin
    related_assets: tuple[str, ...]
    related_relationships: tuple[str, ...]
    evidence_references: "tuple[EvidenceReference, ...]"
    confidence_score: Decimal | None
    priority_score: Decimal | None
    created_at: datetime
    last_review_at: datetime | None
    status: HypothesisStatus
    validation_count: int
    failure_count: int
    notes: str | None


def insert_hypothesis(
    *,
    hypothesis_id: str,
    title: str,
    description: str,
    research_domain: str,
    origin: Origin,
    related_assets: tuple[str, ...],
    related_relationships: tuple[str, ...],
    created_at: datetime,
    notes: str | None = None,
) -> None:
    if not hypothesis_id.strip():
        raise ValueError("hypothesis_id must be a non-empty string")
    if not title.strip():
        raise ValueError("title must be a non-empty string")
    if not description.strip():
        raise ValueError("description must be a non-empty string")
    if not research_domain.strip():
        raise ValueError("research_domain must be a non-empty string")
    if not is_valid_origin(origin):
        raise ValueError(f"unknown origin {origin!r}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(HypothesisRow, hypothesis_id) is not None:
            raise DuplicateHypothesisError(
                f"hypothesis_id {hypothesis_id!r} already exists"
            )
        session.add(
            HypothesisRow(
                hypothesis_id=hypothesis_id,
                title=title,
                description=description,
                research_domain=research_domain,
                origin=origin,
                related_assets=list(related_assets),
                related_relationships=list(related_relationships),
                created_at=created_at,
                notes=notes,
            )
        )


def get_hypothesis_row(hypothesis_id: str) -> HypothesisRow | None:
    with session_scope() as session:
        return session.get(HypothesisRow, hypothesis_id)


def assemble_hypothesis(hypothesis_id: str) -> Hypothesis:
    from aurum_core.hypothesis_engine.evidence import EvidenceReference

    row = get_hypothesis_row(hypothesis_id)
    if row is None:
        raise LookupError(f"no hypothesis {hypothesis_id!r}")
    events = list_events_for_hypothesis(hypothesis_id)

    status: HypothesisStatus = "proposed"
    evidence_references: list[EvidenceReference] = []
    confidence_score: Decimal | None = None
    priority_score: Decimal | None = None
    last_review_at: datetime | None = None
    validation_count = 0
    failure_count = 0

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        last_review_at = event.recorded_at
        if event.kind in _VALIDATION_COUNT_KINDS:
            validation_count += 1
        if event.kind in ("REJECTED", "REVALIDATION_FAILED"):
            failure_count += 1
        if event.kind in ("CREATED", "CONFIRMED", "REVALIDATED"):
            raw_confidence = event.payload.get("confidence_score")
            if raw_confidence is not None:
                confidence_score = Decimal(raw_confidence)
        if event.kind == "EVIDENCE_ASSOCIATED":
            for raw in event.payload["references"]:
                evidence_references.append(
                    EvidenceReference(
                        kind=raw["kind"],
                        reference_id=raw["reference_id"],
                        description=raw.get("description"),
                    )
                )
        if event.kind == "PRIORITY_ASSIGNED":
            priority_score = Decimal(event.payload["priority_score"])

    return Hypothesis(
        hypothesis_id=row.hypothesis_id,
        title=row.title,
        description=row.description,
        research_domain=row.research_domain,
        origin=row.origin,  # type: ignore[arg-type]
        related_assets=tuple(row.related_assets),
        related_relationships=tuple(row.related_relationships),
        evidence_references=tuple(evidence_references),
        confidence_score=confidence_score,
        priority_score=priority_score,
        created_at=row.created_at,
        last_review_at=last_review_at,
        status=status,
        validation_count=validation_count,
        failure_count=failure_count,
        notes=row.notes,
    )


def list_hypotheses(
    *,
    research_domain: str | None = None,
    status: HypothesisStatus | None = None,
    asset: str | None = None,
    relationship_id: str | None = None,
) -> tuple[Hypothesis, ...]:
    """Generic filter query the five named repository queries (`docs/46`
    §8) are built from. `status` is filtered in Python after assembly,
    since status is derived from the event log, never a queryable
    column. `asset`/`relationship_id` also filter in Python, since
    `related_assets`/`related_relationships` are JSONB arrays."""
    with session_scope() as session:
        query = select(HypothesisRow)
        if research_domain is not None:
            query = query.where(HypothesisRow.research_domain == research_domain)
        query = query.order_by(HypothesisRow.created_at)
        rows = session.execute(query).scalars().all()
        hypothesis_ids = tuple(row.hypothesis_id for row in rows)

    hypotheses = tuple(
        assemble_hypothesis(hypothesis_id) for hypothesis_id in hypothesis_ids
    )
    if status is not None:
        hypotheses = tuple(h for h in hypotheses if h.status == status)
    if asset is not None:
        hypotheses = tuple(h for h in hypotheses if asset in h.related_assets)
    if relationship_id is not None:
        hypotheses = tuple(
            h for h in hypotheses if relationship_id in h.related_relationships
        )
    return hypotheses


def list_by_domain(research_domain: str) -> tuple[Hypothesis, ...]:
    return list_hypotheses(research_domain=research_domain)


def list_by_status(status: HypothesisStatus) -> tuple[Hypothesis, ...]:
    return list_hypotheses(status=status)


def list_by_related_asset(asset: str) -> tuple[Hypothesis, ...]:
    return list_hypotheses(asset=asset)


def list_by_relationship(relationship_id: str) -> tuple[Hypothesis, ...]:
    return list_hypotheses(relationship_id=relationship_id)


def list_by_priority(
    *,
    research_domain: str | None = None,
    status: HypothesisStatus | None = None,
    descending: bool = True,
) -> tuple[Hypothesis, ...]:
    """Ordered by `priority_score` (unassigned priorities sort as `0`,
    disclosed -- never fabricated as the highest or lowest possible
    value)."""
    hypotheses = list_hypotheses(research_domain=research_domain, status=status)
    return tuple(
        sorted(
            hypotheses,
            key=lambda h: (
                h.priority_score if h.priority_score is not None else Decimal(0)
            ),
            reverse=descending,
        )
    )


__all__ = [
    "DuplicateHypothesisError",
    "Hypothesis",
    "assemble_hypothesis",
    "get_hypothesis_row",
    "insert_hypothesis",
    "list_by_domain",
    "list_by_priority",
    "list_by_related_asset",
    "list_by_relationship",
    "list_by_status",
    "list_hypotheses",
]
