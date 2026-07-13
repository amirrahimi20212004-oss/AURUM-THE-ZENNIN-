"""`paper.metrics` tests (docs/29 §7; ADR-0014 Part F): performance
metrics computed purely from a session's own closed positions and
equity/drawdown snapshots. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.paper.ledger import record_drawdown_snapshot, record_equity_snapshot
from aurum_core.paper.metrics import (
    compute_balance_curve,
    compute_equity_curve,
    compute_metrics,
    compute_regime_breakdown,
    compute_strategy_breakdown,
    empty_metrics,
)
from aurum_core.paper.positions import record_position_closed, record_position_opened
from aurum_core.paper.session import start_paper_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
_STARTING_BALANCE = Decimal("100000.00")


def _new_session_id() -> str:
    session = start_paper_session(
        provider="fixture",
        instrument=f"XAU/USD-METRICS-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        starting_balance=DecimalValue.from_str(str(_STARTING_BALANCE)),
        account_currency="USD",
        instrument_metadata_ref=f"instr-ref-{uuid4().hex[:8]}",
        cost_assumptions_ref=f"cost-ref-{uuid4().hex[:8]}",
        max_staleness_seconds=600,
        start_time=_AT,
    )
    return session.session_id


def _open_and_close(
    session_id: str,
    *,
    position_id: str,
    strategy_id: str,
    regime_record_ref: str | None,
    net_realized_pnl: Decimal,
    r_multiple: Decimal | None,
    outcome: str = "CLOSED_TARGET",
    holding_seconds: int = 600,
    closed_at: datetime = _AT,
) -> None:
    record_position_opened(
        session_id=session_id,
        correlation_id=f"corr-{position_id}",
        order_id=f"order-{position_id}",
        position_id=position_id,
        candidate_params_hash=f"hash-{position_id}",
        strategy_id=strategy_id,
        strategy_version="v1",
        regime_record_ref=regime_record_ref,
        provider="fixture",
        market_session="london",
        instrument="XAU/USD",
        direction="long",
        average_price=Decimal("1900.00"),
        stop_price=Decimal("1895.00"),
        target_price=Decimal("1910.00"),
        size=Decimal("0.5"),
        margin_reserved=Decimal("1000.00"),
        opened_at=closed_at - timedelta(seconds=holding_seconds),
    )
    record_position_closed(
        session_id=session_id,
        correlation_id=f"corr-{position_id}",
        position_id=position_id,
        outcome=outcome,  # type: ignore[arg-type]
        exit_price=Decimal("1910.00"),
        closed_at=closed_at,
        holding_time_seconds=holding_seconds,
        gross_realized_pnl=net_realized_pnl,
        commission=Decimal("0"),
        net_realized_pnl=net_realized_pnl,
        r_multiple=r_multiple,
    )


def test_compute_metrics_on_an_empty_session_is_all_honest_nones() -> None:
    session_id = _new_session_id()
    metrics = compute_metrics(session_id, starting_balance=_STARTING_BALANCE)
    assert metrics.trade_count == 0
    assert metrics.closed_trade_count == 0
    assert metrics.win_rate is None
    assert metrics.profit_factor is None
    assert metrics.expectancy is None
    assert metrics.largest_win is None
    assert metrics.largest_loss is None
    assert metrics.max_consecutive_wins == 0
    assert metrics.max_consecutive_losses == 0
    assert metrics.average_trade_duration_seconds is None
    assert metrics.equity_curve == ()
    assert metrics.balance_curve == ()


def test_compute_metrics_win_rate_and_profit_factor() -> None:
    session_id = _new_session_id()
    _open_and_close(
        session_id,
        position_id="pos-1",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("500.00"),
        r_multiple=Decimal("2.0"),
    )
    _open_and_close(
        session_id,
        position_id="pos-2",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("-250.00"),
        r_multiple=Decimal("-1.0"),
        outcome="CLOSED_STOP",
    )
    metrics = compute_metrics(session_id, starting_balance=_STARTING_BALANCE)
    assert metrics.trade_count == 2
    assert metrics.closed_trade_count == 2
    assert metrics.win_rate == Decimal("0.5")
    assert metrics.profit_factor == Decimal("500.00") / Decimal("250.00")
    assert metrics.largest_win == Decimal("500.00")
    assert metrics.largest_loss == Decimal("-250.00")
    assert metrics.average_r == Decimal("0.5")


def test_compute_metrics_max_consecutive_streaks() -> None:
    session_id = _new_session_id()
    for i, pnl in enumerate([100, 100, -50, 100, 100, 100]):
        _open_and_close(
            session_id,
            position_id=f"pos-{i}",
            strategy_id="strat-a",
            regime_record_ref=None,
            net_realized_pnl=Decimal(pnl),
            r_multiple=Decimal("1.0") if pnl > 0 else Decimal("-1.0"),
            outcome="CLOSED_TARGET" if pnl > 0 else "CLOSED_STOP",
            closed_at=_AT + timedelta(minutes=i),
        )
    metrics = compute_metrics(session_id, starting_balance=_STARTING_BALANCE)
    assert metrics.max_consecutive_wins == 3
    assert metrics.max_consecutive_losses == 1


def test_unresolved_data_ended_positions_are_excluded_from_win_rate() -> None:
    """docs/29 §7 — `closed_trade_count` only counts `CLOSED_STOP`/
    `CLOSED_TARGET`; an `UNRESOLVED_DATA_ENDED` position is still in
    `trade_count` but never treated as a win or loss."""
    session_id = _new_session_id()
    _open_and_close(
        session_id,
        position_id="pos-1",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("10.00"),
        r_multiple=None,
        outcome="UNRESOLVED_DATA_ENDED",
    )
    metrics = compute_metrics(session_id, starting_balance=_STARTING_BALANCE)
    assert metrics.trade_count == 1
    assert metrics.closed_trade_count == 0
    assert metrics.win_rate is None


def test_compute_strategy_breakdown_groups_by_strategy_id() -> None:
    session_id = _new_session_id()
    _open_and_close(
        session_id,
        position_id="pos-1",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("100.00"),
        r_multiple=Decimal("1.0"),
    )
    _open_and_close(
        session_id,
        position_id="pos-2",
        strategy_id="strat-b",
        regime_record_ref=None,
        net_realized_pnl=Decimal("-50.00"),
        r_multiple=Decimal("-1.0"),
        outcome="CLOSED_STOP",
    )
    breakdown = compute_strategy_breakdown(session_id)
    assert set(breakdown.keys()) == {"strat-a", "strat-b"}
    assert breakdown["strat-a"].closed_trade_count == 1
    assert breakdown["strat-a"].win_rate == Decimal("1")
    assert breakdown["strat-b"].win_rate == Decimal("0")


def test_compute_regime_breakdown_groups_unresolved_refs_as_unknown() -> None:
    session_id = _new_session_id()
    _open_and_close(
        session_id,
        position_id="pos-1",
        strategy_id="strat-a",
        regime_record_ref="regime-ref-1",
        net_realized_pnl=Decimal("100.00"),
        r_multiple=Decimal("1.0"),
    )
    _open_and_close(
        session_id,
        position_id="pos-2",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("100.00"),
        r_multiple=Decimal("1.0"),
    )
    breakdown = compute_regime_breakdown(
        session_id, regime_by_ref={"regime-ref-1": "bull_trend"}
    )
    assert set(breakdown.keys()) == {"bull_trend", "unknown"}
    assert breakdown["bull_trend"].closed_trade_count == 1
    assert breakdown["unknown"].closed_trade_count == 1


def test_compute_equity_curve_reflects_recorded_snapshots_in_order() -> None:
    session_id = _new_session_id()
    record_equity_snapshot(
        session_id=session_id,
        balance=_STARTING_BALANCE,
        equity=Decimal("100100.00"),
        used_margin=Decimal("0"),
        floating_pnl=Decimal("100.00"),
        at=_AT,
    )
    record_equity_snapshot(
        session_id=session_id,
        balance=_STARTING_BALANCE,
        equity=Decimal("99950.00"),
        used_margin=Decimal("0"),
        floating_pnl=Decimal("-50.00"),
        at=_AT + timedelta(minutes=5),
    )
    curve = compute_equity_curve(session_id)
    assert [equity for _at, equity in curve] == [
        Decimal("100100.00"),
        Decimal("99950.00"),
    ]


def test_compute_balance_curve_is_cumulative_over_closed_positions() -> None:
    session_id = _new_session_id()
    _open_and_close(
        session_id,
        position_id="pos-1",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("500.00"),
        r_multiple=Decimal("2.0"),
        closed_at=_AT,
    )
    _open_and_close(
        session_id,
        position_id="pos-2",
        strategy_id="strat-a",
        regime_record_ref=None,
        net_realized_pnl=Decimal("-100.00"),
        r_multiple=Decimal("-1.0"),
        outcome="CLOSED_STOP",
        closed_at=_AT + timedelta(minutes=10),
    )
    curve = compute_balance_curve(session_id, starting_balance=_STARTING_BALANCE)
    assert [balance for _at, balance in curve] == [
        _STARTING_BALANCE + Decimal("500.00"),
        _STARTING_BALANCE + Decimal("500.00") - Decimal("100.00"),
    ]


def test_compute_metrics_max_drawdown_from_drawdown_snapshots() -> None:
    session_id = _new_session_id()
    record_drawdown_snapshot(
        session_id=session_id,
        equity=Decimal("99700.00"),
        peak_equity=Decimal("100000.00"),
        at=_AT,
    )
    metrics = compute_metrics(session_id, starting_balance=_STARTING_BALANCE)
    assert metrics.max_drawdown == Decimal("300.00")


def test_empty_metrics_is_honestly_all_none_or_zero() -> None:
    metrics = empty_metrics()
    assert metrics.trade_count == 0
    assert metrics.win_rate is None
    assert metrics.max_consecutive_wins == 0
    assert metrics.equity_curve == ()
