"""P812 panel — every trade with the day it was born on.

P810's panel carries each trade and a little trailing state. P812 needs
much more: the opening bar itself, the daily bar it belongs to, the bar
before it, and the same for every other instrument on the same date. So
the tape is read once into a per-instrument daily series and the trades
are hung off it, and the whole thing is cached.

The one rule that governs this module is that a day's record must be
readable at 09:35 Eastern, which is the moment of entry. The daily bar
for day i is therefore never part of day i's own features - only days
up to i-1 are - while the opening bar of day i is, because it has
already closed when the entry is taken. Every feature in features.py is
built from that split, and `leakage_gate` in run.py checks it by
construction rather than by inspection.
"""

from __future__ import annotations

import pickle
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p810"))

from data import Session, api_key, full_sessions, load, sessions
from rules import run_session

REPO = Path(__file__).resolve().parents[5]
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad"
)
CACHE = SCRATCH / "p804" / "cache"
PANEL = SCRATCH / "p812-panel.pickle"
YEARS = range(2008, 2027)
BARS_PER_SESSION = 78

# The fifteen instruments P810 measured. P812 studies the same object, so
# the universe is P810's unchanged; nothing is added and nothing dropped.
UNIVERSE = [
    ("QQQ", "index"), ("SPY", "index"), ("DIA", "index"), ("IWM", "index"),
    ("TQQQ", "leveraged"), ("SOXL", "leveraged"),
    ("SMH", "sector"), ("XLF", "sector"), ("XLE", "sector"),
    ("EEM", "international"),
    ("GLD", "commodity"), ("SLV", "commodity"), ("GDX", "commodity"),
    ("TLT", "rates"), ("HYG", "credit"),
]

# The instrument whose state stands for "the market" in the cross-asset
# features. SPY rather than QQQ because it is the broader tape and
# because QQQ is itself one of the fifteen being explained.
MARKET = "SPY"


@dataclass(frozen=True, slots=True)
class Day:
    """One session, split at the moment of entry.

    Everything named `d_` is the whole regular session and is knowable
    only after the close. Everything named `o_` is the opening range bar
    and is knowable at 09:35. `entry` is the open of the second bar.
    """

    day: str
    d_open: float
    d_high: float
    d_low: float
    d_close: float
    d_volume: float
    o_open: float
    o_high: float
    o_low: float
    o_close: float
    o_volume: float
    entry: float
    # the trade, when the rule places one
    direction: int
    gross_r: float
    exit_reason: str
    bars_held: int
    risk: float
    placed: bool
    skip_reason: str


def _to_days(built: list[Session]) -> list[Day]:
    out: list[Day] = []
    for s in built:
        bars = s.bars
        o = bars[0]
        trade = run_session(s)
        placed = not isinstance(trade, str)
        out.append(
            Day(
                day=s.day,
                d_open=bars[0].open,
                d_high=max(b.high for b in bars),
                d_low=min(b.low for b in bars),
                d_close=bars[-1].close,
                d_volume=sum(b.volume for b in bars),
                o_open=o.open, o_high=o.high, o_low=o.low,
                o_close=o.close, o_volume=o.volume,
                entry=bars[1].open if len(bars) > 1 else o.close,
                direction=trade.direction if placed else 0,
                gross_r=trade.gross_r if placed else float("nan"),
                exit_reason=trade.exit_reason if placed else "",
                bars_held=trade.bars_held if placed else 0,
                risk=trade.risk_per_share if placed else float("nan"),
                placed=placed,
                skip_reason="" if placed else str(trade),
            )
        )
    return out


def build() -> dict[str, list[Day]]:
    key = api_key(REPO / "apps" / "core" / ".env")
    out: dict[str, list[Day]] = {}
    for symbol, _cls in UNIVERSE:
        if not (CACHE / f"{symbol}-{YEARS.start}.json").exists():
            continue
        raw = load(key, symbol, YEARS, CACHE)
        built = full_sessions(sessions(symbol, raw), expected=BARS_PER_SESSION)
        if built:
            out[symbol] = _to_days(built)
    return out


def build_cached() -> dict[str, list[Day]]:
    if PANEL.exists():
        try:
            return pickle.loads(PANEL.read_bytes())
        except Exception:  # a truncated cache is not an error, just a miss
            pass
    days = build()
    PANEL.write_bytes(pickle.dumps(days, protocol=5))
    return days


if __name__ == "__main__":
    panel = build_cached()
    for sym, days in sorted(panel.items()):
        placed = sum(1 for d in days if d.placed)
        print(f"{sym:6s} {len(days):5d} sessions  {placed:5d} placed  "
              f"{days[0].day} .. {days[-1].day}")
    print(f"\n{len(panel)} instruments, "
          f"{sum(len(d) for d in panel.values()):,} sessions, "
          f"{sum(1 for d in panel.values() for x in d if x.placed):,} trades")
