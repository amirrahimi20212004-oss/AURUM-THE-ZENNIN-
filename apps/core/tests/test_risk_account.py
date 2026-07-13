"""`risk.account` — `docs/08` data model validation and derived
properties. Pure, no database required.
"""

from datetime import UTC, datetime

import pytest
from aurum_contracts import DecimalValue

from aurum_core.risk.account import (
    AccountState,
    CostAssumptions,
    InstrumentMetadata,
    OpenExposure,
    PortfolioState,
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


def test_account_state_free_margin_is_equity_minus_used_margin() -> None:
    account = _account(
        account_equity=DecimalValue.from_str("100000.00"),
        used_margin=DecimalValue.from_str("4000.00"),
    )
    assert account.free_margin.as_decimal_string() == "96000.00"


def test_account_state_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="as_of"):
        _account(as_of=datetime(2026, 1, 5, 12, 0))


def test_account_state_rejects_invalid_trading_state() -> None:
    with pytest.raises(ValueError, match="trading_state"):
        _account(trading_state="on_fire")


def test_instrument_metadata_tick_value_is_tick_size_times_contract_size() -> None:
    instrument = _instrument()
    assert instrument.tick_value.as_decimal_string() == "1.00"


def test_instrument_metadata_rejects_max_below_min() -> None:
    with pytest.raises(ValueError, match="max_size"):
        _instrument(
            min_size=DecimalValue.from_str("1"), max_size=DecimalValue.from_str("0.5")
        )


@pytest.mark.parametrize(
    "field_name",
    [
        "contract_size",
        "tick_size",
        "min_size",
        "size_increment",
        "margin_requirement_rate",
    ],
)
def test_instrument_metadata_rejects_non_positive_fields(field_name: str) -> None:
    with pytest.raises(ValueError):
        _instrument(**{field_name: DecimalValue.from_str("0")})


def _exposure(**overrides: object) -> OpenExposure:
    base: dict[str, object] = {
        "strategy_id": "trend-pullback",
        "direction": "long",
        "instrument": "XAU/USD",
        "approved_cash_risk": DecimalValue.from_str("250.00"),
        "opened_at": _NOW,
    }
    base.update(overrides)
    return OpenExposure(**base)  # type: ignore[arg-type]


def _portfolio(**overrides: object) -> PortfolioState:
    base: dict[str, object] = {
        "as_of": _NOW,
        "open_positions": (),
        "weekly_start_equity": DecimalValue.from_str("100000.00"),
        "weekly_realised_pnl": DecimalValue.from_str("0.00"),
        "full_risk_losses_today": 0,
    }
    base.update(overrides)
    return PortfolioState(**base)  # type: ignore[arg-type]


def test_portfolio_state_total_open_cash_risk_sums_all_positions() -> None:
    portfolio = _portfolio(
        open_positions=(
            _exposure(approved_cash_risk=DecimalValue.from_str("250.00")),
            _exposure(
                strategy_id="opening-drive",
                direction="short",
                approved_cash_risk=DecimalValue.from_str("100.00"),
            ),
        )
    )
    assert portfolio.total_open_cash_risk.as_decimal_string() == "350.00"
    assert portfolio.position_count == 2


def test_portfolio_state_group_sums_filter_correctly() -> None:
    portfolio = _portfolio(
        open_positions=(
            _exposure(strategy_id="a", direction="long", instrument="XAU/USD"),
            _exposure(strategy_id="b", direction="short", instrument="XAU/USD"),
        )
    )
    assert portfolio.open_cash_risk_by_strategy("a").as_decimal_string() == "250.00"
    assert portfolio.open_cash_risk_by_strategy("c").as_decimal_string() == "0.00"
    assert portfolio.open_cash_risk_by_direction("long").as_decimal_string() == "250.00"
    assert (
        portfolio.open_cash_risk_by_instrument("XAU/USD").as_decimal_string()
        == "500.00"
    )


def test_portfolio_state_has_duplicate_exposure() -> None:
    portfolio = _portfolio(
        open_positions=(_exposure(strategy_id="a", direction="long"),)
    )
    assert portfolio.has_duplicate_exposure(
        strategy_id="a", direction="long", instrument="XAU/USD"
    )
    assert not portfolio.has_duplicate_exposure(
        strategy_id="a", direction="short", instrument="XAU/USD"
    )


def test_cost_assumptions_rejects_both_commission_modes() -> None:
    with pytest.raises(ValueError, match="mutually exclusive"):
        CostAssumptions(
            spread=DecimalValue.from_str("0.02"),
            slippage=DecimalValue.from_str("0.01"),
            as_of=_NOW,
            commission_flat=DecimalValue.from_str("1"),
            commission_rate=DecimalValue.from_str("0.01"),
        )
