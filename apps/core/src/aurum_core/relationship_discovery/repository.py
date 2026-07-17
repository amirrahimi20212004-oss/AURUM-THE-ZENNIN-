"""The assembled `Relationship` read model (`docs/45` §4.3) -- mirrors
`research_scheduler.ResearchJob`/`discovery.ResearchUnit`'s "immutable
row + fields resolved fresh from the event log" assembly exactly. Every
derived field (`status`, `strength_score`, `stability_score`,
`confidence_score`, `validation_count`, `failure_count`,
`last_validation_at`) is recomputed from `relationship_events` at read
time -- never cached, never a mutable column (P-06).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.relationship_discovery.db import session_scope
from aurum_core.relationship_discovery.events import list_events_for_relationship
from aurum_core.relationship_discovery.lifecycle import (
    RelationshipStatus,
    RelationshipType,
    is_valid_relationship_type,
)
from aurum_core.relationship_discovery.models import RelationshipRow

_STATUS_BY_KIND: dict[str, RelationshipStatus] = {
    "DISCOVERED": "candidate",
    "VALIDATED": "validated",
    "ACTIVATED": "active",
    "WEAKENED": "weakening",
    "DECAYED": "decayed",
    "RETIRED": "retired",
}
"""`REVALIDATED`/`VALIDATION_FAILED` are deliberately absent -- neither
changes status (ADR-0029 Decision)."""

_VALIDATION_CYCLE_KINDS = frozenset(
    {"DISCOVERED", "VALIDATED", "REVALIDATED", "VALIDATION_FAILED"}
)
_VALIDATION_COUNT_KINDS = frozenset({"DISCOVERED", "VALIDATED", "REVALIDATED"})


class DuplicateRelationshipError(ValueError):
    """Raised when `insert_relationship` is asked to create a
    `relationship_id` that already exists -- a relationship is a fact,
    never silently overwritten (docs/02 P-06, mirrors
    `research_scheduler.DuplicateJobError`'s identical discipline)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Relationship:
    relationship_id: str
    asset_a: str
    asset_b: str
    relationship_type: RelationshipType
    strength_score: Decimal | None
    stability_score: Decimal | None
    confidence_score: Decimal | None
    discovered_at: datetime
    last_validation_at: datetime | None
    status: RelationshipStatus
    validation_count: int
    failure_count: int
    notes: str | None


def insert_relationship(
    *,
    relationship_id: str,
    asset_a: str,
    asset_b: str,
    relationship_type: RelationshipType,
    discovered_at: datetime,
    notes: str | None = None,
) -> None:
    if not relationship_id.strip():
        raise ValueError("relationship_id must be a non-empty string")
    if not asset_a.strip() or not asset_b.strip():
        raise ValueError("asset_a and asset_b must be non-empty strings")
    if not is_valid_relationship_type(relationship_type):
        raise ValueError(f"unknown relationship_type {relationship_type!r}")
    require_utc(discovered_at, field_name="discovered_at")
    with session_scope() as session:
        if session.get(RelationshipRow, relationship_id) is not None:
            raise DuplicateRelationshipError(
                f"relationship_id {relationship_id!r} already exists"
            )
        session.add(
            RelationshipRow(
                relationship_id=relationship_id,
                asset_a=asset_a,
                asset_b=asset_b,
                relationship_type=relationship_type,
                discovered_at=discovered_at,
                notes=notes,
            )
        )


def get_relationship_row(relationship_id: str) -> RelationshipRow | None:
    with session_scope() as session:
        return session.get(RelationshipRow, relationship_id)


def assemble_relationship(relationship_id: str) -> Relationship:
    row = get_relationship_row(relationship_id)
    if row is None:
        raise LookupError(f"no relationship {relationship_id!r}")
    events = list_events_for_relationship(relationship_id)

    status: RelationshipStatus = "candidate"
    strength_score: Decimal | None = None
    stability_score: Decimal | None = None
    confidence_score: Decimal | None = None
    last_validation_at: datetime | None = None
    validation_count = 0
    failure_count = 0

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        if event.kind in _VALIDATION_COUNT_KINDS:
            validation_count += 1
        if event.kind == "VALIDATION_FAILED":
            failure_count += 1
        if event.kind in _VALIDATION_CYCLE_KINDS:
            last_validation_at = event.recorded_at
        if event.kind in ("DISCOVERED", "VALIDATED", "REVALIDATED"):
            raw_strength = event.payload.get("strength_score")
            raw_stability = event.payload.get("stability_score")
            raw_confidence = event.payload.get("confidence_score")
            if raw_strength is not None:
                strength_score = Decimal(raw_strength)
            if raw_stability is not None:
                stability_score = Decimal(raw_stability)
            if raw_confidence is not None:
                confidence_score = Decimal(raw_confidence)
        if event.kind in ("WEAKENED", "DECAYED"):
            stability_score = Decimal(event.payload["stability_score"])
            strength_score = Decimal(event.payload["strength_score"])

    return Relationship(
        relationship_id=row.relationship_id,
        asset_a=row.asset_a,
        asset_b=row.asset_b,
        relationship_type=row.relationship_type,  # type: ignore[arg-type]
        strength_score=strength_score,
        stability_score=stability_score,
        confidence_score=confidence_score,
        discovered_at=row.discovered_at,
        last_validation_at=last_validation_at,
        status=status,
        validation_count=validation_count,
        failure_count=failure_count,
        notes=row.notes,
    )


def list_relationships(
    *,
    asset: str | None = None,
    relationship_type: RelationshipType | None = None,
    status: RelationshipStatus | None = None,
) -> tuple[Relationship, ...]:
    """Generic filter query the four named repository queries (`docs/45`
    §6) are built from. `asset` matches either side of the pair.
    `status` is filtered in Python after assembly, since status is
    derived from the event log, never a queryable column."""
    with session_scope() as session:
        query = select(RelationshipRow)
        if asset is not None:
            query = query.where(
                (RelationshipRow.asset_a == asset) | (RelationshipRow.asset_b == asset)
            )
        if relationship_type is not None:
            query = query.where(RelationshipRow.relationship_type == relationship_type)
        query = query.order_by(RelationshipRow.discovered_at)
        rows = session.execute(query).scalars().all()
        relationship_ids = tuple(row.relationship_id for row in rows)

    relationships = tuple(
        assemble_relationship(relationship_id) for relationship_id in relationship_ids
    )
    if status is not None:
        relationships = tuple(r for r in relationships if r.status == status)
    return relationships


def list_by_asset(asset: str) -> tuple[Relationship, ...]:
    return list_relationships(asset=asset)


def list_by_relationship_type(
    relationship_type: RelationshipType,
) -> tuple[Relationship, ...]:
    return list_relationships(relationship_type=relationship_type)


def list_active_relationships() -> tuple[Relationship, ...]:
    return list_relationships(status="active")


def list_weakening_relationships() -> tuple[Relationship, ...]:
    return list_relationships(status="weakening")


__all__ = [
    "DuplicateRelationshipError",
    "Relationship",
    "assemble_relationship",
    "get_relationship_row",
    "insert_relationship",
    "list_active_relationships",
    "list_by_asset",
    "list_by_relationship_type",
    "list_relationships",
    "list_weakening_relationships",
]
