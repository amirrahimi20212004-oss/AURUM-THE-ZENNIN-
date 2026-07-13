"""`research.execution.ExecutionSimulator` — DOC-11's fill/exit rules,
ambiguity policy, cost model, and no-look-ahead guarantee. Pure: the
simulator is a stateful `EventBus` subscriber with no database access,
so these tests construct `CandleClosed` events directly. No database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from aurum_contracts import CandleClosed, CandleId, DecimalValue, Price

from aurum_core.common.eventbus import EventBus
from aurum_core.research.execution import CostModel, ExecutionSimulator, TradeResult
from aurum_core.risk import RiskApproval, compute_candidate_params_hash
from aurum_core.strategies.framework import Direction, EntryType, SetupCandidate

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
_ZERO_COST = CostModel(
    spread=DecimalValue.from_str("0"), slippage=DecimalValue.from_str("0")
)


def _candle(
    *, candle_id: str, open_: str, high: str, low: str, close: str, minutes_after: int
) -> CandleClosed:
    return CandleClosed(
        candle_id=CandleId(candle_id),
        timeframe="5m",
        open=Price.from_str(open_),
        high=Price.from_str(high),
        low=Price.from_str(low),
        close=Price.from_str(close),
        close_time=_T0 + timedelta(minutes=5 * minutes_after),
    )


def _make_candidate(
    *,
    entry_type: EntryType = "market",
    direction: Direction = "long",
    entry: str = "1900.00",
    stop: str = "1895.00",
    target: str = "1910.00",
) -> SetupCandidate:
    return SetupCandidate(
        strategy_id="test",
        strategy_version="v1",
        direction=direction,
        entry_type=entry_type,
        entry_price=DecimalValue.from_str(entry),
        stop_price=DecimalValue.from_str(stop),
        target_price=DecimalValue.from_str(target),
        entry_valid_until=_T0 + timedelta(minutes=30),
        trigger_candle_id="trigger",
        source_candle_ids=("trigger",),
        rule_trace=("R-01",),
        parameters_used=(),
        regime_record_ref=None,
        feature_vector_ref=None,
        evaluation_time=_T0,
    )


def _approve(candidate: SetupCandidate) -> RiskApproval:
    zero = DecimalValue.from_str("0")
    return RiskApproval(
        candidate_params_hash=compute_candidate_params_hash(candidate),
        risk_profile_version="test",
        approved_size=DecimalValue.from_str("1"),
        approved_r_multiple=DecimalValue.from_decimal(
            candidate.planned_r_multiple, scale=4
        ),
        evaluated_at=_T0,
        account_state_ref="test-fixture-no-account-state",
        instrument_metadata_ref="test-fixture-no-instrument-metadata",
        cost_assumptions_ref="test-fixture-no-cost-assumptions",
        entry_price=candidate.entry_price,
        stop_price=candidate.stop_price,
        target_price=candidate.target_price,
        stop_distance=DecimalValue.from_decimal(
            abs(candidate.entry_price.to_decimal() - candidate.stop_price.to_decimal()),
            scale=candidate.entry_price.scale,
        ),
        risk_fraction=zero,
        cash_risk=zero,
        estimated_execution_cost=zero,
        margin_requirement=zero,
        resulting_total_open_risk=zero,
        calculation_fingerprint="test-fixture-fingerprint",
    )


def _run(
    candidate: SetupCandidate,
    candles: list[CandleClosed],
    *,
    cost_model: CostModel = _ZERO_COST,
) -> tuple[TradeResult, ...]:
    bus = EventBus()
    simulator = ExecutionSimulator(cost_model=cost_model, bus=bus)
    simulator.handle_approved_candidate(
        correlation_id="corr-1", candidate=candidate, risk_approval=_approve(candidate)
    )
    for candle in candles:
        bus.publish(candle)
    simulator.resolve_unresolved_at_end_of_data()
    return simulator.completed_trades


def test_never_resolves_against_the_trigger_candle_itself() -> None:
    """T-LOOKAHEAD: the trigger candle (id='trigger') would itself
    satisfy the market-entry trigger if the simulator weren't guarding
    against it — since it's published here first, a bug would fill
    immediately at its open."""
    candidate = _make_candidate(entry_type="market")
    trigger_candle = CandleClosed(
        candle_id=CandleId("trigger"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1902.00"),
        low=Price.from_str("1898.00"),
        close=Price.from_str("1901.00"),
        close_time=_T0,
    )
    next_candle = _candle(
        candle_id="c1",
        open_="1901.00",
        high="1911.00",
        low="1899.00",
        close="1905.00",
        minutes_after=1,
    )
    trades = _run(candidate, [trigger_candle, next_candle])
    assert len(trades) == 1
    assert trades[0].entry_fill_price == Decimal(
        "1901.00"
    )  # filled at c1's open, not trigger's


def test_market_entry_fills_at_next_candle_open() -> None:
    candidate = _make_candidate(entry_type="market")
    entry_candle = _candle(
        candle_id="c1",
        open_="1902.00",
        high="1903.00",
        low="1901.50",
        close="1902.50",
        minutes_after=1,
    )
    hold_candle = _candle(
        candle_id="c2",
        open_="1902.50",
        high="1903.00",
        low="1902.00",
        close="1902.80",
        minutes_after=2,
    )
    trades = _run(candidate, [entry_candle, hold_candle])
    assert len(trades) == 1
    assert trades[0].entry_fill_price == Decimal("1902.00")
    assert (
        trades[0].outcome == "UNRESOLVED_DATA_ENDED"
    )  # neither stop (1895) nor target (1910) was reached


def test_stop_entry_gap_through_fills_at_worse_open() -> None:
    candidate = _make_candidate(entry_type="stop", entry="1900.00")
    gapped_candle = _candle(
        candle_id="c1",
        open_="1902.00",
        high="1903.00",
        low="1901.00",
        close="1902.50",
        minutes_after=1,
    )
    trades = _run(candidate, [gapped_candle])
    assert trades[0].entry_fill_price == Decimal(
        "1902.00"
    )  # worse than the nominal 1900 stop level


def test_limit_entry_requires_strict_trade_through_not_a_touch() -> None:
    candidate = _make_candidate(entry_type="limit", entry="1900.00")
    touch_only = _candle(
        candle_id="c1",
        open_="1902.00",
        high="1903.00",
        low="1900.00",
        close="1902.00",
        minutes_after=1,
    )
    trades = _run(candidate, [touch_only])
    assert (
        trades[0].outcome == "UNRESOLVED_DATA_ENDED"
    )  # never filled — exact touch, not through

    trade_through = _candle(
        candle_id="c1",
        open_="1902.00",
        high="1903.00",
        low="1899.99",
        close="1902.00",
        minutes_after=1,
    )
    trades = _run(candidate, [trade_through])
    assert trades[0].entry_fill_price == Decimal("1900.00")


def test_stop_priority_when_both_stop_and_target_in_one_candle() -> None:
    """DOC-11 §4.1: the single most consequential conservative rule —
    stop wins unconditionally when both are touched in the same candle."""
    candidate = _make_candidate(entry_type="market", stop="1895.00", target="1910.00")
    entry_candle = _candle(
        candle_id="c1",
        open_="1900.00",
        high="1900.50",
        low="1899.50",
        close="1900.20",
        minutes_after=1,
    )
    ambiguous_candle = _candle(
        candle_id="c2",
        open_="1900.00",
        high="1915.00",
        low="1890.00",
        close="1905.00",
        minutes_after=2,
    )
    trades = _run(candidate, [entry_candle, ambiguous_candle])
    assert trades[0].outcome == "CLOSED_STOP"
    assert trades[0].exit_price == Decimal("1895.00")


def test_target_never_fills_better_than_planned_on_gap() -> None:
    candidate = _make_candidate(entry_type="market", target="1910.00", stop="1895.00")
    entry_candle = _candle(
        candle_id="c1",
        open_="1900.00",
        high="1900.50",
        low="1899.50",
        close="1900.20",
        minutes_after=1,
    )
    gapped_target_candle = _candle(
        candle_id="c2",
        open_="1920.00",
        high="1925.00",
        low="1918.00",
        close="1922.00",
        minutes_after=2,
    )
    trades = _run(candidate, [entry_candle, gapped_target_candle])
    assert trades[0].outcome == "CLOSED_TARGET"
    assert trades[0].exit_price == Decimal(
        "1910.00"
    )  # capped at plan, never the better gap price


def test_expiry_when_never_triggered_within_validity_window() -> None:
    candidate = _make_candidate(
        entry_type="limit", entry="1800.00", stop="1795.00"
    )  # far away, will never trade through
    far_future = CandleClosed(
        candle_id=CandleId("late"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1901.00"),
        low=Price.from_str("1899.00"),
        close=Price.from_str("1900.50"),
        close_time=candidate.entry_valid_until + timedelta(minutes=5),
    )
    trades = _run(candidate, [far_future])
    assert trades[0].outcome == "EXPIRED_UNFILLED"
    assert trades[0].entry_fill_price is None


def test_unresolved_when_data_ends_while_position_open() -> None:
    candidate = _make_candidate(entry_type="market")
    entry_candle = _candle(
        candle_id="c1",
        open_="1902.00",
        high="1903.00",
        low="1901.00",
        close="1902.50",
        minutes_after=1,
    )
    trades = _run(candidate, [entry_candle])
    assert trades[0].outcome == "UNRESOLVED_DATA_ENDED"
    assert trades[0].entry_fill_price == Decimal("1902.00")


def test_cost_model_worsens_long_entry_and_exit() -> None:
    cost_model = CostModel(
        spread=DecimalValue.from_str("1.00"), slippage=DecimalValue.from_str("0.50")
    )
    candidate = _make_candidate(entry_type="market", stop="1895.00", target="1910.00")
    entry_candle = _candle(
        candle_id="c1",
        open_="1900.00",
        high="1900.50",
        low="1899.50",
        close="1900.20",
        minutes_after=1,
    )
    target_candle = _candle(
        candle_id="c2",
        open_="1905.00",
        high="1911.00",
        low="1904.00",
        close="1910.00",
        minutes_after=2,
    )
    trades = _run(candidate, [entry_candle, target_candle], cost_model=cost_model)
    # entry: 1900 + spread(1.00) + slippage(0.50) = 1901.50
    assert trades[0].entry_fill_price == Decimal("1901.50")
    # exit (target): 1910 - slippage(0.50) = 1909.50 (spread only charged once, at entry)
    assert trades[0].exit_price == Decimal("1909.50")
    assert trades[0].is_frictionless is False


def test_zero_cost_model_is_frictionless() -> None:
    assert _ZERO_COST.is_frictionless is True


def test_commission_mutually_exclusive() -> None:
    with pytest.raises(ValueError, match="mutually exclusive"):
        CostModel(
            spread=DecimalValue.from_str("0"),
            slippage=DecimalValue.from_str("0"),
            commission_flat=DecimalValue.from_str("1"),
            commission_rate=DecimalValue.from_str("0.01"),
        )


def test_mae_mfe_track_running_extremes_while_open() -> None:
    candidate = _make_candidate(entry_type="market", stop="1880.00", target="1950.00")
    entry_candle = _candle(
        candle_id="c1",
        open_="1900.00",
        high="1900.50",
        low="1899.50",
        close="1900.20",
        minutes_after=1,
    )
    dip_candle = _candle(
        candle_id="c2",
        open_="1900.00",
        high="1901.00",
        low="1890.00",
        close="1895.00",
        minutes_after=2,
    )
    rally_candle = _candle(
        candle_id="c3",
        open_="1895.00",
        high="1920.00",
        low="1894.00",
        close="1915.00",
        minutes_after=3,
    )
    trades = _run(candidate, [entry_candle, dip_candle, rally_candle])
    assert trades[0].mae == Decimal("10.00")  # entry(1900) - low(1890)
    assert trades[0].mfe == Decimal("20.00")  # high(1920) - entry(1900)
