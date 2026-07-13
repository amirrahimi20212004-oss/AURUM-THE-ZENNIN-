"""`paper.ledger` tests (docs/29 §4; ADR-0014 Part B): every ledger fact
is append-only; `balance`/`equity`/`used_margin`/`drawdown` are always a
pure reduction over a session's own event log — nothing here is ever a
mutable running total. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.paper.ledger import (
    compute_balances,
    compute_max_drawdown,
    compute_peak_equity,
    list_ledger_events,
    list_trade_history,
    record_cash_movement,
    record_commission,
    record_daily_pnl_snapshot,
    record_drawdown_snapshot,
    record_equity_snapshot,
    record_fee,
    record_margin_released,
    record_margin_reserved,
    record_realized_pnl,
    record_swap_charge,
)
from aurum_core.paper.session import start_paper_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_paper_session(
        provider="fixture",
        instrument=f"XAU/USD-LEDGER-{uuid4().hex[:8]}",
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


def test_compute_balances_starts_at_starting_balance_with_no_events() -> None:
    session_id = _new_session_id()
    balances = compute_balances(session_id, starting_balance=Decimal("100000.00"))
    assert balances.balance == Decimal("100000.00")
    assert balances.equity == Decimal("100000.00")
    assert balances.used_margin == Decimal("0")
    assert balances.floating_pnl == Decimal("0")
    assert balances.free_margin == Decimal("100000.00")


def test_compute_balances_reflects_realized_pnl_and_commission() -> None:
    session_id = _new_session_id()
    record_realized_pnl(
        session_id=session_id,
        correlation_id="corr-1",
        position_id="pos-1",
        amount=Decimal("500.00"),
        at=_AT,
    )
    record_commission(
        session_id=session_id,
        correlation_id="corr-1",
        position_id="pos-1",
        amount=Decimal("2.00"),
        at=_AT,
    )
    balances = compute_balances(session_id, starting_balance=Decimal("100000.00"))
    assert balances.balance == Decimal("100498.00")


def test_compute_balances_reflects_margin_reserved_and_released() -> None:
    session_id = _new_session_id()
    record_margin_reserved(
        session_id=session_id,
        correlation_id="corr-1",
        position_id="pos-1",
        amount=Decimal("1000.00"),
        at=_AT,
    )
    balances = compute_balances(session_id, starting_balance=Decimal("100000.00"))
    assert balances.used_margin == Decimal("1000.00")

    record_margin_released(
        session_id=session_id,
        correlation_id="corr-1",
        position_id="pos-1",
        amount=Decimal("1000.00"),
        at=_AT,
    )
    balances_after_release = compute_balances(
        session_id, starting_balance=Decimal("100000.00")
    )
    assert balances_after_release.used_margin == Decimal("0")


def test_compute_balances_uses_the_latest_equity_snapshot_for_equity_and_floating_pnl() -> (
    None
):
    session_id = _new_session_id()
    record_equity_snapshot(
        session_id=session_id,
        balance=Decimal("100000.00"),
        equity=Decimal("100200.00"),
        used_margin=Decimal("500.00"),
        floating_pnl=Decimal("200.00"),
        at=_AT,
    )
    record_equity_snapshot(
        session_id=session_id,
        balance=Decimal("100000.00"),
        equity=Decimal("99900.00"),
        used_margin=Decimal("500.00"),
        floating_pnl=Decimal("-100.00"),
        at=_AT + timedelta(minutes=5),
    )
    balances = compute_balances(session_id, starting_balance=Decimal("100000.00"))
    assert balances.equity == Decimal("99900.00")
    assert balances.floating_pnl == Decimal("-100.00")


def test_record_margin_reserved_rejects_negative_amount() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="amount must be >= 0"):
        record_margin_reserved(
            session_id=session_id,
            correlation_id="corr-1",
            position_id="pos-1",
            amount=Decimal("-1"),
            at=_AT,
        )


def test_compute_max_drawdown_returns_zero_with_no_snapshots() -> None:
    session_id = _new_session_id()
    assert compute_max_drawdown(session_id) == Decimal("0")


def test_compute_max_drawdown_returns_the_largest_recorded_drawdown() -> None:
    session_id = _new_session_id()
    record_drawdown_snapshot(
        session_id=session_id,
        equity=Decimal("99800.00"),
        peak_equity=Decimal("100000.00"),
        at=_AT,
    )
    record_drawdown_snapshot(
        session_id=session_id,
        equity=Decimal("99950.00"),
        peak_equity=Decimal("100000.00"),
        at=_AT + timedelta(minutes=5),
    )
    assert compute_max_drawdown(session_id) == Decimal("200.00")


def test_compute_peak_equity_defaults_to_starting_balance_with_no_snapshots() -> None:
    session_id = _new_session_id()
    assert compute_peak_equity(
        session_id, starting_balance=Decimal("100000.00")
    ) == Decimal("100000.00")


def test_compute_peak_equity_is_the_highest_equity_snapshot_seen() -> None:
    session_id = _new_session_id()
    record_equity_snapshot(
        session_id=session_id,
        balance=Decimal("100000.00"),
        equity=Decimal("100300.00"),
        used_margin=Decimal("0"),
        floating_pnl=Decimal("300.00"),
        at=_AT,
    )
    record_equity_snapshot(
        session_id=session_id,
        balance=Decimal("100000.00"),
        equity=Decimal("100100.00"),
        used_margin=Decimal("0"),
        floating_pnl=Decimal("100.00"),
        at=_AT + timedelta(minutes=5),
    )
    assert compute_peak_equity(
        session_id, starting_balance=Decimal("100000.00")
    ) == Decimal("100300.00")


def test_record_cash_movement_and_daily_pnl_snapshot_round_trip() -> None:
    session_id = _new_session_id()
    record_cash_movement(
        session_id=session_id,
        amount=Decimal("100000.00"),
        reason="initial deposit",
        at=_AT,
    )
    record_daily_pnl_snapshot(
        session_id=session_id,
        day=date(2026, 1, 8),
        realized_pnl_that_day=Decimal("150.00"),
        at=_AT,
    )
    events = list_ledger_events(session_id)
    kinds = {e.kind for e in events}
    assert kinds == {"cash_movement", "daily_pnl_snapshot"}


def test_swap_and_fee_are_structure_only_never_autonomously_charged() -> None:
    """docs/29 §4.6 — the kinds exist and are independently testable,
    but nothing in `paper.ledger` itself ever calls them with a
    fabricated non-zero amount; a caller may record one explicitly."""
    session_id = _new_session_id()
    record_swap_charge(
        session_id=session_id,
        position_id="pos-1",
        amount=Decimal("-1.50"),
        nights=1,
        at=_AT,
    )
    record_fee(
        session_id=session_id,
        position_id=None,
        amount=Decimal("5.00"),
        reason="test-only synthetic fee",
        at=_AT,
    )
    events = list_ledger_events(session_id)
    assert {e.kind for e in events} == {"swap", "fee"}


def test_record_swap_charge_rejects_negative_nights() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="nights must be >= 0"):
        record_swap_charge(
            session_id=session_id,
            position_id="pos-1",
            amount=Decimal("0"),
            nights=-1,
            at=_AT,
        )


def test_list_trade_history_is_an_empty_tuple_with_no_closed_positions() -> None:
    session_id = _new_session_id()
    assert list_trade_history(session_id) == ()


def test_list_ledger_events_excludes_order_and_position_lifecycle_kinds() -> None:
    session_id = _new_session_id()
    record_cash_movement(
        session_id=session_id, amount=Decimal("100000.00"), reason="deposit", at=_AT
    )
    from aurum_core.paper.events import record_paper_event

    record_paper_event(
        session_id=session_id,
        correlation_id="corr-1",
        kind="order_submitted",
        payload={},
        recorded_at=_AT,
    )
    ledger_only = list_ledger_events(session_id)
    assert [e.kind for e in ledger_only] == ["cash_movement"]
