"""AMEV-1 execution-cost and expected-net model (offline, research only). All values in wei of the profit token's
ETH equivalent unless noted. Nothing here signs, submits or simulates a live transaction.

Net (if included and successful)
    = gross (after DEX fees and slippage, from exact pool math)
    - gas_used_success * (base_fee + priority_fee)
    - builder_payment (coinbase transfer)
    - flash_loan_fee
    - other (e.g. token transfer taxes)
Expected net
    = p_win * net_success
    - p_landed_revert * gas_used_revert * (base_fee + priority_fee)
    (bundle submission with revert protection: p_landed_revert ~ 0; public mempool: > 0)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Costs:
    gas_used_success: int
    gas_used_revert: int
    base_fee: int
    priority_fee: int
    builder_payment: int
    flash_loan_fee: int = 0
    other: int = 0


def net_success(gross: int, c: Costs) -> int:
    return gross - c.gas_used_success * (c.base_fee + c.priority_fee) - c.builder_payment - c.flash_loan_fee - c.other


def expected_net(gross: int, c: Costs, p_win: float, p_landed_revert: float) -> float:
    if not (0 <= p_win <= 1 and 0 <= p_landed_revert <= 1 and p_win + p_landed_revert <= 1):
        raise ValueError("probabilities must be valid")
    return p_win * net_success(gross, c) - p_landed_revert * c.gas_used_revert * (c.base_fee + c.priority_fee)


def outbid_upper_bound(entrant_gross: int, winner_builder_payment: int, entrant_gas_used: int, base_fee: int,
                       epsilon: int) -> int:
    """Entrant 'replicate-and-outbid' bound for an opportunity a historical searcher actually captured:
    to win a first-price builder auction the entrant must pay more than the winner did (winner_builder_payment =
    coinbase transfer + priority fee * gas). Optimistic: assumes the winner would not raise its bid, the entrant
    detects in time, and builders rank purely by payment. A non-positive bound means no entrant profit is possible."""
    return entrant_gross - (winner_builder_payment + epsilon) - entrant_gas_used * base_fee


def stressed(c: Costs, gas_mult: float = 1.0, competition_share: float | None = None, gross: int | None = None) -> Costs:
    """Stress: scale the base fee, and/or set the builder payment to a share of gross (competition)."""
    bp = c.builder_payment if competition_share is None else int(competition_share * (gross or 0))
    return Costs(c.gas_used_success, c.gas_used_revert, int(c.base_fee * gas_mult), c.priority_fee, bp, c.flash_loan_fee, c.other)


def max_drawdown(daily_net: list[float]) -> float:
    """Largest peak-to-trough decline of the cumulative daily-net path (>= 0)."""
    peak, cum, mdd = 0.0, 0.0, 0.0
    for x in daily_net:
        cum += x
        peak = max(peak, cum)
        mdd = max(mdd, peak - cum)
    return mdd
