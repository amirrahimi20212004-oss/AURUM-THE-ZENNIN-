"""Exact Uniswap-V2 constant-product arithmetic (integer, as in UniswapV2Library / UniswapV2Pair).

Offline and pure: no network, no keys, no transactions. Amounts are integers in token base units.
"""
from __future__ import annotations

FEE_NUM, FEE_DEN = 997, 1000          # 0.30% LP fee


def get_amount_out(amount_in: int, reserve_in: int, reserve_out: int, fee_num: int = FEE_NUM, fee_den: int = FEE_DEN) -> int:
    """UniswapV2Library.getAmountOut (floor division, as on-chain)."""
    if amount_in <= 0:
        raise ValueError("INSUFFICIENT_INPUT_AMOUNT")
    if reserve_in <= 0 or reserve_out <= 0:
        raise ValueError("INSUFFICIENT_LIQUIDITY")
    a = amount_in * fee_num
    return (a * reserve_out) // (reserve_in * fee_den + a)


def get_amount_in(amount_out: int, reserve_in: int, reserve_out: int, fee_num: int = FEE_NUM, fee_den: int = FEE_DEN) -> int:
    """UniswapV2Library.getAmountIn (ceil via +1, as on-chain)."""
    if amount_out <= 0:
        raise ValueError("INSUFFICIENT_OUTPUT_AMOUNT")
    if reserve_in <= 0 or reserve_out <= amount_out:
        raise ValueError("INSUFFICIENT_LIQUIDITY")
    return (reserve_in * amount_out * fee_den) // ((reserve_out - amount_out) * fee_num) + 1


def swap(reserve_in: int, reserve_out: int, amount_in: int):
    """Apply a swap; returns (amount_out, new_reserve_in, new_reserve_out)."""
    out = get_amount_out(amount_in, reserve_in, reserve_out)
    return out, reserve_in + amount_in, reserve_out - out


def spot_price(reserve_in: int, reserve_out: int) -> float:
    """Marginal price of the input token in units of the output token, before fees."""
    return reserve_out / reserve_in
