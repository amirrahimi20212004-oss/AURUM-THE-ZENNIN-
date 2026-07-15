"""`execution_analysis.execution_costs` tests. Pure functions — no
database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.execution_analysis.execution_costs import (
    compute_edge_retained_pct,
    compute_execution_attribution,
    compute_execution_efficiency_pct,
    compute_expected_edge_r,
    compute_gross_r,
    compute_total_execution_cost_r,
)
from aurum_core.execution_analysis.models import TradeExecutionRecord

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


# --- compute_expected_edge_r -----------------------------------------------------


def test_expected_edge_r_long_direction() -> None:
    record = _record(
        direction="long",
        expected_entry=Decimal("2000"),
        expected_exit=Decimal("2020"),
        risk_per_unit=Decimal("10"),
    )
    assert compute_expected_edge_r(record) == Decimal("2")


def test_expected_edge_r_short_direction() -> None:
    record = _record(
        direction="short",
        expected_entry=Decimal("2000"),
        expected_exit=Decimal("1980"),
        risk_per_unit=Decimal("10"),
    )
    assert compute_expected_edge_r(record) == Decimal("2")


def test_expected_edge_r_none_without_expected_entry() -> None:
    record = _record(expected_exit=Decimal("2020"), risk_per_unit=Decimal("10"))
    assert compute_expected_edge_r(record) is None


def test_expected_edge_r_none_without_expected_exit() -> None:
    record = _record(expected_entry=Decimal("2000"), risk_per_unit=Decimal("10"))
    assert compute_expected_edge_r(record) is None


def test_expected_edge_r_none_without_risk_per_unit() -> None:
    record = _record(expected_entry=Decimal("2000"), expected_exit=Decimal("2020"))
    assert compute_expected_edge_r(record) is None


# --- compute_gross_r (zero-cost / high-cost / missing components) --------------


def test_gross_r_zero_cost_trade_equals_net_r() -> None:
    record = _record(net_r=Decimal("1.5"))
    assert compute_gross_r(record) == Decimal("1.5")


def test_gross_r_adds_back_commission_and_financing() -> None:
    record = _record(
        net_r=Decimal("1"),
        commission_cost_r=Decimal("0.05"),
        financing_cost_r=Decimal("0.02"),
    )
    assert compute_gross_r(record) == Decimal("1.07")


def test_gross_r_missing_commission_treated_as_zero() -> None:
    record = _record(net_r=Decimal("1"), financing_cost_r=Decimal("0.02"))
    assert compute_gross_r(record) == Decimal("1.02")


def test_gross_r_missing_financing_treated_as_zero() -> None:
    record = _record(net_r=Decimal("1"), commission_cost_r=Decimal("0.05"))
    assert compute_gross_r(record) == Decimal("1.05")


def test_gross_r_high_cost_trade() -> None:
    record = _record(
        net_r=Decimal("-3"),
        commission_cost_r=Decimal("0.5"),
        financing_cost_r=Decimal("0.3"),
    )
    assert compute_gross_r(record) == Decimal("-2.2")


# --- compute_total_execution_cost_r ----------------------------------------------


def test_total_execution_cost_sums_known_components() -> None:
    record = _record(
        spread_cost_r=Decimal("0.03"),
        slippage_cost_r=Decimal("0.01"),
        commission_cost_r=Decimal("0.02"),
        financing_cost_r=Decimal("0.01"),
    )
    assert compute_total_execution_cost_r(record) == Decimal("0.07")


def test_total_execution_cost_none_when_all_unknown() -> None:
    record = _record()
    assert compute_total_execution_cost_r(record) is None


def test_total_execution_cost_partial_known() -> None:
    record = _record(spread_cost_r=Decimal("0.03"))
    assert compute_total_execution_cost_r(record) == Decimal("0.03")


def test_total_execution_cost_zero_cost_trade_is_zero_not_none() -> None:
    """A caller who explicitly supplies zero for every component (a
    `docs/11` §5 frictionless diagnostic run) gets an honest `0`, not
    `None` — `None` means "unknown," not "known to be zero.\" """
    record = _record(
        spread_cost_r=Decimal("0"),
        slippage_cost_r=Decimal("0"),
        commission_cost_r=Decimal("0"),
        financing_cost_r=Decimal("0"),
    )
    assert compute_total_execution_cost_r(record) == Decimal("0")


# --- compute_execution_efficiency_pct / compute_edge_retained_pct --------------


def test_execution_efficiency_pct() -> None:
    assert compute_execution_efficiency_pct(
        net_r=Decimal("1"), expected_edge_r=Decimal("2")
    ) == Decimal("50")


def test_execution_efficiency_pct_none_without_expected_edge() -> None:
    assert (
        compute_execution_efficiency_pct(net_r=Decimal("1"), expected_edge_r=None)
        is None
    )


def test_execution_efficiency_pct_none_when_expected_edge_is_zero() -> None:
    assert (
        compute_execution_efficiency_pct(
            net_r=Decimal("1"), expected_edge_r=Decimal("0")
        )
        is None
    )


def test_edge_retained_pct() -> None:
    assert compute_edge_retained_pct(
        net_r=Decimal("1"), gross_r=Decimal("2")
    ) == Decimal("50")


def test_edge_retained_pct_none_when_gross_r_is_zero() -> None:
    assert compute_edge_retained_pct(net_r=Decimal("1"), gross_r=Decimal("0")) is None


def test_edge_retained_pct_can_exceed_100_when_costs_worsen_a_loss() -> None:
    """A losing trade made worse by costs: `net_r` more negative than
    `gross_r` yields a ratio > 100%, an honest, non-fabricated
    consequence of the plain division formula, not special-cased."""
    result = compute_edge_retained_pct(net_r=Decimal("-1.2"), gross_r=Decimal("-1"))
    assert result == Decimal("120")


# --- compute_execution_attribution (full assembly) -----------------------------


def test_execution_attribution_assembles_every_field() -> None:
    record = _record(
        direction="long",
        net_r=Decimal("1"),
        risk_per_unit=Decimal("10"),
        expected_entry=Decimal("2000"),
        actual_entry=Decimal("2000.5"),
        expected_exit=Decimal("2020"),
        actual_exit=Decimal("2019"),
        spread_cost_r=Decimal("0.03"),
        slippage_cost_r=Decimal("0.01"),
        commission_cost_r=Decimal("0.02"),
    )
    attribution = compute_execution_attribution(record)
    assert attribution.trade_reference == "t1"
    assert attribution.expected_entry == Decimal("2000")
    assert attribution.actual_entry == Decimal("2000.5")
    assert attribution.expected_exit == Decimal("2020")
    assert attribution.actual_exit == Decimal("2019")
    assert attribution.expected_edge_r == Decimal("2")
    assert attribution.gross_r == Decimal("1.02")
    assert attribution.net_r == Decimal("1")
    assert attribution.spread_cost_r == Decimal("0.03")
    assert attribution.slippage_cost_r == Decimal("0.01")
    assert attribution.commission_cost_r == Decimal("0.02")
    assert attribution.financing_cost_r is None
    assert attribution.total_execution_cost_r == Decimal("0.06")
    assert attribution.execution_efficiency_pct == Decimal("50")


def test_execution_attribution_on_empty_cost_record_never_raises() -> None:
    record = _record()
    attribution = compute_execution_attribution(record)
    assert attribution.gross_r == record.net_r
    assert attribution.total_execution_cost_r is None
    assert attribution.execution_efficiency_pct is None
    # gross_r == net_r == 1 (no commission/financing to add back), so
    # edge_retained_pct is honestly computable (100%) -- only
    # `execution_efficiency_pct` needs an expected-price anchor this
    # record does not supply.
    assert attribution.edge_retained_pct == Decimal("100")


def test_execution_attribution_on_zero_net_r_record_never_raises() -> None:
    """`gross_r == net_r == 0` when no cost is known — `edge_retained_
    pct` becomes genuinely undefined (division by zero), not a crash."""
    record = _record(net_r=Decimal("0"))
    attribution = compute_execution_attribution(record)
    assert attribution.gross_r == Decimal("0")
    assert attribution.edge_retained_pct is None
