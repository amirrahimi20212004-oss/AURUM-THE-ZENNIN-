"""`portfolio_intelligence.positions` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio_intelligence.lifecycle import LifecycleError
from aurum_core.portfolio_intelligence.monitoring import archive_portfolio
from aurum_core.portfolio_intelligence.portfolios import create_portfolio
from aurum_core.portfolio_intelligence.positions import add_position, remove_position

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"pi-pos-test-{uuid4().hex[:12]}"


def _portfolio_id() -> str:
    return create_portfolio(
        name="test", base_currency="USD", created_at=_NOW, portfolio_id=_id()
    ).portfolio_id


def test_add_position_starts_active() -> None:
    portfolio_id = _portfolio_id()
    position = add_position(
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    assert position.status == "active"


def test_add_position_generates_id_when_not_supplied() -> None:
    portfolio_id = _portfolio_id()
    position = add_position(
        portfolio_id=portfolio_id,
        asset_symbol="EURUSD",
        position_direction="short",
        allocation_percentage=Decimal("2.5"),
        created_at=_NOW,
    )
    assert position.position_id


def test_add_position_stores_fields() -> None:
    portfolio_id = _portfolio_id()
    position = add_position(
        portfolio_id=portfolio_id,
        asset_symbol="GBPUSD",
        position_direction="long",
        allocation_percentage=Decimal("10.0"),
        created_at=_NOW,
        position_id=_id(),
    )
    assert position.portfolio_id == portfolio_id
    assert position.asset_symbol == "GBPUSD"
    assert position.position_direction == "long"
    assert position.allocation_percentage == Decimal("10.0")


def test_add_position_rejects_missing_portfolio() -> None:
    with pytest.raises(LookupError):
        add_position(
            portfolio_id="does-not-exist",
            asset_symbol="XAUUSD",
            position_direction="long",
            allocation_percentage=Decimal("5.0"),
            created_at=_NOW,
        )


def test_add_position_rejects_invalid_direction() -> None:
    portfolio_id = _portfolio_id()
    with pytest.raises(ValueError, match="position_direction"):
        add_position(
            portfolio_id=portfolio_id,
            asset_symbol="XAUUSD",
            position_direction="sideways",
            allocation_percentage=Decimal("5.0"),
            created_at=_NOW,
        )


def test_add_position_accepts_unknown_asset_symbol() -> None:
    """`asset_symbol` is a deliberately open string -- unknown values
    are permitted (ADR-0039 Context)."""
    portfolio_id = _portfolio_id()
    position = add_position(
        portfolio_id=portfolio_id,
        asset_symbol="A_BRAND_NEW_SYMBOL",
        position_direction="long",
        allocation_percentage=Decimal("1.0"),
        created_at=_NOW,
    )
    assert position.asset_symbol == "A_BRAND_NEW_SYMBOL"


def test_add_position_rejects_archived_portfolio() -> None:
    portfolio_id = _portfolio_id()
    archive_portfolio(portfolio_id=portfolio_id, at=_NOW, reason="closing")
    with pytest.raises(LifecycleError):
        add_position(
            portfolio_id=portfolio_id,
            asset_symbol="XAUUSD",
            position_direction="long",
            allocation_percentage=Decimal("5.0"),
            created_at=_NOW,
        )


def test_remove_position_transitions_to_removed() -> None:
    portfolio_id = _portfolio_id()
    position = add_position(
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    updated = remove_position(position_id=position.position_id, at=_NOW)
    assert updated.status == "removed"


def test_remove_position_requires_active_status() -> None:
    portfolio_id = _portfolio_id()
    position = add_position(
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    remove_position(position_id=position.position_id, at=_NOW)
    with pytest.raises(LifecycleError):
        remove_position(position_id=position.position_id, at=_NOW)
