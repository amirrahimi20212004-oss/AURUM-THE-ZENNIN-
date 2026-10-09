"""P813 breadth — does the gap finding exist anywhere but where it was found?

P812 found the gap effect on fifteen US equity ETFs, at five minutes, at
the New York open. That is one cell of P811's map, and a finding that
lives in exactly the cell it was discovered in is not a finding about
markets. So the same measurement is repeated across P811's whole tape:
thirty-six instruments, six bar sizes, three session anchors.

**What "the gap" means for an instrument that never closes.** A US ETF
has a genuine overnight gap: the session opens at a price the previous
session never traded. Spot foreign exchange and crypto have no such
thing - the tape is continuous, and at the anchor the price is simply
the price. Defining the gap as *the move between the end of one session
window and the start of the next* covers both: for the ETF it is the
overnight jump, for the currency it is the seventeen-and-a-half hours the
strategy was not watching. That is the honest generalisation, and where
the two differ the difference is itself the answer to the brief's
question about FX and crypto.

Nothing is fitted here. The same median split P812 validated is applied
to every cell, and the cells are reported including the many where it
does nothing.
"""

from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p811"))

import orb
import tape

MIN_TRADES = 300
WARMUP = 60  # sessions before a trailing percentile means anything


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


def session_trades(symbol, size, anchor, base):
    """Every trade of one P811 cell, each carrying its own overnight gap.

    Sessions are walked in date order and the gap is the entry price
    against the *previous session's closing price*, so it is known at
    entry and uses nothing from today beyond the opening bar the rule
    already reads.
    """
    rows = tape.load(symbol, base)
    if not rows:
        return []
    windows = orb.session_windows(rows, anchor)
    days = sorted(windows)
    out = []
    prev_close = None
    widths: list[float] = []
    for d in days:
        w = windows[d]
        t = orb.run(w, size, base)
        bars = orb.bars_from(w, size)
        close_now = bars[-1][4] if bars else None
        if isinstance(t, str) or not bars:
            prev_close = close_now if close_now else prev_close
            continue
        gap_pct = (
            100.0 * (bars[0][1] - prev_close) / prev_close
            if prev_close else float("nan")
        )
        width = 100.0 * (bars[0][2] - bars[0][3]) / t.entry if t.entry else float("nan")
        rank = (
            sum(1 for x in widths[-252:] if x < abs(gap_pct)) / len(widths[-252:])
            if len(widths) >= WARMUP and _finite(gap_pct) else float("nan")
        )
        out.append({
            "day": d, "gross_r": t.gross_r, "exit": t.exit_reason,
            "entry": t.entry, "risk": t.risk, "stop_pct": 100.0 * t.stop_pct,
            "gap_abs_pct": abs(gap_pct) if _finite(gap_pct) else float("nan"),
            "gap_rank": rank, "or_width_pct": width,
            "year": int(d[:4]),
        })
        if _finite(gap_pct):
            widths.append(abs(gap_pct))
        prev_close = close_now if close_now else prev_close
    return out


def net(t, bps):
    return t["gross_r"] - bps * (t["entry"] / t["risk"]) / 1e4


def _stats(trades, bps):
    if len(trades) < 30:
        return None
    vals = [net(t, bps) for t in trades]
    m = sum(vals) / len(vals)
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
    se = sd / math.sqrt(len(vals))
    g = sum(t["gross_r"] for t in trades) / len(trades)
    b = sum((t["entry"] / t["risk"]) / 1e4 for t in trades) / len(trades)
    return {"n": len(trades), "expectancy": round(m, 5), "gross": round(g, 5),
            "se": round(se, 5), "t": round(m / se, 3) if se else None,
            "breakeven_bps": round(g / b, 3) if b > 0 else None}


def gap_split(trades, *, cost_bps=3.0, feature="gap_abs_pct", min_n=MIN_TRADES):
    """The median split P812 validated, applied unchanged to one cell."""
    usable = [t for t in trades if _finite(t.get(feature))]
    if len(usable) < min_n:
        return {"measured": False, "n": len(usable)}
    usable.sort(key=lambda t: t[feature])
    cut = len(usable) // 2
    lo, hi = usable[:cut], usable[cut:]
    a, b = _stats(hi, cost_bps), _stats(lo, cost_bps)
    allt = _stats(usable, cost_bps)
    if not a or not b:
        return {"measured": False, "n": len(usable)}
    sd = math.sqrt(a["se"] ** 2 + b["se"] ** 2)
    return {
        "measured": True,
        "n": len(usable),
        "cut_value": round(usable[cut][feature], 5),
        "wide_gap": a, "narrow_gap": b, "all": allt,
        "difference": round(a["expectancy"] - b["expectancy"], 5),
        "t_difference": round((a["expectancy"] - b["expectancy"]) / sd, 3) if sd else None,
        "breakeven_gain": (
            round(a["breakeven_bps"] - allt["breakeven_bps"], 3)
            if a["breakeven_bps"] is not None and allt["breakeven_bps"] is not None
            else None),
    }


def by_year(trades, *, cost_bps=3.0, feature="gap_abs_pct", min_n=120):
    """The same split, year by year, for the influence tests.

    A calendar year holds about two hundred and fifty sessions, which is
    below the three hundred a whole cell must clear, so the per-year
    minimum is lower by design. An earlier version reused the cell
    minimum and silently returned nothing for every instrument.
    """
    years: dict[int, list] = defaultdict(list)
    for t in trades:
        years[t["year"]].append(t)
    out = {}
    for y, g in sorted(years.items()):
        s = gap_split(g, cost_bps=cost_bps, feature=feature, min_n=min_n)
        if s.get("measured"):
            out[str(y)] = s["difference"]
    return out
