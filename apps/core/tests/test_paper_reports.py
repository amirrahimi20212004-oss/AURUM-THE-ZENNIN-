"""`paper.reports` tests (docs/29 §8; ADR-0014 Part G): every report is
generated on demand from already-persisted `paper_events`, never a
second bookkeeping path. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.paper.ledger import record_margin_reserved
from aurum_core.paper.positions import record_position_closed, record_position_opened
from aurum_core.paper.reports import (
    generate_daily_report,
    generate_monthly_report,
    generate_paper_trading_summary,
    generate_portfolio_report,
    generate_strategy_report,
    generate_weekly_report,
)
from aurum_core.paper.session import start_paper_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
_STARTING_BALANCE = Decimal("100000.00")


def _new_session_id() -> str:
    session = start_paper_session(
        provider="fixture",
        instrument=f"XAU/USD-REPORTS-{uuid4().hex[:8]}",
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


def _close_a_position(
    session_id: str, *, position_id: str, strategy_id: str, closed_at: datetime
) -> None:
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
        opened_at=closed_at - timedelta(minutes=10),
    )
    record_position_closed(
        session_id=session_id,
        correlation_id=f"corr-{position_id}",
        position_id=position_id,
        outcome="CLOSED_TARGET",
        exit_price=Decimal("1910.00"),
        closed_at=closed_at,
        holding_time_seconds=600,
        gross_realized_pnl=Decimal("500.00"),
        commission=Decimal("2.00"),
        net_realized_pnl=Decimal("498.00"),
        r_multiple=Decimal("2.0"),
    )


def test_generate_daily_report_scopes_to_one_calendar_day() -> None:
    session_id = _new_session_id()
    _close_a_position(
        session_id, position_id="pos-1", strategy_id="strat-a", closed_at=_AT
    )
    _close_a_position(
        session_id,
        position_id="pos-2",
        strategy_id="strat-a",
        closed_at=_AT + timedelta(days=1),
    )
    report = generate_daily_report(session_id, day=_AT.date())
    assert len(report.closed_positions) == 1
    assert report.realized_pnl == Decimal("498.00")


def test_generate_daily_report_on_a_day_with_no_activity_is_honestly_empty() -> None:
    session_id = _new_session_id()
    report = generate_daily_report(session_id, day=_AT.date())
    assert report.closed_positions == ()
    assert report.realized_pnl == Decimal("0")


def test_generate_weekly_report_spans_seven_days_from_week_open() -> None:
    session_id = _new_session_id()
    _close_a_position(
        session_id, position_id="pos-1", strategy_id="strat-a", closed_at=_AT
    )
    report = generate_weekly_report(session_id, reference=_AT)
    assert len(report.daily_reports) == 7
    assert report.total_realized_pnl == Decimal("498.00")


def test_generate_monthly_report_spans_the_whole_calendar_month() -> None:
    session_id = _new_session_id()
    _close_a_position(
        session_id, position_id="pos-1", strategy_id="strat-a", closed_at=_AT
    )
    report = generate_monthly_report(session_id, year=2026, month=1)
    assert len(report.daily_reports) == 31
    assert report.total_realized_pnl == Decimal("498.00")


def test_generate_strategy_report_for_a_strategy_with_no_trades_is_empty_not_missing() -> (
    None
):
    session_id = _new_session_id()
    report = generate_strategy_report(session_id, strategy_id="never-traded")
    assert report.metrics.trade_count == 0
    assert report.metrics.win_rate is None


def test_generate_strategy_report_reflects_that_strategys_own_trades() -> None:
    session_id = _new_session_id()
    _close_a_position(
        session_id, position_id="pos-1", strategy_id="strat-a", closed_at=_AT
    )
    _close_a_position(
        session_id, position_id="pos-2", strategy_id="strat-b", closed_at=_AT
    )
    report = generate_strategy_report(session_id, strategy_id="strat-a")
    assert report.metrics.closed_trade_count == 1


def test_generate_portfolio_report_reflects_current_balances_and_open_count() -> None:
    session_id = _new_session_id()
    record_margin_reserved(
        session_id=session_id,
        correlation_id="corr-1",
        position_id="pos-open",
        amount=Decimal("500.00"),
        at=_AT,
    )
    report = generate_portfolio_report(session_id, starting_balance=_STARTING_BALANCE)
    assert report.balance == _STARTING_BALANCE
    assert report.used_margin == Decimal("500.00")
    assert report.free_margin == report.equity - report.used_margin


def test_generate_paper_trading_summary_includes_session_and_metrics() -> None:
    session_id = _new_session_id()
    _close_a_position(
        session_id, position_id="pos-1", strategy_id="strat-a", closed_at=_AT
    )
    summary = generate_paper_trading_summary(
        session_id, starting_balance=_STARTING_BALANCE
    )
    assert summary.session.session_id == session_id
    assert summary.metrics.closed_trade_count == 1
