"""FTMO quote-cost measurement (owner Decision D): READ-ONLY.

    python3 ftmo_quotes.py summarise <tick_export.tsv> <SYMBOL> <offsets>
    python3 ftmo_quotes.py quality   <tick_export.tsv> <SYMBOL> <offsets>   # pilot

Input: an MT5 tick export (Symbols -> Ticks -> Export), unmodified:
tab-separated <DATE> <TIME> <BID> <ASK> <LAST> <VOLUME> <FLAGS>, server
time, `YYYY.MM.DD` and `HH:MM:SS.mmm`. A tick that changes one side
leaves the other blank; the last quoted value of that side stands (MT5's
own book convention). Ticks before both sides are known are dropped,
never filled.

Server time is NOT assumed. `offsets` is the owner-recorded table of
server-minus-UTC hours, e.g. "2026-10-01:3,2026-11-02:2" (the offset in
force from each date). Rows before the first entry are refused.

Output per instrument x window (ET): tick count, spread in bp of mid
(median, p75, p90, p99), the time-weighted mean spread (each quote
weighted by how long it stood, capped at 60 s), and the share of crossed
or zero quotes (reported, never removed silently).

No order is placed and no fill is inferred: spreads are a LOWER BOUND on
cost (slippage, commission and swap come from the account specification
ledger, `ftmo_symbol_spec` in doc 25).
"""

from __future__ import annotations

import itertools
import json
import sys
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import c3_guard

ET = ZoneInfo("America/New_York")
CAP = 60.0
WINDOWS: dict[str, dict[str, tuple[time, time]]] = {
    "US500.cash": {
        "open_0930_0935": (time(9, 30), time(9, 35)),
        "morning_1000_1100": (time(10, 0), time(11, 0)),
        "last_hour_1500_1600": (time(15, 0), time(16, 0)),
        "post_close_1600_1615": (time(16, 0), time(16, 15)),
        "overnight_1800_0930": (time(18, 0), time(9, 30)),
    },
    "US100.cash": {
        "open_0930_0935": (time(9, 30), time(9, 35)),
        "morning_1000_1100": (time(10, 0), time(11, 0)),
        "last_hour_1500_1600": (time(15, 0), time(16, 0)),
        "post_close_1600_1615": (time(16, 0), time(16, 15)),
        "overnight_1800_0930": (time(18, 0), time(9, 30)),
    },
    "XAUUSD": {
        "asia_1900_0200": (time(19, 0), time(2, 0)),
        "london_0300_0800": (time(3, 0), time(8, 0)),
        "us_data_0825_0845": (time(8, 25), time(8, 45)),
        "ny_0930_1030": (time(9, 30), time(10, 30)),
        "ny_1130_1600": (time(11, 30), time(16, 0)),
        "pre_break_1600_1655": (time(16, 0), time(16, 55)),
    },
}
# XAUUSD ticks inside the 15:30-16:30 London fix window are never summarised
# (PEI-Q1; registry C11), whatever ET window they fall in, in every DST regime.


def in_fix_window(t: datetime) -> bool:
    a, b = c3_guard.window_utc(t.astimezone(c3_guard.LONDON).date())
    return a <= t < b


@dataclass(frozen=True)
class Quote:
    t: datetime  # UTC
    bid: float
    ask: float


def parse_offsets(spec: str) -> list[tuple[date, float]]:
    out = sorted(
        (date.fromisoformat(a), float(b))
        for a, b in (x.split(":") for x in spec.split(","))
    )
    if not out:
        raise ValueError("server offset table required")
    return out


def _offset(d: date, table: list[tuple[date, float]]) -> float:
    cur = None
    for start, h in table:
        if d >= start:
            cur = h
    if cur is None:
        raise ValueError(f"no recorded server offset for {d}")
    return cur


def parse(lines: list[str], offsets: list[tuple[date, float]]) -> list[Quote]:
    bid = ask = None
    out = []
    for ln in lines:
        p = ln.rstrip("\n").split("\t")
        if not p or p[0].startswith("<") or len(p) < 4:
            continue
        d = datetime.strptime(p[0], "%Y.%m.%d").date()
        hh = datetime.strptime(p[1] if "." in p[1] else p[1] + ".000", "%H:%M:%S.%f")
        server = datetime.combine(d, hh.time())
        t = (server - timedelta(hours=_offset(d, offsets))).replace(tzinfo=UTC)
        if p[2]:
            bid = float(p[2])
        if p[3]:
            ask = float(p[3])
        if bid is not None and ask is not None:
            out.append(Quote(t, bid, ask))
    return out


def _in(t: datetime, w: tuple[time, time]) -> bool:
    lt = t.astimezone(ET).time()
    a, b = w
    return a <= lt < b if a < b else (lt >= a or lt < b)


def _q(xs: list[float], p: float) -> float:
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def summarise(quotes: list[Quote], symbol: str) -> dict[str, object]:
    out: dict[str, object] = {
        "symbol": symbol,
        "quotes": len(quotes),
        "first_utc": quotes[0].t.isoformat() if quotes else None,
        "last_utc": quotes[-1].t.isoformat() if quotes else None,
    }
    for name, w in WINDOWS[symbol].items():
        sp, wt, bad = [], [], 0
        for i, q in enumerate(quotes):
            if not _in(q.t, w) or (symbol == "XAUUSD" and in_fix_window(q.t)):
                continue
            if q.ask <= q.bid:
                bad += 1
                continue
            s = (q.ask - q.bid) / ((q.ask + q.bid) / 2) * 1e4
            dur = (
                min((quotes[i + 1].t - q.t).total_seconds(), CAP)
                if i + 1 < len(quotes)
                else 0.0
            )
            sp.append(s)
            wt.append((s, dur))
        sp.sort()
        tw = (
            sum(s * d for s, d in wt) / sum(d for _, d in wt)
            if sum(d for _, d in wt)
            else None
        )
        out[name] = {
            "ticks": len(sp),
            "crossed_or_zero": bad,
            **(
                {
                    "median_bp": _q(sp, 0.5),
                    "p75_bp": _q(sp, 0.75),
                    "p90_bp": _q(sp, 0.9),
                    "p99_bp": _q(sp, 0.99),
                    "time_weighted_mean_bp": tw,
                }
                if sp
                else {}
            ),
        }
    return out


def quality(quotes: list[Quote], symbol: str) -> dict[str, object]:
    """Pilot data-quality report: per New York session date and window.
    Stale = a stretch over 60 s with no new tick inside an analysed window
    (whether that is a feed gap or a quiet market is not decidable here; it
    is reported, never filled)."""
    out: dict[str, object] = {
        "non_monotonic": sum(1 for a, b in itertools.pairwise(quotes) if b.t < a.t),
        "duplicate_timestamps": len(quotes) - len({q.t for q in quotes}),
        "crossed_or_zero": sum(1 for q in quotes if q.ask <= q.bid),
    }
    days: dict[str, dict[str, dict[str, float]]] = {}
    for a, b in itertools.pairwise(quotes):
        for name, w in WINDOWS[symbol].items():
            if not _in(a.t, w) or (symbol == "XAUUSD" and in_fix_window(a.t)):
                continue
            d = days.setdefault(a.t.astimezone(ET).date().isoformat(), {}).setdefault(
                name, {"ticks": 0, "stale_seconds": 0.0, "max_gap_s": 0.0}
            )
            gap = (b.t - a.t).total_seconds()
            d["ticks"] += 1
            d["max_gap_s"] = max(d["max_gap_s"], gap)
            if gap > CAP:
                d["stale_seconds"] += gap - CAP
    out["by_session_and_window"] = days
    return out


def read_export(path: Path) -> list[str]:
    """MT5 often exports UTF-16 with a BOM; otherwise UTF-8."""
    raw = path.read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return raw.decode(enc).splitlines()


def main() -> None:
    if len(sys.argv) != 5 or sys.argv[1] not in ("summarise", "quality"):
        sys.exit(__doc__)
    path, sym, offs = Path(sys.argv[2]), sys.argv[3], parse_offsets(sys.argv[4])
    if sym not in WINDOWS:
        sys.exit(f"unknown symbol {sym}; known: {sorted(WINDOWS)}")
    quotes = parse(read_export(path), offs)
    fn = summarise if sys.argv[1] == "summarise" else quality
    print(json.dumps(fn(quotes, sym), indent=1))


if __name__ == "__main__":
    main()
