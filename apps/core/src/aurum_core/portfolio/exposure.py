"""Exposure calculation (`docs/42` §4, PIE-02) -- net/gross exposure by
instrument and direction over a caller-supplied set of open positions.
Reuses `risk.OpenExposure` directly rather than defining a second,
duplicate "one open position" shape (`docs/08` §5's own type) --
`portfolio` never tracks position lifecycle itself, exactly like `risk`
never does either; every position here is an explicit input a caller
already has in hand.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.risk import OpenExposure

_CURRENCY_SCALE = 2


@dataclass(frozen=True, slots=True, kw_only=True)
class ExposureBreakdown:
    total_gross_cash_risk: DecimalValue
    cash_risk_by_instrument: dict[str, DecimalValue]
    cash_risk_by_direction: dict[str, DecimalValue]
    position_count: int


def compute_exposure(positions: tuple[OpenExposure, ...]) -> ExposureBreakdown:
    """`docs/42` §4. A pure reduction over `positions` -- reports only;
    no veto, no enforcement (PIE-11 is out of scope this milestone)."""
    total = sum((p.approved_cash_risk.to_decimal() for p in positions), Decimal(0))

    by_instrument: dict[str, Decimal] = {}
    by_direction: dict[str, Decimal] = {}
    for position in positions:
        by_instrument[position.instrument] = (
            by_instrument.get(position.instrument, Decimal(0))
            + position.approved_cash_risk.to_decimal()
        )
        by_direction[position.direction] = (
            by_direction.get(position.direction, Decimal(0))
            + position.approved_cash_risk.to_decimal()
        )

    return ExposureBreakdown(
        total_gross_cash_risk=DecimalValue.from_decimal(total, scale=_CURRENCY_SCALE),
        cash_risk_by_instrument={
            k: DecimalValue.from_decimal(v, scale=_CURRENCY_SCALE)
            for k, v in by_instrument.items()
        },
        cash_risk_by_direction={
            k: DecimalValue.from_decimal(v, scale=_CURRENCY_SCALE)
            for k, v in by_direction.items()
        },
        position_count=len(positions),
    )
