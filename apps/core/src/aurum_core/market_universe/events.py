"""Domain events (`docs/50` §3.5) -- `MarketRegistered`,
`RelationshipDiscovered`, `RelationshipValidated`, `RelationshipActivated`,
`RelationshipWeakened`, `RelationshipDecayed`, `RelationshipRetired`,
`RelationshipEvidenceAttached`, `RelationshipReviewed` are real,
importable dataclasses, not just string labels in a log. All nine of
the instruction's own named events map directly onto event kinds --
zero additive kinds needed this milestone (ADR-0034 Consequences item
1). `record_market_event`/`list_events_for_market` and
`record_relationship_event`/`list_events_for_relationship` are the
low-level append-only primitives every other function in this package
writes/reads through -- mirrors `relationship_discovery.events` exactly,
doubled for two entities (mirrors
`monte_carlo_scenario_engine.events`'s own two-entity split).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.market_universe.db import session_scope
from aurum_core.market_universe.lifecycle import (
    ALL_MARKET_EVENT_KINDS,
    ALL_RELATIONSHIP_EVENT_KINDS,
    MarketEventKind,
    RelationshipEventKind,
)
from aurum_core.market_universe.models import (
    MarketEventRow,
    RelationshipEventRow,
)


def record_market_event(
    *,
    market_id: str,
    kind: MarketEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_MARKET_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_MARKET_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            MarketEventRow(
                market_id=market_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_market(market_id: str) -> tuple[MarketEventRow, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(MarketEventRow)
                .where(MarketEventRow.market_id == market_id)
                .order_by(MarketEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


def record_relationship_event(
    *,
    relationship_id: str,
    kind: RelationshipEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_RELATIONSHIP_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_RELATIONSHIP_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            RelationshipEventRow(
                relationship_id=relationship_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_relationship(
    relationship_id: str,
) -> tuple[RelationshipEventRow, ...]:
    """Every event ever recorded for `relationship_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RelationshipEventRow)
                .where(RelationshipEventRow.relationship_id == relationship_id)
                .order_by(RelationshipEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class MarketRegistered:
    market_id: str
    symbol: str
    name: str
    asset_class: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipDiscovered:
    relationship_id: str
    market_a_id: str
    market_b_id: str
    relationship_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipValidated:
    relationship_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipActivated:
    relationship_id: str
    activated_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipWeakened:
    relationship_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipDecayed:
    relationship_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipRetired:
    relationship_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipEvidenceAttached:
    relationship_id: str
    reference_count: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipReviewed:
    relationship_id: str
    at: datetime
