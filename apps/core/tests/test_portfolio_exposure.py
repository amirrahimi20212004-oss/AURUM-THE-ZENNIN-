"""`portfolio.exposure` tests -- pure functions over caller-supplied
`risk.OpenExposure` positions, no database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.portfolio.exposure import compute_exposure
from aurum_core.risk import OpenExposure


def _position(
    *, strategy_id: str, direction: str, instrument: str, cash_risk: str
) -> OpenExposure:
    return OpenExposure(
        strategy_id=strategy_id,
        direction=direction,  # type: ignore[arg-type]
        instrument=instrument,
        approved_cash_risk=DecimalValue.from_str(cash_risk),
        opened_at=datetime.now(UTC),
    )


def test_no_positions_yields_zero_exposure() -> None:
    breakdown = compute_exposure(())
    assert breakdown.total_gross_cash_risk.to_decimal() == Decimal(0)
    assert breakdown.position_count == 0
    assert breakdown.cash_risk_by_instrument == {}


def test_single_position_exposure() -> None:
    positions = (
        _position(
            strategy_id="s1", direction="long", instrument="XAU/USD", cash_risk="25.00"
        ),
    )
    breakdown = compute_exposure(positions)
    assert breakdown.total_gross_cash_risk.to_decimal() == Decimal("25.00")
    assert breakdown.cash_risk_by_instrument["XAU/USD"].to_decimal() == Decimal("25.00")
    assert breakdown.cash_risk_by_direction["long"].to_decimal() == Decimal("25.00")
    assert breakdown.position_count == 1


def test_multiple_positions_aggregate_by_instrument_and_direction() -> None:
    positions = (
        _position(
            strategy_id="s1", direction="long", instrument="XAU/USD", cash_risk="25.00"
        ),
        _position(
            strategy_id="s2", direction="short", instrument="XAU/USD", cash_risk="10.00"
        ),
        _position(
            strategy_id="s3", direction="long", instrument="EUR/USD", cash_risk="15.00"
        ),
    )
    breakdown = compute_exposure(positions)
    assert breakdown.total_gross_cash_risk.to_decimal() == Decimal("50.00")
    assert breakdown.cash_risk_by_instrument["XAU/USD"].to_decimal() == Decimal("35.00")
    assert breakdown.cash_risk_by_instrument["EUR/USD"].to_decimal() == Decimal("15.00")
    assert breakdown.cash_risk_by_direction["long"].to_decimal() == Decimal("40.00")
    assert breakdown.cash_risk_by_direction["short"].to_decimal() == Decimal("10.00")
    assert breakdown.position_count == 3
