"""Aggressor inference from a venue's `side` field (M92 Part 7).

Coinbase reports `side` as the side of the RESTING (maker) order, not the
aggressor. Taking it at face value inverts signed volume, delta and CVD — every
order-flow quantity flips sign, and an inverted CVD looks entirely plausible on
a chart. Nothing fails; the numbers are just backwards.

So the mapping is stated explicitly here, and `verify_maker_side_semantics`
re-derives it from data so it can be checked rather than trusted.

    side="sell"  the resting order was a sell, lifted by an aggressive BUYER
    side="buy"   the resting order was a buy,  hit by an aggressive SELLER

MEASURING THIS CORRECTLY IS SUBTLE, and getting it wrong inverts the answer.
The question is: *did this trade tick the price up or down?* — so a trade's side
is paired with the move **into** that trade, `price[i] - price[i-1]`, on a
series sorted oldest-first.

Two wrong pairings both produce a clean-looking but inverted result:

  - pairing a trade's side with the move that FOLLOWS it (the next trade's tick)
  - leaving the series in Coinbase's native newest-first order

Measured on 6,000 live BTC-USD trades, 2026-09-12:

    correct pairing      side="sell" -> uptick 89.5%,  side="buy" -> uptick 27.7%
    side vs next move    side="sell" -> uptick 14.7%,  side="buy" -> uptick 85.0%
    newest-first order   side="sell" -> uptick 85.3%,  side="buy" -> uptick 15.0%

The last one is the dangerous coincidence: reversing the order flips both the
pairing and the sign of the move, which roughly cancels and yields a number that
looks correct. `verify_maker_side_semantics` therefore asserts the input is
sorted before measuring anything.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import pairwise
from typing import Any


class Aggressor(StrEnum):
    """Who crossed the spread."""

    BUY = "buy"
    SELL = "sell"


MAKER_SIDE_TO_AGGRESSOR: dict[str, Aggressor] = {
    "sell": Aggressor.BUY,
    "buy": Aggressor.SELL,
}
"""Coinbase `side` (maker) -> aggressor. Inverted on purpose. See module docstring."""


def aggressor_from_maker_side(side: str) -> Aggressor:
    """Map a venue maker-side string to the aggressor that crossed the spread."""
    try:
        return MAKER_SIDE_TO_AGGRESSOR[side.lower()]
    except KeyError:
        raise ValueError(
            f"unknown maker side {side!r}; expected 'buy' or 'sell'. "
            f"The venue may have changed its schema — do not guess a mapping."
        ) from None


@dataclass(frozen=True, slots=True)
class SemanticsCheck:
    """Result of re-deriving the maker-side convention from trade data."""

    trades: int
    ticks: int
    sell_uptick_rate: float
    buy_uptick_rate: float

    @property
    def separation(self) -> float:
        """How far apart the two rates are. The robust statistic of the pair."""
        return self.sell_uptick_rate - self.buy_uptick_rate

    @property
    def consistent_with_maker_side(self) -> bool:
        return self.separation > 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "trades": self.trades,
            "ticks": self.ticks,
            "sell_uptick_rate": self.sell_uptick_rate,
            "buy_uptick_rate": self.buy_uptick_rate,
            "separation": self.separation,
            "consistent_with_maker_side": self.consistent_with_maker_side,
        }


def verify_maker_side_semantics(
    trades: Sequence[dict[str, Any]],
    *,
    price_key: str = "price",
    side_key: str = "side",
    sequence_key: str = "trade_id",
) -> SemanticsCheck:
    """Re-derive the maker-side convention from a trade sequence alone.

    Uses no external price and no reference to any other venue: only whether a
    trade's own side goes with the tick it made. Requires the input to be sorted
    oldest-first and raises if it is not, because the reversed order yields a
    plausible-looking inverted answer.
    """
    if len(trades) < 2:
        raise ValueError("need at least two trades to measure a tick")

    seq = [t[sequence_key] for t in trades]
    if any(b < a for a, b in pairwise(seq)):
        raise ValueError(
            f"trades must be sorted oldest-first by {sequence_key!r}. "
            f"Coinbase returns newest-first, and measuring in that order "
            f"produces an inverted result that looks correct."
        )

    up = {"buy": 0, "sell": 0}
    total = {"buy": 0, "sell": 0}
    for prev, cur in pairwise(trades):
        p0 = float(prev[price_key])
        p1 = float(cur[price_key])
        if p1 == p0:
            continue
        side = str(cur[side_key]).lower()
        if side not in total:
            raise ValueError(f"unknown maker side {side!r} in trade {cur!r}")
        total[side] += 1
        if p1 > p0:
            up[side] += 1

    return SemanticsCheck(
        trades=len(trades),
        ticks=total["buy"] + total["sell"],
        sell_uptick_rate=up["sell"] / total["sell"] if total["sell"] else float("nan"),
        buy_uptick_rate=up["buy"] / total["buy"] if total["buy"] else float("nan"),
    )
