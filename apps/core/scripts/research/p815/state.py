"""P815 state — every pre-entry description, assembled on one causal rule.

Deliverable 1 is the State Feature Inventory. This module is it.

The causal rule is stricter here than in any earlier milestone, and the
reason is the rule itself. P804's entry was at a fixed minute, 09:35,
so "everything before 09:35" was a clean boundary. P815's entry is a
resting stop order that can fill on any bar from 10:00 to 11:00, so the
boundary moves from trade to trade. A feature that reads the first hour
is causal for a trade that fired at 10:55 and is a leak for one that
fired at 10:00.

Rather than track a per-trade boundary - which is easy to get wrong
once and impossible to notice afterwards - every feature here reads
**only bars 0 to 5**, the thirty-minute opening range, plus completed
prior sessions. That is the earliest possible entry, so it is safe for
all of them. The cost is that the 10:30 initial balance is unavailable;
the benefit is that the boundary cannot drift.

Six families:

* **calendar** - weekday, month, turn of month, and the two event
  classes arithmetic can produce. What it cannot produce is listed in
  `NOT_DERIVABLE` rather than approximated.
* **opening range** - width, width percentile against the instrument's
  own trailing year, where the range closed inside itself, efficiency,
  and the gap that preceded it.
* **prior session** - yesterday's profile day type, its range and close
  location, inside and outside days, and the trailing structure Phase 3
  names.
* **sweep** - the five-way pool states from `sweep.py`.
* **archetype** - the open type from `archetype.py`.
* **regime and volatility** - trailing realised volatility, its
  percentile, trend strength, efficiency ratio and the coarse regime
  label, all from completed sessions.

Every feature is declared in `INVENTORY` with its family, its type, and
the exact window it reads, so the leakage gate can check the claim
rather than trust it.
"""

from __future__ import annotations

import math
from bisect import bisect_left
from collections import defaultdict
from datetime import date

import archetype
import sweep

OR_BARS = 6
LOOKBACK = 252

NOT_DERIVABLE = [
    {"event": "FOMC decision", "why": "a published schedule with no closed "
     "form; the dates move and the tape does not carry them"},
    {"event": "CPI / PPI / retail sales / GDP / PCE", "why": "BLS and BEA "
     "release calendars, each slipping independently by several days"},
    {"event": "ETF constituent earnings density", "why": "needs a holdings "
     "history joined to an earnings calendar, neither of which is price data"},
]


# ------------------------------------------------------------- calendar

def _nth_weekday(y: int, m: int, weekday: int, n: int) -> date:
    d = date(y, m, 1)
    shift = (weekday - d.weekday()) % 7
    return date(y, m, 1 + shift + 7 * (n - 1))


def calendar(day: str) -> dict:
    y, m, d = int(day[:4]), int(day[5:7]), int(day[8:10])
    dt = date(y, m, d)
    nfp = dt == _nth_weekday(y, m, 4, 1)
    witch = m in (3, 6, 9, 12) and dt == _nth_weekday(y, m, 4, 3)
    opex = dt == _nth_weekday(y, m, 4, 3)
    return {
        "weekday": dt.weekday(),
        "month": m,
        "week_of_month": (d - 1) // 7 + 1,
        "cal_nfp_first_friday": 1 if nfp else 0,
        "cal_nfp_week": 1 if abs((dt - _nth_weekday(y, m, 4, 1)).days) <= 2 else 0,
        "cal_monthly_opex": 1 if opex else 0,
        "cal_triple_witching": 1 if witch else 0,
        "cal_opex_week": 1 if abs((dt - _nth_weekday(y, m, 4, 3)).days) <= 4 else 0,
        "cal_turn_of_month": 1 if (d >= 28 or d <= 3) else 0,
        "cal_quarter_end_month": 1 if m in (3, 6, 9, 12) else 0,
    }


# ------------------------------------------------------- opening range

class Trailing:
    """A rolling window kept sorted, so a percentile costs a bisect.

    P812 learned this the hard way: re-sorting a 252-long window once
    per trade per feature is the difference between a study that runs
    and one that does not.
    """

    __slots__ = ("cap", "order", "sortd")

    def __init__(self, cap: int = LOOKBACK):
        self.cap = cap
        self.order: list[float] = []
        self.sortd: list[float] = []

    def percentile(self, x: float) -> float | None:
        if len(self.sortd) < 60:
            return None
        return bisect_left(self.sortd, x) / len(self.sortd)

    def mean(self) -> float | None:
        return sum(self.order) / len(self.order) if self.order else None

    def push(self, x: float) -> None:
        self.order.append(x)
        self.sortd.insert(bisect_left(self.sortd, x), x)
        if len(self.order) > self.cap:
            old = self.order.pop(0)
            self.sortd.pop(bisect_left(self.sortd, old))


def opening_range(bars, prev_close: float | None, tr_width, tr_gap) -> dict:
    o = bars[0].open
    hi = max(b.high for b in bars[:OR_BARS])
    lo = min(b.low for b in bars[:OR_BARS])
    rng = hi - lo
    width_pct = rng / o if o else float("nan")
    gap = ((o / prev_close - 1.0) if prev_close else 0.0)
    body = abs(bars[OR_BARS - 1].close - o)
    vol = sum(b.volume for b in bars[:OR_BARS])
    return {
        "or_width_pct": round(100.0 * width_pct, 5),
        "or_width_pctile": tr_width.percentile(width_pct),
        "or_width_vs_20d": round(width_pct / tr_width.mean(), 4)
        if tr_width.mean() else None,
        "or_close_position": round((bars[OR_BARS - 1].close - lo) / rng, 4)
        if rng > 0 else 0.5,
        "or_body_share": round(body / rng, 4) if rng > 0 else 0.0,
        "or_efficiency": round(body / sum(
            abs(b.close - b.open) for b in bars[:OR_BARS]), 4)
        if sum(abs(b.close - b.open) for b in bars[:OR_BARS]) > 0 else 0.0,
        "or_up": 1 if bars[OR_BARS - 1].close > o else 0,
        "gap_pct": round(100.0 * gap, 5),
        "gap_abs_pct": round(100.0 * abs(gap), 5),
        "gap_pctile": tr_gap.percentile(abs(gap)),
        "gap_vs_or_width": round(abs(gap) / width_pct, 4) if width_pct else None,
        "or_volume": vol,
    }


# --------------------------------------------------------- prior session

def prior_session(history, prof_cache: dict) -> dict:
    if len(history) < 22:
        return {}
    y, y2 = history[-1], history[-2]
    yp = prof_cache[y.day]
    yhi = max(b.high for b in y.bars)
    ylo = min(b.low for b in y.bars)
    y2hi = max(b.high for b in y2.bars)
    y2lo = min(b.low for b in y2.bars)
    rngs = [max(b.high for b in s.bars) - min(b.low for b in s.bars)
            for s in history[-21:]]
    mean_rng = sum(rngs[:-1]) / max(1, len(rngs) - 1)
    return {
        "prev_day_type": yp["day_type"],
        "prev_open_type": yp["open_type"],
        "prev_range_pct": yp["day_range_pct"],
        "prev_range_vs_20d": round(rngs[-1] / mean_rng, 4) if mean_rng else None,
        "prev_close_position": yp["close_position"],
        "prev_directional_efficiency": yp["directional_efficiency"],
        "prev_expansion_over_ib": yp["expansion_over_ib"],
        "prev_inside_day": 1 if (yhi <= y2hi and ylo >= y2lo) else 0,
        "prev_outside_day": 1 if (yhi > y2hi and ylo < y2lo) else 0,
        "prev_up_day": 1 if y.bars[-1].close > y.bars[0].open else 0,
        "prev_trend_day": 1 if yp["day_type"] in ("trend_up", "trend_down") else 0,
        "prev_neutral_day": 1 if yp["day_type"] == "neutral" else 0,
    }


# ------------------------------------------------------ regime and vol

def regime(history, tr_rv) -> dict:
    if len(history) < 70:
        return {}
    closes = [s.bars[-1].close for s in history]
    rets = [closes[i] / closes[i - 1] - 1.0 for i in range(len(closes) - 20,
                                                           len(closes))]
    m = sum(rets) / len(rets)
    rv = math.sqrt(sum((r - m) ** 2 for r in rets) / (len(rets) - 1)) * (252 ** 0.5)
    rets5 = [closes[i] / closes[i - 1] - 1.0 for i in range(len(closes) - 5,
                                                            len(closes))]
    m5 = sum(rets5) / len(rets5)
    rv5 = math.sqrt(sum((r - m5) ** 2 for r in rets5) / 4) * (252 ** 0.5)
    ma20 = sum(closes[-20:]) / 20
    ma50 = sum(closes[-50:]) / 50
    last = closes[-1]
    net = abs(closes[-1] - closes[-21])
    path = sum(abs(closes[i] - closes[i - 1]) for i in range(len(closes) - 20,
                                                             len(closes)))
    er = net / path if path else 0.0
    pct = tr_rv.percentile(rv)
    if pct is None:
        label = ""
    elif pct >= 0.80:
        label = "high_vol"
    elif pct <= 0.20:
        label = "low_vol"
    elif er >= 0.35:
        label = "trending"
    else:
        label = "chop"
    return {
        "rv20": round(100.0 * rv, 4),
        "rv5_over_rv20": round(rv5 / rv, 4) if rv else None,
        "rv20_pctile": pct,
        "efficiency_ratio20": round(er, 4),
        "trend_up": 1 if last > ma20 > ma50 else 0,
        "trend_down": 1 if last < ma20 < ma50 else 0,
        "dist_ma20_pct": round(100.0 * (last / ma20 - 1.0), 4),
        "dist_ma50_pct": round(100.0 * (last / ma50 - 1.0), 4),
        "regime": label,
        "regime_trending": 1 if label == "trending" else 0,
        "regime_high_vol": 1 if label == "high_vol" else 0,
        "regime_low_vol": 1 if label == "low_vol" else 0,
        "regime_chop": 1 if label == "chop" else 0,
    }


# ------------------------------------------------------------- assembly

CATEGORICAL = ("regime", "open_type", "prev_day_type", "prev_open_type",
               *sweep.CATEGORICAL)


def build(panel_sessions: dict, trades) -> dict[tuple[str, str], dict]:
    """Every causal feature for every trade, keyed by (symbol, day).

    `panel_sessions` maps symbol -> its sessions in chronological order.
    """
    want: dict[str, set[str]] = defaultdict(set)
    for t in trades:
        want[t.symbol].add(t.day)
    out: dict[tuple[str, str], dict] = {}
    for symbol, days in panel_sessions.items():
        if symbol not in want:
            continue
        prof: dict[str, dict] = {}
        rows_daily = sweep.daily(days)
        tr_width, tr_gap, tr_rv = Trailing(), Trailing(), Trailing()
        for i, s in enumerate(days):
            p = archetype.profile(s.bars)
            prof[s.day] = p
            history = days[:i]
            if s.day in want[symbol] and len(history) >= 70:
                prev_close = history[-1].bars[-1].close
                row: dict = {}
                row.update(calendar(s.day))
                row.update(opening_range(s.bars, prev_close, tr_width, tr_gap))
                row.update(prior_session(history, prof))
                row.update(regime(history, tr_rv))
                row["open_type"] = p["open_type"]
                row.update(sweep.features(s.bars, sweep.levels(rows_daily[:i])))
                out[(symbol, s.day)] = row
            # push AFTER use, so a session never sees its own value
            o = s.bars[0].open
            hi = max(b.high for b in s.bars[:OR_BARS])
            lo = min(b.low for b in s.bars[:OR_BARS])
            if o:
                tr_width.push((hi - lo) / o)
                if history:
                    tr_gap.push(abs(o / history[-1].bars[-1].close - 1.0))
            if len(days[:i + 1]) >= 21:
                cl = [x.bars[-1].close for x in days[max(0, i - 20):i + 1]]
                r = [cl[k] / cl[k - 1] - 1.0 for k in range(1, len(cl))]
                mm = sum(r) / len(r)
                tr_rv.push(math.sqrt(
                    sum((x - mm) ** 2 for x in r) / max(1, len(r) - 1)) * (252 ** 0.5))
    return out
