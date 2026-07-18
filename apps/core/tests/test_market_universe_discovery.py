"""`market_universe.discovery` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.market_universe.discovery import discover_relationship
from aurum_core.market_universe.markets import register_market

_NOW = datetime.now(UTC)


def _symbol() -> str:
    return f"MU-DISC-{uuid4().hex[:10].upper()}"


def _market(symbol: str | None = None) -> str:
    return register_market(
        symbol=symbol or _symbol(),
        name="Test Market",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    ).market_id


def test_discover_relationship_always_reaches_discovered_status() -> None:
    market_a = _market()
    market_b = _market()
    relationship = discover_relationship(
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    assert relationship.status == "discovered"


def test_discover_relationship_generates_id_when_not_supplied() -> None:
    market_a = _market()
    market_b = _market()
    relationship = discover_relationship(
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    assert relationship.relationship_id


def test_discover_relationship_stores_scores_and_notes() -> None:
    market_a = _market()
    market_b = _market()
    relationship = discover_relationship(
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="rolling_correlation",
        discovered_at=_NOW,
        confidence_score=Decimal("0.6"),
        stability_score=Decimal("0.7"),
        half_life=Decimal("10"),
        notes="seeded via smoke path",
    )
    assert relationship.confidence_score == Decimal("0.6")
    assert relationship.stability_score == Decimal("0.7")
    assert relationship.half_life == Decimal("10")
    assert relationship.notes == "seeded via smoke path"


def test_discover_relationship_rejects_missing_market_a() -> None:
    market_b = _market()
    with pytest.raises(LookupError):
        discover_relationship(
            market_a_id="does-not-exist",
            market_b_id=market_b,
            relationship_type="correlation",
            discovered_at=_NOW,
        )


def test_discover_relationship_rejects_missing_market_b() -> None:
    market_a = _market()
    with pytest.raises(LookupError):
        discover_relationship(
            market_a_id=market_a,
            market_b_id="does-not-exist",
            relationship_type="correlation",
            discovered_at=_NOW,
        )


def test_discover_relationship_rejects_self_relationship() -> None:
    market_a = _market()
    with pytest.raises(ValueError, match="different markets"):
        discover_relationship(
            market_a_id=market_a,
            market_b_id=market_a,
            relationship_type="correlation",
            discovered_at=_NOW,
        )


def test_discover_relationship_rejects_out_of_range_confidence_score() -> None:
    market_a = _market()
    market_b = _market()
    with pytest.raises(ValueError, match="confidence_score"):
        discover_relationship(
            market_a_id=market_a,
            market_b_id=market_b,
            relationship_type="correlation",
            discovered_at=_NOW,
            confidence_score=Decimal("1.5"),
        )


def test_discover_relationship_rejects_non_positive_half_life() -> None:
    market_a = _market()
    market_b = _market()
    with pytest.raises(ValueError, match="half_life"):
        discover_relationship(
            market_a_id=market_a,
            market_b_id=market_b,
            relationship_type="correlation",
            discovered_at=_NOW,
            half_life=Decimal("0"),
        )


def test_discover_relationship_accepts_unknown_relationship_type() -> None:
    """`relationship_type` is a deliberately open string -- unknown
    values are permitted (ADR-0034 Context)."""
    market_a = _market()
    market_b = _market()
    relationship = discover_relationship(
        market_a_id=market_a,
        market_b_id=market_b,
        relationship_type="a_brand_new_relationship_type",
        discovered_at=_NOW,
    )
    assert relationship.relationship_type == "a_brand_new_relationship_type"
