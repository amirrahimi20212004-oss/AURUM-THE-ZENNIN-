"""`market_universe.markets` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.market_universe.markets import register_market
from aurum_core.market_universe.repository import DuplicateMarketError

_NOW = datetime.now(UTC)


def _symbol() -> str:
    return f"MU-TEST-{uuid4().hex[:10].upper()}"


def test_register_market_always_reaches_active_status_by_default() -> None:
    market = register_market(
        symbol=_symbol(),
        name="Test Market",
        asset_class="commodity",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    assert market.status == "active"


def test_register_market_generates_id_when_not_supplied() -> None:
    market = register_market(
        symbol=_symbol(),
        name="Test Market",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    assert market.market_id


def test_register_market_normalizes_symbol_to_uppercase() -> None:
    symbol = _symbol()
    market = register_market(
        symbol=symbol.lower(),
        name="Test Market",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    assert market.symbol == symbol


def test_register_market_stores_optional_fields() -> None:
    market = register_market(
        symbol=_symbol(),
        name="Test Market",
        asset_class="equity",
        exchange="NASDAQ",
        currency="USD",
        country="US",
        sector="Technology",
        industry="Semiconductors",
        created_at=_NOW,
    )
    assert market.sector == "Technology"
    assert market.industry == "Semiconductors"


def test_register_market_accepts_caller_supplied_status() -> None:
    market = register_market(
        symbol=_symbol(),
        name="Test Market",
        asset_class="rates",
        exchange="OTC",
        currency="USD",
        country="US",
        status="suspended",
        created_at=_NOW,
    )
    assert market.status == "suspended"


def test_register_market_rejects_duplicate_symbol() -> None:
    symbol = _symbol()
    register_market(
        symbol=symbol,
        name="First",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateMarketError):
        register_market(
            symbol=symbol,
            name="Second",
            asset_class="fx",
            exchange="FOREX",
            currency="USD",
            country="Global",
            created_at=_NOW,
        )


def test_register_market_rejects_duplicate_symbol_case_insensitively() -> None:
    symbol = _symbol()
    register_market(
        symbol=symbol,
        name="First",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateMarketError):
        register_market(
            symbol=symbol.lower(),
            name="Second",
            asset_class="fx",
            exchange="FOREX",
            currency="USD",
            country="Global",
            created_at=_NOW,
        )


def test_register_market_accepts_unknown_asset_class() -> None:
    """`asset_class` is a deliberately open string -- unknown values
    are permitted, mirroring `relationship_discovery.asset_a`/
    `asset_b`'s own resolution (ADR-0034 Context)."""
    market = register_market(
        symbol=_symbol(),
        name="Test Market",
        asset_class="a_brand_new_asset_class",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    )
    assert market.asset_class == "a_brand_new_asset_class"
