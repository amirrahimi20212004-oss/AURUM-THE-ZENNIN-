"""Two-pool cyclic DEX arbitrage on Uniswap-V2-type pools (offline, research only).

Cycle: token X --(pool 1)--> token Y --(pool 2)--> token X. Gross profit (in X) = out - in, using exact on-chain
integer arithmetic. The closed-form optimum composes the two pools into one virtual constant-product pool
(a' = a1*a2 / (a2 + g*b1), b' = g*b1*b2 / (a2 + g*b1)); the integer optimum is then refined with exact arithmetic.
Gross profit here is BEFORE gas, builder payment and failure costs (see costs.py).
"""
from __future__ import annotations

import math

from uniswap_v2 import FEE_DEN, FEE_NUM, get_amount_out


def cycle_out(amount_in: int, a1: int, b1: int, a2: int, b2: int) -> int:
    """a1, b1: pool 1 reserves (X in, Y out); a2, b2: pool 2 reserves (Y in, X out)."""
    y = get_amount_out(amount_in, a1, b1)
    if y <= 0:
        return 0
    return get_amount_out(y, a2, b2)


def gross_profit(amount_in: int, a1: int, b1: int, a2: int, b2: int) -> int:
    return cycle_out(amount_in, a1, b1, a2, b2) - amount_in


def optimal_input_closed_form(a1: int, b1: int, a2: int, b2: int, fee_num: int = FEE_NUM, fee_den: int = FEE_DEN) -> float:
    """Real-valued optimum; 0 if the cycle is unprofitable even at the margin (g^2 * b1*b2 <= a1*a2)."""
    g = fee_num / fee_den
    ap = a1 * a2 / (a2 + g * b1)
    bp = g * b1 * b2 / (a2 + g * b1)
    x = (math.sqrt(g * ap * bp) - ap) / g
    return max(0.0, x)


def optimal_input(a1: int, b1: int, a2: int, b2: int, window: int = 64):
    """Integer optimum near the closed form (exact arithmetic). Returns (amount_in, gross_profit) or (0, 0)."""
    x0 = int(optimal_input_closed_form(a1, b1, a2, b2))
    if x0 <= 0:
        return 0, 0
    best = (0, 0)
    step = max(1, x0 // 10_000)
    for x in range(max(1, x0 - window * step), x0 + window * step + 1, step):
        p = gross_profit(x, a1, b1, a2, b2)
        if p > best[1]:
            best = (x, p)
    return best


def profitable_direction(p1: dict, p2: dict):
    """p = {'x': reserve of token X, 'y': reserve of token Y}. Returns the better cycle as
    (label, amount_in_X, gross_profit_X) or None if neither direction is profitable before costs."""
    c1 = optimal_input(p1["x"], p1["y"], p2["y"], p2["x"])      # buy Y in pool 1, sell in pool 2
    c2 = optimal_input(p2["x"], p2["y"], p1["y"], p1["x"])      # buy Y in pool 2, sell in pool 1
    best = max([("1->2", *c1), ("2->1", *c2)], key=lambda t: t[2])
    return best if best[2] > 0 else None
