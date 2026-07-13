"""`paper.positions` tests (docs/29 §5; ADR-0014 Part C): the position
engine's event-sourced lifecycle — an open position is a
`position_opened` event with no matching `position_closed` event.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.paper.positions import (
    get_position,
    list_closed_positions,
    list_open_positions,
    record_position_closed,
    record_position_opened,
)
from aurum_core.paper.session import start_paper_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_paper_session(
        provider="fixture",
        instrument=f"XAU/USD-POSITIONS-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        starting_balance=DecimalValue.from_str("100000.00"),
        account_currency="USD",
        instrument_metadata_ref=f"instr-ref-{uuid4().hex[:8]}",
        cost_assumptions_ref=f"cost-ref-{uuid4().hex[:8]}",
        max_staleness_seconds=600,
        start_time=_AT,
    )
    return session.session_id


def _open(session_id: str, *, position_id: str, strategy_id: str = "strat-a") -> None:
    record_position_opened(
        session_id=session_id,
        correlation_id=f"corr-{position_id}",
        order_id=f"order-{position_id}",
        position_id=position_id,
        candidate_params_hash=f"hash-{position_id}",
        strategy_id=strategy_id,
        strategy_version="v1",
        regime_record_ref=None,
        provider="fixture",
        market_session="london",
        instrument="XAU/USD",
        direction="long",
        average_price=Decimal("1900.00"),
        stop_price=Decimal("1895.00"),
        target_price=Decimal("1910.00"),
        size=Decimal("0.5"),
        margin_reserved=Decimal("1000.00"),
        opened_at=_AT,
    )


def test_record_position_opened_appears_in_open_positions() -> None:
    session_id = _new_session_id()
    _open(session_id, position_id="pos-1")
    open_positions = list_open_positions(session_id)
    assert len(open_positions) == 1
    assert open_positions[0].position_id == "pos-1"
    assert open_positions[0].average_price == Decimal("1900.00")
    assert open_positions[0].size == Decimal("0.5")


def test_record_position_closed_removes_it_from_open_and_adds_to_closed() -> None:
    session_id = _new_session_id()
    _open(session_id, position_id="pos-1")
    record_position_closed(
        session_id=session_id,
        correlation_id="corr-pos-1",
        position_id="pos-1",
        outcome="CLOSED_TARGET",
        exit_price=Decimal("1910.00"),
        closed_at=_AT + timedelta(minutes=15),
        holding_time_seconds=900,
        gross_realized_pnl=Decimal("500.00"),
        commission=Decimal("2.00"),
        net_realized_pnl=Decimal("498.00"),
        r_multiple=Decimal("2.0"),
    )
    assert list_open_positions(session_id) == ()
    closed = list_closed_positions(session_id)
    assert len(closed) == 1
    assert closed[0].outcome == "CLOSED_TARGET"
    assert closed[0].net_realized_pnl == Decimal("498.00")
    assert closed[0].r_multiple == Decimal("2.0")
    assert closed[0].holding_time_seconds == 900


def test_closed_position_with_none_r_multiple_round_trips_as_none() -> None:
    """docs/29 §4.4 — `UNRESOLVED_DATA_ENDED` never carries a synthetic
    R-multiple."""
    session_id = _new_session_id()
    _open(session_id, position_id="pos-1")
    record_position_closed(
        session_id=session_id,
        correlation_id="corr-pos-1",
        position_id="pos-1",
        outcome="UNRESOLVED_DATA_ENDED",
        exit_price=Decimal("1900.00"),
        closed_at=_AT + timedelta(minutes=15),
        holding_time_seconds=900,
        gross_realized_pnl=Decimal("0.00"),
        commission=Decimal("2.00"),
        net_realized_pnl=Decimal("-2.00"),
        r_multiple=None,
    )
    closed = list_closed_positions(session_id)
    assert closed[0].r_multiple is None


def test_get_position_returns_open_position_before_close() -> None:
    session_id = _new_session_id()
    _open(session_id, position_id="pos-1")
    position = get_position(session_id, "pos-1")
    assert position.position_id == "pos-1"
    assert not hasattr(position, "outcome")


def test_get_position_returns_closed_position_after_close() -> None:
    session_id = _new_session_id()
    _open(session_id, position_id="pos-1")
    record_position_closed(
        session_id=session_id,
        correlation_id="corr-pos-1",
        position_id="pos-1",
        outcome="CLOSED_STOP",
        exit_price=Decimal("1895.00"),
        closed_at=_AT + timedelta(minutes=10),
        holding_time_seconds=600,
        gross_realized_pnl=Decimal("-250.00"),
        commission=Decimal("2.00"),
        net_realized_pnl=Decimal("-252.00"),
        r_multiple=Decimal("-1.0"),
    )
    position = get_position(session_id, "pos-1")
    assert position.outcome == "CLOSED_STOP"  # type: ignore[union-attr]


def test_get_position_raises_lookup_error_for_unknown_position() -> None:
    session_id = _new_session_id()
    with pytest.raises(LookupError):
        get_position(session_id, "unknown-position")


def test_multiple_open_positions_are_scoped_per_session() -> None:
    session_a = _new_session_id()
    session_b = _new_session_id()
    _open(session_a, position_id="pos-a")
    assert len(list_open_positions(session_a)) == 1
    assert len(list_open_positions(session_b)) == 0


def test_list_open_positions_excludes_positions_that_have_closed() -> None:
    session_id = _new_session_id()
    _open(session_id, position_id="pos-1")
    _open(session_id, position_id="pos-2")
    record_position_closed(
        session_id=session_id,
        correlation_id="corr-pos-1",
        position_id="pos-1",
        outcome="CLOSED_TARGET",
        exit_price=Decimal("1910.00"),
        closed_at=_AT + timedelta(minutes=15),
        holding_time_seconds=900,
        gross_realized_pnl=Decimal("500.00"),
        commission=Decimal("2.00"),
        net_realized_pnl=Decimal("498.00"),
        r_multiple=Decimal("2.0"),
    )
    open_positions = list_open_positions(session_id)
    assert len(open_positions) == 1
    assert open_positions[0].position_id == "pos-2"
