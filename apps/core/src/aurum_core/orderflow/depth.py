"""L2 depth snapshots and the shape statistics derived from them (M92 Part 8).

Depth cannot be reconstructed after the fact. A trade tape is published and
re-downloadable; the state of the book at 14:03:07 is not. That asymmetry is
the whole reason Part 8 exists, and it is why this module prioritises recording
a faithful snapshot over computing anything clever from it.

No predictive claims.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import pairwise
from typing import Any

Level = tuple[Decimal, Decimal]
"""(price, size) at one book level."""


@dataclass(frozen=True, slots=True)
class DepthSnapshot:
    """One L2 book snapshot, truncated to a fixed number of levels per side.

    `bids` are ordered best (highest) first and `asks` best (lowest) first, and
    the constructor checks it — a book stored in the wrong order yields an
    imbalance of the right magnitude and the wrong sign.
    """

    product: str
    captured_at: datetime
    sequence: int | None
    bids: tuple[Level, ...]
    asks: tuple[Level, ...]

    def __post_init__(self) -> None:
        if self.bids and any(b[0] > a[0] for a, b in pairwise(self.bids)):
            raise ValueError("bids must be ordered best (highest price) first")
        if self.asks and any(b[0] < a[0] for a, b in pairwise(self.asks)):
            raise ValueError("asks must be ordered best (lowest price) first")
        if self.bids and self.asks and self.bids[0][0] >= self.asks[0][0]:
            raise ValueError(
                f"crossed book: best bid {self.bids[0][0]} >= "
                f"best ask {self.asks[0][0]}"
            )

    @classmethod
    def from_coinbase(
        cls,
        product: str,
        payload: dict[str, Any],
        captured_at: datetime,
        *,
        levels: int = 20,
    ) -> DepthSnapshot:
        """Build from a Coinbase `/products/{id}/book?level=2` payload."""

        def side(rows: Sequence[Sequence[Any]]) -> tuple[Level, ...]:
            return tuple(
                (Decimal(str(r[0])), Decimal(str(r[1]))) for r in rows[:levels]
            )

        return cls(
            product=product,
            captured_at=captured_at,
            sequence=payload.get("sequence"),
            bids=side(payload.get("bids", [])),
            asks=side(payload.get("asks", [])),
        )

    @property
    def best_bid(self) -> Decimal | None:
        return self.bids[0][0] if self.bids else None

    @property
    def best_ask(self) -> Decimal | None:
        return self.asks[0][0] if self.asks else None

    @property
    def mid(self) -> Decimal | None:
        if self.best_bid is None or self.best_ask is None:
            return None
        return (self.best_bid + self.best_ask) / 2

    @property
    def spread(self) -> Decimal | None:
        if self.best_bid is None or self.best_ask is None:
            return None
        return self.best_ask - self.best_bid

    def bid_depth(self, levels: int | None = None) -> Decimal:
        return sum((s for _, s in self.bids[:levels]), Decimal(0))

    def ask_depth(self, levels: int | None = None) -> Decimal:
        return sum((s for _, s in self.asks[:levels]), Decimal(0))

    def imbalance(self, levels: int | None = None) -> Decimal | None:
        """(bid - ask) / (bid + ask) over the top `levels`, in [-1, 1]."""
        b = self.bid_depth(levels)
        a = self.ask_depth(levels)
        total = b + a
        return (b - a) / total if total > 0 else None

    def slope(self, side: str, levels: int = 10) -> Decimal | None:
        """Cumulative size per unit of price distance from the mid.

        A steep slope means size sits close to the touch; a shallow one means
        the book thins out fast. Returns None when the mid or the price span is
        undefined.
        """
        mid = self.mid
        if mid is None:
            return None
        rows = self.bids[:levels] if side == "bid" else self.asks[:levels]
        if len(rows) < 2:
            return None
        distance = abs(rows[-1][0] - mid)
        if distance <= 0:
            return None
        return sum((s for _, s in rows), Decimal(0)) / distance

    def as_dict(self) -> dict[str, Any]:
        imbalance = self.imbalance()
        bid_slope = self.slope("bid")
        ask_slope = self.slope("ask")
        return {
            "product": self.product,
            "captured_at": self.captured_at.isoformat(),
            "sequence": self.sequence,
            "best_bid": None if self.best_bid is None else str(self.best_bid),
            "best_ask": None if self.best_ask is None else str(self.best_ask),
            "mid": None if self.mid is None else str(self.mid),
            "spread": None if self.spread is None else str(self.spread),
            "bid_depth": str(self.bid_depth()),
            "ask_depth": str(self.ask_depth()),
            "imbalance": None if imbalance is None else float(imbalance),
            "bid_slope": None if bid_slope is None else float(bid_slope),
            "ask_slope": None if ask_slope is None else float(ask_slope),
            "bids": [[str(p), str(s)] for p, s in self.bids],
            "asks": [[str(p), str(s)] for p, s in self.asks],
        }


def depth_collapse(
    snapshots: Sequence[DepthSnapshot],
    *,
    levels: int | None = None,
) -> list[float | None]:
    """Fractional drop in total top-of-book depth against the previous snapshot.

    0.0 means depth is unchanged, 0.5 means half of it went away, negative means
    it grew. Reported as a measurement; no threshold for what counts as a
    "collapse" is set here, because none has been established.
    """
    out: list[float | None] = [None]
    for prev, cur in pairwise(snapshots):
        before = prev.bid_depth(levels) + prev.ask_depth(levels)
        after = cur.bid_depth(levels) + cur.ask_depth(levels)
        out.append(float((before - after) / before) if before > 0 else None)
    return out
