"""The assembled `Market`/`Relationship` read models (`docs/50` §4.3/
§4.6) -- mirrors `relationship_discovery.repository`'s "immutable row +
fields resolved fresh from the event log" assembly exactly, doubled for
two entities (mirrors `monte_carlo_scenario_engine.repository`'s own
two-entity split). Every derived field is recomputed from the matching
`*_events` table at read time -- never cached, never a mutable column
(P-06).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.market_universe.db import session_scope
from aurum_core.market_universe.events import (
    list_events_for_market,
    list_events_for_relationship,
)
from aurum_core.market_universe.lifecycle import (
    MarketStatus,
    RelationshipStatus,
    is_valid_market_status,
)
from aurum_core.market_universe.models import MarketRow, RelationshipRow

if TYPE_CHECKING:
    # Avoids a real circular import: `evidence.py` imports this module for
    # `Relationship`/`assemble_relationship`; this module only needs
    # `EvidenceReference` for static typing, never at runtime.
    from aurum_core.market_universe.evidence import EvidenceReference

_MARKET_STATUS_BY_KIND: dict[str, MarketStatus] = {}
"""`REGISTERED`'s payload carries `status` directly (default `"active"`)
-- there is no status-changing event kind yet to map here (ADR-0034
Consequences item 5)."""

_RELATIONSHIP_STATUS_BY_KIND: dict[str, RelationshipStatus] = {
    "DISCOVERED": "discovered",
    "VALIDATED": "validated",
    "ACTIVATED": "active",
    "WEAKENED": "weakening",
    "DECAYED": "decayed",
    "RETIRED": "retired",
}
"""`EVIDENCE_ATTACHED`/`REVIEWED` are deliberately absent -- neither
changes status (ADR-0034 Decision)."""

_SCORE_KINDS = frozenset({"DISCOVERED", "VALIDATED", "REVIEWED", "WEAKENED", "DECAYED"})
_VALIDATION_KINDS = frozenset({"VALIDATED", "REVIEWED"})


class DuplicateMarketError(ValueError):
    """Raised when `insert_market` is asked to create a `market_id` that
    already exists, or a `symbol` that already exists under a different
    `market_id` -- a market is a fact, never silently duplicated (docs/02
    P-06; ADR-0034 Context: duplicate protection covers both identity
    and the natural business key)."""


class DuplicateRelationshipError(ValueError):
    """Raised when `insert_relationship` is asked to create a
    `relationship_id` that already exists -- mirrors
    `relationship_discovery.DuplicateRelationshipError`'s identical
    discipline."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Market:
    market_id: str
    symbol: str
    name: str
    asset_class: str
    exchange: str
    currency: str
    country: str
    sector: str | None
    industry: str | None
    status: MarketStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class Relationship:
    relationship_id: str
    market_a_id: str
    market_b_id: str
    relationship_type: str
    confidence_score: Decimal | None
    stability_score: Decimal | None
    half_life: Decimal | None
    evidence_references: "tuple[EvidenceReference, ...]"
    first_discovered: datetime
    last_validated_at: datetime | None
    status: RelationshipStatus
    notes: str | None


def insert_market(
    *,
    market_id: str,
    symbol: str,
    name: str,
    asset_class: str,
    exchange: str,
    currency: str,
    country: str,
    created_at: datetime,
    sector: str | None = None,
    industry: str | None = None,
) -> str:
    """Inserts the immutable `MarketRow`. Returns the normalized
    (uppercased, stripped) symbol actually stored -- callers should use
    it, not their own original casing, for any subsequent lookup."""
    if not market_id.strip():
        raise ValueError("market_id must be a non-empty string")
    if not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not asset_class.strip():
        raise ValueError("asset_class must be a non-empty string")
    if not exchange.strip():
        raise ValueError("exchange must be a non-empty string")
    if not currency.strip():
        raise ValueError("currency must be a non-empty string")
    if not country.strip():
        raise ValueError("country must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    normalized_symbol = symbol.strip().upper()

    with session_scope() as session:
        if session.get(MarketRow, market_id) is not None:
            raise DuplicateMarketError(f"market_id {market_id!r} already exists")
        existing = session.execute(
            select(MarketRow).where(MarketRow.symbol == normalized_symbol)
        ).scalar_one_or_none()
        if existing is not None:
            raise DuplicateMarketError(
                f"symbol {normalized_symbol!r} is already registered as market_id "
                f"{existing.market_id!r}"
            )
        session.add(
            MarketRow(
                market_id=market_id,
                symbol=normalized_symbol,
                name=name,
                asset_class=asset_class,
                exchange=exchange,
                currency=currency,
                country=country,
                sector=sector,
                industry=industry,
                created_at=created_at,
            )
        )
    return normalized_symbol


def get_market_row(market_id: str) -> MarketRow | None:
    with session_scope() as session:
        return session.get(MarketRow, market_id)


def find_market_by_symbol(symbol: str) -> MarketRow | None:
    normalized_symbol = symbol.strip().upper()
    with session_scope() as session:
        return session.execute(
            select(MarketRow).where(MarketRow.symbol == normalized_symbol)
        ).scalar_one_or_none()


def assemble_market(market_id: str) -> Market:
    row = get_market_row(market_id)
    if row is None:
        raise LookupError(f"no market {market_id!r}")
    events = list_events_for_market(market_id)

    status: MarketStatus = "active"
    for event in events:
        if event.kind in _MARKET_STATUS_BY_KIND:
            status = _MARKET_STATUS_BY_KIND[event.kind]
        if event.kind == "REGISTERED":
            raw_status = event.payload.get("status")
            if raw_status is not None and is_valid_market_status(raw_status):
                status = raw_status

    return Market(
        market_id=row.market_id,
        symbol=row.symbol,
        name=row.name,
        asset_class=row.asset_class,
        exchange=row.exchange,
        currency=row.currency,
        country=row.country,
        sector=row.sector,
        industry=row.industry,
        status=status,
        created_at=row.created_at,
    )


def list_markets() -> tuple[Market, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(MarketRow).order_by(MarketRow.created_at))
            .scalars()
            .all()
        )
        market_ids = tuple(row.market_id for row in rows)
    return tuple(assemble_market(market_id) for market_id in market_ids)


def list_markets_by_asset_class(asset_class: str) -> tuple[Market, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(MarketRow)
                .where(MarketRow.asset_class == asset_class)
                .order_by(MarketRow.created_at)
            )
            .scalars()
            .all()
        )
        market_ids = tuple(row.market_id for row in rows)
    return tuple(assemble_market(market_id) for market_id in market_ids)


def list_markets_by_exchange(exchange: str) -> tuple[Market, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(MarketRow)
                .where(MarketRow.exchange == exchange)
                .order_by(MarketRow.created_at)
            )
            .scalars()
            .all()
        )
        market_ids = tuple(row.market_id for row in rows)
    return tuple(assemble_market(market_id) for market_id in market_ids)


def list_markets_by_currency(currency: str) -> tuple[Market, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(MarketRow)
                .where(MarketRow.currency == currency)
                .order_by(MarketRow.created_at)
            )
            .scalars()
            .all()
        )
        market_ids = tuple(row.market_id for row in rows)
    return tuple(assemble_market(market_id) for market_id in market_ids)


def insert_relationship(
    *,
    relationship_id: str,
    market_a_id: str,
    market_b_id: str,
    relationship_type: str,
    discovered_at: datetime,
    notes: str | None = None,
) -> None:
    if not relationship_id.strip():
        raise ValueError("relationship_id must be a non-empty string")
    if not market_a_id.strip() or not market_b_id.strip():
        raise ValueError("market_a_id and market_b_id must be non-empty strings")
    if not relationship_type.strip():
        raise ValueError("relationship_type must be a non-empty string")
    require_utc(discovered_at, field_name="discovered_at")
    with session_scope() as session:
        if session.get(RelationshipRow, relationship_id) is not None:
            raise DuplicateRelationshipError(
                f"relationship_id {relationship_id!r} already exists"
            )
        session.add(
            RelationshipRow(
                relationship_id=relationship_id,
                market_a_id=market_a_id,
                market_b_id=market_b_id,
                relationship_type=relationship_type,
                discovered_at=discovered_at,
                notes=notes,
            )
        )


def get_relationship_row(relationship_id: str) -> RelationshipRow | None:
    with session_scope() as session:
        return session.get(RelationshipRow, relationship_id)


def assemble_relationship(relationship_id: str) -> Relationship:
    from aurum_core.market_universe.evidence import EvidenceReference

    row = get_relationship_row(relationship_id)
    if row is None:
        raise LookupError(f"no relationship {relationship_id!r}")
    events = list_events_for_relationship(relationship_id)

    status: RelationshipStatus = "discovered"
    confidence_score: Decimal | None = None
    stability_score: Decimal | None = None
    half_life: Decimal | None = None
    evidence_references: list[EvidenceReference] = []
    last_validated_at: datetime | None = None

    for event in events:
        if event.kind in _RELATIONSHIP_STATUS_BY_KIND:
            status = _RELATIONSHIP_STATUS_BY_KIND[event.kind]
        if event.kind in _VALIDATION_KINDS:
            last_validated_at = event.recorded_at
        if event.kind in _SCORE_KINDS:
            raw_confidence = event.payload.get("confidence_score")
            raw_stability = event.payload.get("stability_score")
            raw_half_life = event.payload.get("half_life")
            if raw_confidence is not None:
                confidence_score = Decimal(raw_confidence)
            if raw_stability is not None:
                stability_score = Decimal(raw_stability)
            if raw_half_life is not None:
                half_life = Decimal(raw_half_life)
        if event.kind == "EVIDENCE_ATTACHED":
            for raw in event.payload["references"]:
                evidence_references.append(
                    EvidenceReference(
                        kind=raw["kind"],
                        reference_id=raw["reference_id"],
                        description=raw.get("description"),
                    )
                )

    return Relationship(
        relationship_id=row.relationship_id,
        market_a_id=row.market_a_id,
        market_b_id=row.market_b_id,
        relationship_type=row.relationship_type,
        confidence_score=confidence_score,
        stability_score=stability_score,
        half_life=half_life,
        evidence_references=tuple(evidence_references),
        first_discovered=row.discovered_at,
        last_validated_at=last_validated_at,
        status=status,
        notes=row.notes,
    )


def list_relationships(
    *,
    market_id: str | None = None,
    relationship_type: str | None = None,
    status: RelationshipStatus | None = None,
    min_confidence: Decimal | None = None,
) -> tuple[Relationship, ...]:
    """Generic filter query the named repository/monitoring queries
    (`docs/50` §7) are built from. `status`/`min_confidence` are
    filtered in Python after assembly, since both are derived from the
    event log, never queryable columns directly."""
    with session_scope() as session:
        query = select(RelationshipRow)
        if market_id is not None:
            query = query.where(
                (RelationshipRow.market_a_id == market_id)
                | (RelationshipRow.market_b_id == market_id)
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
    if min_confidence is not None:
        relationships = tuple(
            r
            for r in relationships
            if r.confidence_score is not None and r.confidence_score >= min_confidence
        )
    return relationships


def list_by_market(market_id: str) -> tuple[Relationship, ...]:
    return list_relationships(market_id=market_id)


def list_by_relationship_type(relationship_type: str) -> tuple[Relationship, ...]:
    return list_relationships(relationship_type=relationship_type)


def list_by_status(status: RelationshipStatus) -> tuple[Relationship, ...]:
    return list_relationships(status=status)


def list_by_min_confidence(min_confidence: Decimal) -> tuple[Relationship, ...]:
    return list_relationships(min_confidence=min_confidence)


def list_relationships_by_asset_class(asset_class: str) -> tuple[Relationship, ...]:
    """Resolves each side's `Market.asset_class` -- the one query that
    joins across both entities this module owns (ADR-0034 Decision). A
    relationship whose `market_a_id`/`market_b_id` does not resolve to a
    real `Market` row is skipped rather than raising -- the public API
    (`discovery.discover_relationship`) always validates both markets
    exist before insertion, so this can only happen via a row inserted
    outside that path (e.g. a raw-SQL test fixture); this query
    degrades gracefully rather than letting one such row fail the
    entire result, mirroring `knowledge_graph.sync_hypotheses`'s own
    precedent for tolerating pre-existing, out-of-band data."""
    matches: list[Relationship] = []
    for relationship in list_relationships():
        market_a_row = get_market_row(relationship.market_a_id)
        market_b_row = get_market_row(relationship.market_b_id)
        if market_a_row is None or market_b_row is None:
            continue
        if (
            market_a_row.asset_class == asset_class
            or market_b_row.asset_class == asset_class
        ):
            matches.append(relationship)
    return tuple(matches)


def list_nearing_decay() -> tuple[Relationship, ...]:
    """Relationships already in `weakening` status -- avoids embedding
    any autonomous "how close to decay" threshold judgment in this
    module (ADR-0034 Context)."""
    return list_by_status("weakening")


def list_recently_validated(since: datetime) -> tuple[Relationship, ...]:
    """Caller supplies the cutoff explicitly -- no autonomous "recent"
    definition exists in this module (ADR-0034 Context)."""
    require_utc(since, field_name="since")
    return tuple(
        r
        for r in list_relationships()
        if r.last_validated_at is not None and r.last_validated_at >= since
    )


__all__ = [
    "DuplicateMarketError",
    "DuplicateRelationshipError",
    "Market",
    "Relationship",
    "assemble_market",
    "assemble_relationship",
    "find_market_by_symbol",
    "get_market_row",
    "get_relationship_row",
    "insert_market",
    "insert_relationship",
    "list_by_market",
    "list_by_min_confidence",
    "list_by_relationship_type",
    "list_by_status",
    "list_markets",
    "list_markets_by_asset_class",
    "list_markets_by_currency",
    "list_markets_by_exchange",
    "list_nearing_decay",
    "list_recently_validated",
    "list_relationships",
    "list_relationships_by_asset_class",
]
