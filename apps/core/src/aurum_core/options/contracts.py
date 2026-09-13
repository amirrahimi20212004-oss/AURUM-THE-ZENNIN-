"""OCC option symbol parsing and the contract record (M92 Part 9).

An OCC-style ticker packs four fields into one string:

    GLD260911C00205000
    |__|______||_______
     |    |    |    |
     |    |    |    strike * 1000, zero-padded to 8 digits
     |    |    C call / P put
     |    YYMMDD expiry
     underlying (variable length)

Parsing it is the only way to recover strike and expiry from the CBOE feed,
which does not repeat them as separate fields.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

_OCC = re.compile(
    r"^(?P<root>[A-Z0-9.\-]{1,6}?)(?P<ymd>\d{6})(?P<cp>[CP])(?P<strike>\d{8})$"
)


@dataclass(frozen=True, slots=True)
class OptionContract:
    """One option contract as recorded. No derived quantities live here."""

    ticker: str
    underlying: str
    expiry: date
    strike: Decimal
    is_call: bool
    open_interest: float
    volume: float
    bid: float | None
    ask: float | None
    bid_size: float | None
    ask_size: float | None
    delta: float | None
    gamma: float | None
    iv: float | None

    @property
    def right(self) -> str:
        return "call" if self.is_call else "put"

    @classmethod
    def parse_ticker(cls, ticker: str) -> tuple[str, date, Decimal, bool]:
        m = _OCC.match(ticker.strip().upper())
        if not m:
            raise ValueError(f"not an OCC option symbol: {ticker!r}")
        ymd = m.group("ymd")
        return (
            m.group("root"),
            date(2000 + int(ymd[:2]), int(ymd[2:4]), int(ymd[4:6])),
            Decimal(m.group("strike")) / 1000,
            m.group("cp") == "C",
        )

    @classmethod
    def from_cboe(cls, row: dict[str, Any]) -> OptionContract:
        root, expiry, strike, is_call = cls.parse_ticker(row["option"])
        return cls(
            ticker=row["option"],
            underlying=root,
            expiry=expiry,
            strike=strike,
            is_call=is_call,
            open_interest=float(row.get("open_interest") or 0.0),
            volume=float(row.get("volume") or 0.0),
            bid=row.get("bid"),
            ask=row.get("ask"),
            bid_size=row.get("bid_size"),
            ask_size=row.get("ask_size"),
            delta=row.get("delta"),
            gamma=row.get("gamma"),
            iv=row.get("iv"),
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "underlying": self.underlying,
            "expiry": self.expiry.isoformat(),
            "strike": str(self.strike),
            "right": self.right,
            "open_interest": self.open_interest,
            "volume": self.volume,
            "bid": self.bid,
            "ask": self.ask,
            "bid_size": self.bid_size,
            "ask_size": self.ask_size,
            "delta": self.delta,
            "gamma": self.gamma,
            "iv": self.iv,
        }
