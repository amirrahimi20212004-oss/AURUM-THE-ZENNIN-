"""`risk.sizing` — `docs/09` §5 deterministic sizing arithmetic. Pure,
no database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

from aurum_core.risk.account import AccountState, CostAssumptions, InstrumentMetadata
from aurum_core.risk.sizing import (
    cash_risk,
    effective_loss,
    estimated_execution_cost,
    floor_to_increment,
    margin_requirement,
    normalize_position_size,
    raw_position_size,
    riskable_equity,
    round_trip_price_adjustment,
    stop_distance,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _account(**overrides: object) -> AccountState:
    base: dict[str, object] = {
        "account_id": "acct-1",
        "account_currency": "USD",
        "account_balance": DecimalValue.from_str("100000.00"),
        "account_equity": DecimalValue.from_str("100000.00"),
        "unrealised_pnl": DecimalValue.from_str("0.00"),
        "realised_pnl_today": DecimalValue.from_str("0.00"),
        "daily_start_equity": DecimalValue.from_str("100000.00"),
        "used_margin": DecimalValue.from_str("0.00"),
        "leverage": DecimalValue.from_str("20"),
        "trading_state": "active",
        "as_of": _NOW,
    }
    base.update(overrides)
    return AccountState(**base)  # type: ignore[arg-type]


def _instrument(**overrides: object) -> InstrumentMetadata:
    base: dict[str, object] = {
        "instrument": "XAU/USD",
        "contract_size": DecimalValue.from_str("100"),
        "tick_size": DecimalValue.from_str("0.01"),
        "min_size": DecimalValue.from_str("0.01"),
        "max_size": DecimalValue.from_str("50"),
        "size_increment": DecimalValue.from_str("0.01"),
        "margin_requirement_rate": DecimalValue.from_str("0.05"),
    }
    base.update(overrides)
    return InstrumentMetadata(**base)  # type: ignore[arg-type]


def _cost(**overrides: object) -> CostAssumptions:
    base: dict[str, object] = {
        "spread": DecimalValue.from_str("0.02"),
        "slippage": DecimalValue.from_str("0.01"),
        "as_of": _NOW,
    }
    base.update(overrides)
    return CostAssumptions(**base)  # type: ignore[arg-type]


def test_riskable_equity_is_the_lower_of_balance_and_equity() -> None:
    assert riskable_equity(
        _account(
            account_balance=DecimalValue.from_str("100000.00"),
            account_equity=DecimalValue.from_str("99000.00"),
        )
    ) == Decimal("99000.00")
    assert riskable_equity(
        _account(
            account_balance=DecimalValue.from_str("100000.00"),
            account_equity=DecimalValue.from_str("101000.00"),
        )
    ) == Decimal("100000.00")


def test_cash_risk_is_equity_times_fraction() -> None:
    assert cash_risk(
        riskable_equity=Decimal("100000"), risk_fraction=Decimal("0.0025")
    ) == Decimal("250.00000")


def test_stop_distance_is_absolute_difference() -> None:
    assert stop_distance(
        entry_price=Decimal("1900.00"), stop_price=Decimal("1895.00")
    ) == Decimal("5.00")
    assert stop_distance(
        entry_price=Decimal("1895.00"), stop_price=Decimal("1900.00")
    ) == Decimal("5.00")


def test_round_trip_price_adjustment_is_spread_plus_twice_slippage() -> None:
    adjustment = round_trip_price_adjustment(
        _cost(
            spread=DecimalValue.from_str("0.10"), slippage=DecimalValue.from_str("0.05")
        )
    )
    assert adjustment == Decimal("0.20")


def test_effective_loss_rate_mode_scales_effective_loss_per_unit() -> None:
    result = effective_loss(
        stop_distance=Decimal("5"),
        round_trip_price_adjustment=Decimal("0.04"),
        cash_risk=Decimal("250"),
        cost_assumptions=_cost(commission_rate=DecimalValue.from_str("0.01")),
    )
    assert result is not None
    assert result.effective_loss_per_unit == Decimal("5.04") * Decimal("1.01")
    assert result.usable_cash_risk == Decimal("250")


def test_effective_loss_flat_mode_reserves_commission_from_cash_risk() -> None:
    result = effective_loss(
        stop_distance=Decimal("5"),
        round_trip_price_adjustment=Decimal("0.04"),
        cash_risk=Decimal("250"),
        cost_assumptions=_cost(commission_flat=DecimalValue.from_str("10")),
    )
    assert result is not None
    assert result.usable_cash_risk == Decimal("240")
    assert result.effective_loss_per_unit == Decimal("5.04")


def test_effective_loss_returns_none_when_flat_commission_exceeds_cash_risk() -> None:
    result = effective_loss(
        stop_distance=Decimal("5"),
        round_trip_price_adjustment=Decimal("0.04"),
        cash_risk=Decimal("250"),
        cost_assumptions=_cost(commission_flat=DecimalValue.from_str("500")),
    )
    assert result is None


def test_raw_position_size_divides_usable_cash_risk_by_notional_loss() -> None:
    size = raw_position_size(
        usable_cash_risk=Decimal("250"),
        effective_loss_per_unit=Decimal("5.04"),
        contract_size=Decimal("100"),
    )
    assert size == Decimal("250") / (Decimal("5.04") * Decimal("100"))


@pytest.mark.parametrize(
    ("value", "increment", "expected"),
    [
        (Decimal("0.496"), Decimal("0.01"), Decimal("0.49")),
        (Decimal("0.499999"), Decimal("0.01"), Decimal("0.49")),
        (Decimal("0.5"), Decimal("0.01"), Decimal("0.50")),
        (Decimal("0.009"), Decimal("0.01"), Decimal("0.00")),
    ],
)
def test_floor_to_increment_never_rounds_up(
    value: Decimal, increment: Decimal, expected: Decimal
) -> None:
    assert floor_to_increment(value, increment) == expected


def test_floor_to_increment_rejects_non_positive_increment() -> None:
    with pytest.raises(ValueError, match="increment"):
        floor_to_increment(Decimal("1"), Decimal("0"))


def test_normalize_position_size_uses_instrument_increment() -> None:
    assert normalize_position_size(
        Decimal("0.4960317460317460317460317460"), instrument=_instrument()
    ) == Decimal("0.49")


def test_margin_requirement_formula() -> None:
    requirement = margin_requirement(
        normalized_size=Decimal("0.49"),
        instrument=_instrument(),
        entry_price=Decimal("1900.00"),
    )
    assert requirement == Decimal("0.49") * Decimal("100") * Decimal(
        "1900.00"
    ) * Decimal("0.05")


def test_estimated_execution_cost_rate_mode_includes_commission() -> None:
    cost = estimated_execution_cost(
        normalized_size=Decimal("0.49"),
        instrument=_instrument(),
        round_trip_price_adjustment=Decimal("0.04"),
        stop_distance=Decimal("5"),
        cost_assumptions=_cost(commission_rate=DecimalValue.from_str("0.01")),
    )
    notional = Decimal("0.49") * Decimal("100")
    expected = notional * Decimal("0.04") + notional * Decimal("5") * Decimal("0.01")
    assert cost == expected


def test_estimated_execution_cost_flat_mode_includes_flat_fee() -> None:
    cost = estimated_execution_cost(
        normalized_size=Decimal("0.49"),
        instrument=_instrument(),
        round_trip_price_adjustment=Decimal("0.04"),
        stop_distance=Decimal("5"),
        cost_assumptions=_cost(commission_flat=DecimalValue.from_str("10")),
    )
    notional = Decimal("0.49") * Decimal("100")
    assert cost == notional * Decimal("0.04") + Decimal("10")
