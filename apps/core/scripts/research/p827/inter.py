"""P827 — the intermarket feature layer.

Every milestone from P812 to P826 has drawn its features from the
instrument being traded: its own opening range, its own gap, its own
overnight return, its own volatility. Twenty-eight instruments, and
twenty-eight sealed boxes. Nothing has ever asked what the REST of the
market was doing at the moment the decision was taken.

This module asks that.

THE CAUSALITY RULE
------------------
The ORB decision lands at 10:00 Eastern, when the opening range
closes. So for any other instrument, two things are legitimately
known at that instant:

  1. everything that happened on previous sessions, and
  2. everything that happened TODAY up to 10:00 Eastern -- including
     that instrument's own 09:30-10:00 window, and, for anything that
     trades around the clock, the whole overnight.

The second is the part that has never been used, and it is the part
worth having: not "what did treasuries do yesterday" but "what are
treasuries doing right now, while my opening range forms".

Nothing here reads a bar stamped at or after 10:00 Eastern on the
decision day. That is enforced by construction -- the window filters
are half-open on the right -- and checked by a leakage probe in the
driver that shifts every reference series forward one session and
confirms the measured content collapses.

TWO KINDS OF REFERENCE
----------------------
RTH references come from the P804/P810 cache: sixteen US ETFs and
equities at five minutes, regular hours only, 2008-2026, with volume.
Because the cache is regular-hours only, the first bar of a date IS
the 09:30 bar, so the opening window needs no timezone arithmetic and
no DST special case.

ROUND-THE-CLOCK references come from the P816 cache: CFDs and futures
at five minutes, 2016-2026, without volume. These need real Eastern
time, and they are assigned to sessions on the 17:00-to-17:00
convention, so a session carries the Asian and European hours that
precede its own US open. That makes the foreign index CFDs -- the DAX,
the EuroStoxx, the FTSE, the Nikkei, the Hang Seng -- upstream of the
US open by several hours rather than contemporaneous with it.

WHAT IS DELIBERATELY NOT HERE
-----------------------------
No feature is selected, weighted or thresholded in this module. It
produces a table and stops. Selection happens later, under a double
holdout, and the source-level grouping below is fixed BEFORE any
content is measured so that the ranking in Q12 cannot be a ranking of
choices made after seeing the answers.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")

# --- the reference universe, grouped by economic role ---------------
#
# The grouping is the unit the brief ranks in Q12. It is written here,
# before anything is measured, so the ranking cannot be rearranged to
# suit the result.

RTH_REFS: dict[str, str] = {
    "TLT": "treasuries",
    "HYG": "credit",
    "SPY": "equity_index",
    "QQQ": "equity_index",
    "DIA": "equity_index",
    "IWM": "size_breadth",
    "XLF": "sector_rotation",
    "XLE": "sector_rotation",
    "SMH": "sector_rotation",
    "GLD": "metals",
    "SLV": "metals",
    "GDX": "metals",
    "EEM": "emerging",
    "TQQQ": "leveraged_risk",
    "SOXL": "leveraged_risk",
}

CLOCK_REFS: dict[str, str] = {
    "DE30EUR": "foreign_session",
    "EU50EUR": "foreign_session",
    "UK100GBP": "foreign_session",
    "JP225USD": "foreign_session",
    "HK33HKD": "foreign_session",
    "EURUSD": "dollar",
    "GBPUSD": "dollar",
    "AUDUSD": "dollar",
    "NZDUSD": "dollar",
    "USDCAD": "dollar",
    "USDCHF": "dollar",
    "USDJPY": "dollar",
    "WTICOUSD": "energy_ref",
    "BCOUSD": "energy_ref",
    "NATGASUSD": "energy_ref",
    "CORNUSD": "softs",
    "WHEATUSD": "softs",
    "SOYBNUSD": "softs",
    "SUGARUSD": "softs",
}

# A USD pair quoted USD-first rises when the dollar rises; one quoted
# USD-second falls. The dollar factor averages the seven after putting
# them all the same way up.
USD_SIGN = {"EURUSD": -1.0, "GBPUSD": -1.0, "AUDUSD": -1.0,
            "NZDUSD": -1.0, "USDCAD": +1.0, "USDCHF": +1.0,
            "USDJPY": +1.0}

# Composites: a difference of two reference returns is a different
# quantity from either leg, because it cancels the common market move
# and leaves the relative one.
COMPOSITES: dict[str, tuple[str, str, str]] = {
    "risk_on": ("HYG", "TLT", "risk_on_risk_off"),
    "breadth_spread": ("IWM", "SPY", "risk_on_risk_off"),
    "growth_spread": ("QQQ", "DIA", "risk_on_risk_off"),
    "miner_lead": ("GDX", "GLD", "risk_on_risk_off"),
    "silver_lead": ("SLV", "GLD", "risk_on_risk_off"),
    "cyclical_lead": ("XLE", "XLF", "risk_on_risk_off"),
    "em_lead": ("EEM", "SPY", "risk_on_risk_off"),
    "beta_lead": ("TQQQ", "QQQ", "risk_on_risk_off"),
}

OPEN_MIN = 9 * 60 + 30     # 09:30 Eastern, in minutes past midnight
DECIDE_MIN = 10 * 60       # 10:00 Eastern -- the hard right edge


def _parse(ts: str) -> datetime:
    """Cache timestamps are naive UTC, 'YYYY-MM-DD HH:MM:SS.ffffff'."""
    return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S.%f").replace(tzinfo=UTC)


def _ohlc(bars: list[dict]) -> tuple[float, float, float, float, float]:
    """open, high, low, close, volume over a list of bars."""
    hi = max(b["high"] for b in bars)
    lo = min(b["low"] for b in bars)
    vol = sum(b.get("volume") or 0.0 for b in bars)
    return bars[0]["open"], hi, lo, bars[-1]["close"], vol


def _clv(o: float, hi: float, lo: float, c: float) -> float | None:
    """Close location in the range, on -1..+1. None on a zero range."""
    del o
    if hi <= lo:
        return None
    return 2.0 * (c - lo) / (hi - lo) - 1.0


def rth_sessions(cache: Path, symbol: str,
                 years: range) -> dict[str, dict]:
    """Daily records for a regular-hours reference.

    The cache holds regular hours only, so grouping on the UTC date is
    safe -- a 09:30-16:00 Eastern session never crosses UTC midnight in
    either offset -- and the first bar of a date is the 09:30 bar in
    both EST and EDT without any conversion.
    """
    by_date: dict[str, list[dict]] = {}
    for year in years:
        path = cache / f"{symbol}-{year}.json"
        if not path.exists():
            continue
        for b in json.loads(path.read_text()):
            by_date.setdefault(b["ts"][:10], []).append(b)

    out: dict[str, dict] = {}
    for date, bars in by_date.items():
        bars.sort(key=lambda b: b["ts"])
        first = _parse(bars[0]["ts"])
        # Half-open on the right: a bar stamped exactly 10:00 opens the
        # bar that closes at 10:05 and is not available at the decision.
        edge = first + timedelta(minutes=DECIDE_MIN - OPEN_MIN)
        win = [b for b in bars if _parse(b["ts"]) < edge]
        if len(win) < 3:
            continue
        o, hi, lo, c, vol = _ohlc(bars)
        wo, whi, wlo, wc, wvol = _ohlc(win)
        out[date] = {
            "o": o, "h": hi, "l": lo, "c": c, "v": vol,
            "wo": wo, "wh": whi, "wl": wlo, "wc": wc, "wv": wvol,
            "nbar": len(bars), "nwin": len(win),
        }
    return out


def clock_sessions(cache: Path, symbol: str,
                   years: range) -> dict[str, dict]:
    """Session records for a round-the-clock reference.

    Sessions run 17:00 to 17:00 Eastern and are labelled by the date
    they END on, which is the convention that puts the Asian and
    European hours BEFORE the US open they precede. Implemented by
    shifting Eastern time forward seven hours and taking the date: a
    bar at 17:00 Eastern Monday lands on Tuesday, one at 16:55 stays
    on Monday.
    """
    by_sess: dict[str, list[tuple[int, dict]]] = {}
    for year in sorted({*years, min(years) - 1}):
        path = cache / f"{symbol}-{year}.json"
        if not path.exists():
            continue
        for b in json.loads(path.read_text()):
            et = _parse(b["ts"]).astimezone(ET)
            sess = (et + timedelta(hours=7)).strftime("%Y-%m-%d")
            by_sess.setdefault(sess, []).append((et.hour * 60 + et.minute, b))

    out: dict[str, dict] = {}
    for sess, items in by_sess.items():
        items.sort(key=lambda p: p[1]["ts"])
        # pre: everything from the 17:00 session open up to 09:30.
        pre = [b for m, b in items if m < OPEN_MIN or m >= 17 * 60]
        win = [b for m, b in items if OPEN_MIN <= m < DECIDE_MIN]
        whole = [b for _, b in items]
        if len(whole) < 20 or len(win) < 3 or len(pre) < 10:
            continue
        o, hi, lo, c, _ = _ohlc(whole)
        po, phi, plo, pc, _ = _ohlc(pre)
        wo, whi, wlo, wc, _ = _ohlc(win)
        out[sess] = {
            "o": o, "h": hi, "l": lo, "c": c, "v": 0.0,
            "po": po, "ph": phi, "pl": plo, "pc": pc,
            "wo": wo, "wh": whi, "wl": wlo, "wc": wc, "wv": 0.0,
            "nbar": len(whole), "nwin": len(win), "npre": len(pre),
        }
    return out


def features(sessions: dict[str, dict], tag: str,
             clock: bool) -> dict[str, dict[str, float]]:
    """Per-date features for one reference, all known by 10:00 Eastern.

    Prior-session quantities use the session before the decision date
    and are therefore complete. Same-day quantities stop at the window
    edge. Nothing reads the decision day's close -- that is the one
    mistake that would make every number in this milestone a fiction,
    so the decision day contributes only its 09:30-10:00 window and,
    for a round-the-clock reference, the overnight that precedes it.
    """
    dates = sorted(sessions)
    before = {d: dates[i - 1] for i, d in enumerate(dates) if i >= 1}
    vols: list[float] = []
    out: dict[str, dict[str, float]] = {}

    for d in dates:
        s = sessions[d]
        f: dict[str, float | None] = {}
        prev = sessions.get(before.get(d, ""))
        prev2 = sessions.get(before.get(before.get(d, ""), ""))

        if prev is not None and prev["c"]:
            if prev2 is not None and prev2["c"]:
                f[f"{tag}_ret_prev"] = prev["c"] / prev2["c"] - 1.0
            f[f"{tag}_rng_prev"] = (prev["h"] - prev["l"]) / prev["c"]
            f[f"{tag}_clv_prev"] = _clv(prev["o"], prev["h"],
                                        prev["l"], prev["c"])
            f[f"{tag}_gap"] = s["wo"] / prev["c"] - 1.0

        if s["wo"]:
            f[f"{tag}_ret_ow"] = s["wc"] / s["wo"] - 1.0
            f[f"{tag}_rng_ow"] = (s["wh"] - s["wl"]) / s["wo"]
        f[f"{tag}_clv_ow"] = _clv(s["wo"], s["wh"], s["wl"], s["wc"])

        if clock:
            if s.get("po"):
                f[f"{tag}_ret_on"] = s["pc"] / s["po"] - 1.0
                f[f"{tag}_rng_on"] = (s["ph"] - s["pl"]) / s["po"]
                f[f"{tag}_clv_on"] = _clv(s["po"], s["ph"],
                                          s["pl"], s["pc"])
        else:
            # Relative volume against the trailing median of the SAME
            # window on PAST sessions only, appended after use so the
            # current session never enters its own benchmark.
            if len(vols) >= 20:
                tail = sorted(vols[-60:])
                med = tail[len(tail) // 2]
                if med > 0:
                    f[f"{tag}_rvol_ow"] = s["wv"] / med
            vols.append(s["wv"])

        out[d] = {k: v for k, v in f.items() if v is not None}
    return out
