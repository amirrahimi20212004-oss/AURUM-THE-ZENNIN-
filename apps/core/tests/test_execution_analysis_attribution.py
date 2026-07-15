"""`execution_analysis.attribution` tests — proves the waterfall
telescopes to the ground-truth `net_r` exactly. Pure functions — no
database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.execution_analysis.attribution import decompose_trade, decompose_trades
from aurum_core.execution_analysis.models import (
    AttributionWaterfall,
    TradeExecutionRecord,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _record(**overrides: object) -> TradeExecutionRecord:
    base: dict[str, object] = {
        "trade_reference": "t1",
        "strategy_id": "strat-a",
        "direction": "long",
        "entry_time": _T0,
        "exit_time": _T0,
        "net_r": Decimal("1"),
        "actual_entry": Decimal("2000"),
    }
    base.update(overrides)
    return TradeExecutionRecord(**base)  # type: ignore[arg-type]


def _telescopes(waterfall: AttributionWaterfall) -> bool:
    assert waterfall.timing_r is not None
    assert waterfall.expected_edge_r is not None
    total = (
        waterfall.expected_edge_r
        - waterfall.spread_r
        - waterfall.slippage_r
        - waterfall.commission_r
        - waterfall.financing_r
        - waterfall.timing_r
    )
    return bool(total == waterfall.net_realised_edge_r)


def test_waterfall_telescopes_exactly_with_all_costs_known() -> None:
    record = _record(
        net_r=Decimal("-1"),
        risk_per_unit=Decimal("10"),
        expected_entry=Decimal("2000"),
        expected_exit=Decimal("2020"),
        spread_cost_r=Decimal("0.03"),
        slippage_cost_r=Decimal("0.01"),
        commission_cost_r=Decimal("0.02"),
    )
    waterfall = decompose_trade(record)
    assert waterfall.expected_edge_r == Decimal("2")
    assert waterfall.spread_r == Decimal("0.03")
    assert waterfall.slippage_r == Decimal("0.01")
    assert waterfall.commission_r == Decimal("0.02")
    assert waterfall.financing_r == Decimal("0")
    assert waterfall.timing_r == Decimal("2.94")
    assert waterfall.net_realised_edge_r == Decimal("-1")
    assert _telescopes(waterfall)
    assert waterfall.is_fully_explained is True


def test_waterfall_telescopes_with_zero_cost_trade() -> None:
    record = _record(
        net_r=Decimal("2"),
        risk_per_unit=Decimal("10"),
        expected_entry=Decimal("2000"),
        expected_exit=Decimal("2020"),
    )
    waterfall = decompose_trade(record)
    assert waterfall.spread_r == Decimal("0")
    assert waterfall.slippage_r == Decimal("0")
    assert waterfall.commission_r == Decimal("0")
    assert waterfall.financing_r == Decimal("0")
    assert waterfall.timing_r == Decimal("0")
    assert _telescopes(waterfall)


def test_waterfall_telescopes_with_high_cost_trade() -> None:
    record = _record(
        net_r=Decimal("-5"),
        risk_per_unit=Decimal("10"),
        expected_entry=Decimal("2000"),
        expected_exit=Decimal("2020"),
        spread_cost_r=Decimal("1"),
        slippage_cost_r=Decimal("1"),
        commission_cost_r=Decimal("1"),
        financing_cost_r=Decimal("1"),
    )
    waterfall = decompose_trade(record)
    assert _telescopes(waterfall)


def test_waterfall_missing_expected_prices_leaves_timing_none() -> None:
    """Nothing may be hidden, but nothing may be fabricated either — no
    expected-price anchor means no honest residual is computable."""
    record = _record(net_r=Decimal("1"), spread_cost_r=Decimal("0.03"))
    waterfall = decompose_trade(record)
    assert waterfall.expected_edge_r is None
    assert waterfall.timing_r is None
    assert waterfall.spread_r == Decimal("0.03")
    assert waterfall.is_fully_explained is False


def test_waterfall_missing_commission_and_financing() -> None:
    record = _record(
        net_r=Decimal("1.5"),
        risk_per_unit=Decimal("10"),
        expected_entry=Decimal("2000"),
        expected_exit=Decimal("2020"),
        spread_cost_r=Decimal("0.02"),
        slippage_cost_r=Decimal("0.01"),
    )
    waterfall = decompose_trade(record)
    assert waterfall.commission_r == Decimal("0")
    assert waterfall.financing_r == Decimal("0")
    assert _telescopes(waterfall)


def test_decompose_trades_batch_preserves_order() -> None:
    records = [
        _record(
            trade_reference=f"t{i}",
            net_r=Decimal("1"),
            risk_per_unit=Decimal("10"),
            expected_entry=Decimal("2000"),
            expected_exit=Decimal("2020"),
        )
        for i in range(5)
    ]
    waterfalls = decompose_trades(records)
    assert [w.trade_reference for w in waterfalls] == [f"t{i}" for i in range(5)]
    assert all(_telescopes(w) for w in waterfalls)


def test_decompose_trades_on_empty_list() -> None:
    assert decompose_trades([]) == ()
