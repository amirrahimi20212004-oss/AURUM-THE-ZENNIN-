"""`paper.execution` tests (docs/29 §2.2, §3; ADR-0014 Part D): the two
order-acceptance rejection reasons a simulated broker can hit that DOC-11
never had to model (`MARKET_CLOSED`, `STALE_PRICE`), and the
`CostAssumptions` -> `CostModel` structural converter. No database
required — these are pure functions.
"""

from datetime import UTC, datetime, timedelta

from aurum_contracts import DecimalValue

from aurum_core.paper.execution import (
    cost_model_from_assumptions,
    evaluate_order_acceptance,
)
from aurum_core.risk.account import CostAssumptions

# 2026-01-08 is a Thursday (a normal trading day).
_THURSDAY = datetime(2026, 1, 8, 12, 0, tzinfo=UTC)
# 2026-01-10 is a Saturday (weekend closure, docs/07 §2/§3).
_SATURDAY = datetime(2026, 1, 10, 12, 0, tzinfo=UTC)


def test_evaluate_order_acceptance_accepts_a_fresh_weekday_order() -> None:
    result = evaluate_order_acceptance(
        evaluation_time=_THURSDAY,
        last_known_candle_close_time=_THURSDAY - timedelta(seconds=10),
        max_staleness_seconds=600,
    )
    assert result is None


def test_evaluate_order_acceptance_rejects_weekend_closure() -> None:
    result = evaluate_order_acceptance(
        evaluation_time=_SATURDAY,
        last_known_candle_close_time=_SATURDAY,
        max_staleness_seconds=600,
    )
    assert result == "MARKET_CLOSED"


def test_evaluate_order_acceptance_rejects_when_no_candle_has_ever_arrived() -> None:
    result = evaluate_order_acceptance(
        evaluation_time=_THURSDAY,
        last_known_candle_close_time=None,
        max_staleness_seconds=600,
    )
    assert result == "STALE_PRICE"


def test_evaluate_order_acceptance_rejects_a_stale_last_known_price() -> None:
    result = evaluate_order_acceptance(
        evaluation_time=_THURSDAY,
        last_known_candle_close_time=_THURSDAY - timedelta(hours=2),
        max_staleness_seconds=600,
    )
    assert result == "STALE_PRICE"


def test_evaluate_order_acceptance_market_closed_takes_priority_over_staleness() -> (
    None
):
    """docs/29 §2.2's checks run in order — a weekend order is
    `MARKET_CLOSED` even when the price is also stale, never a
    misleading `STALE_PRICE` reason for a day the market wasn't even
    open."""
    result = evaluate_order_acceptance(
        evaluation_time=_SATURDAY,
        last_known_candle_close_time=None,
        max_staleness_seconds=600,
    )
    assert result == "MARKET_CLOSED"


def test_evaluate_order_acceptance_boundary_exactly_at_max_staleness_is_accepted() -> (
    None
):
    result = evaluate_order_acceptance(
        evaluation_time=_THURSDAY,
        last_known_candle_close_time=_THURSDAY - timedelta(seconds=600),
        max_staleness_seconds=600,
    )
    assert result is None


def test_cost_model_from_assumptions_preserves_every_field() -> None:
    cost_assumptions = CostAssumptions(
        spread=DecimalValue.from_str("0.30"),
        slippage=DecimalValue.from_str("0.10"),
        as_of=_THURSDAY,
        commission_flat=DecimalValue.from_str("2.00"),
    )
    cost_model = cost_model_from_assumptions(cost_assumptions)
    assert cost_model.spread.to_decimal() == cost_assumptions.spread.to_decimal()
    assert cost_model.slippage.to_decimal() == cost_assumptions.slippage.to_decimal()
    assert cost_model.commission_flat is not None
    assert (
        cost_model.commission_flat.to_decimal()
        == cost_assumptions.commission_flat.to_decimal()  # type: ignore[union-attr]
    )
    assert cost_model.commission_rate is None


def test_cost_model_from_assumptions_supports_commission_rate_mode() -> None:
    cost_assumptions = CostAssumptions(
        spread=DecimalValue.from_str("0.30"),
        slippage=DecimalValue.from_str("0.10"),
        as_of=_THURSDAY,
        commission_rate=DecimalValue.from_str("0.0001"),
    )
    cost_model = cost_model_from_assumptions(cost_assumptions)
    assert cost_model.commission_flat is None
    assert cost_model.commission_rate is not None
