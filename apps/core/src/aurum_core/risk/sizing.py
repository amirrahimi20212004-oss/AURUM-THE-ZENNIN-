"""Deterministic position-sizing arithmetic (`docs/09` §5). Pure
`Decimal` functions — no `float`, ever (ADR-0003/ADR-0010). Every
rounding step favours the account, never the trader: sizes always round
down, cost is always reserved *before* sizing, never after.
"""

from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from aurum_contracts import DecimalValue

from aurum_core.risk.account import AccountState, CostAssumptions, InstrumentMetadata

CASH_SCALE = 2
"""Scale for every derived currency amount this module returns —
matches `docs/08`'s two-decimal-place currency convention."""


def riskable_equity(account_state: AccountState) -> Decimal:
    """`docs/09` §5.1: the lower of balance/equity — never assumes
    unrealised gains are safely spendable risk budget."""
    return min(
        account_state.account_balance.to_decimal(),
        account_state.account_equity.to_decimal(),
    )


def cash_risk(*, riskable_equity: Decimal, risk_fraction: Decimal) -> Decimal:
    """`docs/09` §5.2."""
    return riskable_equity * risk_fraction


def stop_distance(*, entry_price: Decimal, stop_price: Decimal) -> Decimal:
    """`docs/09` §5.2."""
    return abs(entry_price - stop_price)


def round_trip_price_adjustment(cost_assumptions: CostAssumptions) -> Decimal:
    """`docs/09` §5.3: entry pays spread + slippage, exit pays slippage
    again — mirrors `research.execution`'s existing fill-cost shape."""
    return (
        cost_assumptions.spread.to_decimal()
        + 2 * cost_assumptions.slippage.to_decimal()
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class EffectiveLoss:
    effective_loss_per_unit: Decimal
    usable_cash_risk: Decimal


def effective_loss(
    *,
    stop_distance: Decimal,
    round_trip_price_adjustment: Decimal,
    cash_risk: Decimal,
    cost_assumptions: CostAssumptions,
) -> EffectiveLoss | None:
    """`docs/09` §5.3. Returns `None` when a flat commission alone
    consumes the entire cash-risk budget (`usable_cash_risk <= 0`) —
    the caller must veto `COST_DATA_MISSING`, never size against a
    non-positive budget."""
    base = stop_distance + round_trip_price_adjustment
    if cost_assumptions.commission_rate is not None:
        return EffectiveLoss(
            effective_loss_per_unit=base
            * (Decimal(1) + cost_assumptions.commission_rate.to_decimal()),
            usable_cash_risk=cash_risk,
        )
    if cost_assumptions.commission_flat is not None:
        usable = cash_risk - cost_assumptions.commission_flat.to_decimal()
        if usable <= 0:
            return None
        return EffectiveLoss(effective_loss_per_unit=base, usable_cash_risk=usable)
    return EffectiveLoss(effective_loss_per_unit=base, usable_cash_risk=cash_risk)


def raw_position_size(
    *,
    usable_cash_risk: Decimal,
    effective_loss_per_unit: Decimal,
    contract_size: Decimal,
) -> Decimal:
    """`docs/09` §5.4. `effective_loss_per_unit` is guaranteed positive
    by the caller's own `STOP_DISTANCE_TOO_SMALL` check (§5.2) before
    this is ever called — never divides by zero silently."""
    return usable_cash_risk / (effective_loss_per_unit * contract_size)


def floor_to_increment(value: Decimal, increment: Decimal) -> Decimal:
    """Rounds `value` down to the nearest multiple of `increment` —
    never up (`docs/09` §5.4: "never rounded up to the minimum — that
    would silently exceed the approved cash risk")."""
    if increment <= 0:
        raise ValueError("increment must be positive")
    steps = (value / increment).to_integral_value(rounding=ROUND_DOWN)
    return steps * increment


def normalize_position_size(
    raw_size: Decimal, *, instrument: InstrumentMetadata
) -> Decimal:
    """`docs/09` §5.4."""
    return floor_to_increment(raw_size, instrument.size_increment.to_decimal())


def margin_requirement(
    *, normalized_size: Decimal, instrument: InstrumentMetadata, entry_price: Decimal
) -> Decimal:
    """`docs/09` §5.4."""
    return (
        normalized_size
        * instrument.contract_size.to_decimal()
        * entry_price
        * instrument.margin_requirement_rate.to_decimal()
    )


def estimated_execution_cost(
    *,
    normalized_size: Decimal,
    instrument: InstrumentMetadata,
    round_trip_price_adjustment: Decimal,
    stop_distance: Decimal,
    cost_assumptions: CostAssumptions,
) -> Decimal:
    """`docs/09` §5.6."""
    notional_units = normalized_size * instrument.contract_size.to_decimal()
    cost = notional_units * round_trip_price_adjustment
    if cost_assumptions.commission_flat is not None:
        cost += cost_assumptions.commission_flat.to_decimal()
    elif cost_assumptions.commission_rate is not None:
        cost += (
            notional_units
            * stop_distance
            * cost_assumptions.commission_rate.to_decimal()
        )
    return cost


def to_cash_decimal_value(value: Decimal) -> DecimalValue:
    return DecimalValue.from_decimal(value, scale=CASH_SCALE)
