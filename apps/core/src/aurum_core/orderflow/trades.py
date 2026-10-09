"""Trade-level order flow: signed volume, delta, CVD, trade rate (M92 Part 7).

Every quantity here depends on the aggressor, and the aggressor is NOT the
venue's `side` field — see `semantics`. Getting that mapping wrong silently
inverts all of them, so this module never reads `side` directly; it goes through
`aggressor_from_maker_side`.

No predictive claims. This is accumulation infrastructure: the quantities are
defined and recorded so they exist to study later.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import pairwise
from typing import Any

from aurum_core.orderflow.semantics import Aggressor, aggressor_from_maker_side


@dataclass(frozen=True, slots=True)
class Trade:
    """One executed trade, with the aggressor resolved at construction."""

    trade_id: int
    timestamp: datetime
    price: Decimal
    size: Decimal
    aggressor: Aggressor
    maker_side: str

    @classmethod
    def from_coinbase(cls, row: dict[str, Any]) -> Trade:
        """Build from a Coinbase REST/WebSocket trade payload.

        `size` is stated in base currency (BTC for BTC-USD). Decimal, not float:
        sizes reach 8 decimal places and float accumulation of a running CVD
        drifts.
        """
        ts = row["time"]
        return cls(
            trade_id=int(row["trade_id"]),
            timestamp=(
                ts
                if isinstance(ts, datetime)
                else datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            ),
            price=Decimal(str(row["price"])),
            size=Decimal(str(row["size"])),
            aggressor=aggressor_from_maker_side(str(row["side"])),
            maker_side=str(row["side"]).lower(),
        )

    @property
    def signed_size(self) -> Decimal:
        """Size signed by aggressor: positive when a buyer crossed the spread."""
        return self.size if self.aggressor is Aggressor.BUY else -self.size

    @property
    def notional(self) -> Decimal:
        return self.price * self.size

    @property
    def signed_notional(self) -> Decimal:
        return self.notional if self.aggressor is Aggressor.BUY else -self.notional


@dataclass(frozen=True, slots=True)
class FlowWindow:
    """Aggregated order flow over one interval."""

    start: datetime
    end: datetime
    trades: int
    buy_size: Decimal
    sell_size: Decimal
    buy_notional: Decimal
    sell_notional: Decimal
    first_price: Decimal
    last_price: Decimal

    @property
    def delta(self) -> Decimal:
        """Aggressive buy size minus aggressive sell size."""
        return self.buy_size - self.sell_size

    @property
    def notional_delta(self) -> Decimal:
        return self.buy_notional - self.sell_notional

    @property
    def volume(self) -> Decimal:
        return self.buy_size + self.sell_size

    @property
    def imbalance(self) -> Decimal | None:
        """Delta as a fraction of volume, in [-1, 1]."""
        v = self.volume
        return self.delta / v if v > 0 else None

    @property
    def trade_rate(self) -> float:
        """Trades per second over the window."""
        seconds = (self.end - self.start).total_seconds()
        return self.trades / seconds if seconds > 0 else float("nan")

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "trades": self.trades,
            "buy_size": str(self.buy_size),
            "sell_size": str(self.sell_size),
            "delta": str(self.delta),
            "notional_delta": str(self.notional_delta),
            "volume": str(self.volume),
            "imbalance": None if self.imbalance is None else float(self.imbalance),
            "trade_rate": self.trade_rate,
            "first_price": str(self.first_price),
            "last_price": str(self.last_price),
        }


def aggregate(trades: Sequence[Trade]) -> FlowWindow:
    """Aggregate a contiguous run of trades into one window.

    Requires the run to be sorted oldest-first, for the same reason the
    semantics check does: a reversed series produces plausible, wrong numbers.
    """
    if not trades:
        raise ValueError("cannot aggregate an empty trade run")
    ids = [t.trade_id for t in trades]
    if any(b < a for a, b in pairwise(ids)):
        raise ValueError("trades must be sorted oldest-first by trade_id")

    buy_size = sell_size = Decimal(0)
    buy_notional = sell_notional = Decimal(0)
    for t in trades:
        if t.aggressor is Aggressor.BUY:
            buy_size += t.size
            buy_notional += t.notional
        else:
            sell_size += t.size
            sell_notional += t.notional
    return FlowWindow(
        start=trades[0].timestamp,
        end=trades[-1].timestamp,
        trades=len(trades),
        buy_size=buy_size,
        sell_size=sell_size,
        buy_notional=buy_notional,
        sell_notional=sell_notional,
        first_price=trades[0].price,
        last_price=trades[-1].price,
    )


def cumulative_delta(trades: Iterable[Trade]) -> list[Decimal]:
    """Running CVD: the cumulative sum of aggressor-signed size.

    Decimal throughout, so a long series does not drift the way a float
    accumulation of 8-decimal sizes does.
    """
    out: list[Decimal] = []
    running = Decimal(0)
    for t in trades:
        running += t.signed_size
        out.append(running)
    return out
