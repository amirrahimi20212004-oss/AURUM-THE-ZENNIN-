"""P831 Phase 1 — friction measured instrument by instrument.

P830 ended on one unmeasured quantity. Twenty-two of twenty-eight
panel instruments and thirteen of fifteen ETFs carried an assumed
0.3312 bp spread, the pooled edge died at 0.406 extra bp, and the
friction uncertainty band was 1.2x the size of the edge it was meant
to qualify. Settling the edge statistically needs a century of
sessions. Settling the spread needs a fetch.

The vendor serves one-second candles for every instrument in the
deployable universe. The archive is shallow and unequal -- 2025-09 for
CME futures, 2026-03 for index CFDs, 2026-04 for commodity CFDs and
every ETF -- and that is a property of the vendor rather than a choice
about scope. It bounds the precision of everything below and the
bound is reported with each number.

**The estimator is P820's, unchanged.** Roll's identity on
consecutive one-second closes, in non-overlapping five-minute windows,
median across windows. Keeping it identical is the point: P830's
calibration of the five-minute estimator was anchored to P820's
one-second numbers, so a new estimator would move the anchor and the
old and new figures would stop being comparable.

**Roll returns the full spread, once.** A round trip crosses the
spread once in these units, so the round-trip charge is one spread and
not two. P823 double-counted it; P827 corrected it; this keeps the
correction.

**Windows that trend are reported, not clamped.** A positive serial
covariance means the bounce is swamped by drift and Roll's identity
does not hold there. Clamping such a window to zero biases the
estimate downward exactly when the market is moving, which is when
trades happen, so the share of windows that failed is carried beside
every estimate.

**What is still not measured.** The vendor serves no quotes, so the
quoted spread, the realized spread and the price impact -- each of
which needs a quote midpoint at or after the trade -- cannot be
computed from this tape at all. They are reported UNAVAILABLE rather
than proxied, because a proxy for them would be a number wearing a
name it had not earned.
"""

from __future__ import annotations

from math import sqrt

# The 09:30 Eastern bell and the windows the brief asks about, as
# offsets in seconds from it.
BELL = (9 * 60 + 30) * 60
WINDOWS = {
    "opening": (0, 5 * 60),            # 09:30-09:35, the auction itself
    "opening_range": (0, 30 * 60),     # 09:30-10:00, the reference range
    "entry": (30 * 60, 90 * 60),       # 10:00-11:00, when trades happen
    "session": (0, 90 * 60),           # 09:30-11:00, everything fetched
}
# Half-hour buckets across the fetched window, for the time-of-day row.
BUCKETS = tuple((i * 1800, (i + 1) * 1800) for i in range(3))

UNAVAILABLE = ("quoted_spread", "realized_spread", "price_impact",
               "queue_position", "market_impact")


def roll_spread(closes, *, min_n: int = 60) -> dict:
    """Effective spread from the serial covariance of price changes.

    Identical to P820's `roll_spread`. If a traded price is a true
    value plus a bounce of +/- s/2 with independent signs, consecutive
    changes carry a serial covariance of -s^2/4, so s = 2*sqrt(-cov).
    """
    d = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    n = len(d) - 1
    if n < min_n:
        return {"ran": False, "why": "too few changes", "n": n}
    m = sum(d) / len(d)
    cov = sum((d[i] - m) * (d[i - 1] - m) for i in range(1, len(d))) / n
    if cov >= 0:
        return {"ran": False, "why": "positive serial covariance",
                "cov": cov, "n": n}
    return {"ran": True, "spread": 2.0 * sqrt(-cov), "cov": cov, "n": n}


def window_spread(closes, lo: int, hi: int, *, window: int = 300) -> dict:
    """Roll over consecutive non-overlapping windows, then the median."""
    est, tried = [], 0
    i = lo
    while i + window <= hi:
        tried += 1
        r = roll_spread(closes[i:i + window])
        if r.get("ran"):
            est.append(r["spread"])
        i += window
    if not est:
        return {"ran": False, "windows": tried, "measured": 0}
    est.sort()
    return {"ran": True, "windows": tried, "measured": len(est),
            "measured_frac": len(est) / tried,
            "spread": est[len(est) // 2],
            "p25": est[len(est) // 4], "p75": est[3 * len(est) // 4]}


def et_offset(day: str) -> int:
    """Seconds to add to UTC to get Eastern wall clock, for `day`.

    US daylight time runs from the second Sunday in March to the first
    Sunday in November. The window fetched is 09:25-11:05 Eastern on
    both sides of the switch, so getting this wrong shifts every
    measurement by an hour rather than failing loudly.
    """
    y, m, d = (int(x) for x in day.split("-"))
    # Day-of-week for the first of the month (Zeller, Sunday = 0).
    def dow(yy, mm, dd):
        t = (0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4)
        if mm < 3:
            yy -= 1
        return (yy + yy // 4 - yy // 100 + yy // 400 + t[mm - 1] + dd) % 7
    mar = 14 - ((dow(y, 3, 1) + 13) % 7)       # second Sunday in March
    nov = 7 - ((dow(y, 11, 1) + 6) % 7)        # first Sunday in November
    if (m, d) < (3, mar) or (m, d) >= (11, nov):
        return -5 * 3600
    return -4 * 3600


def session_closes(secs, cols, day: str):
    """Closes and seconds-since-the-bell, trimmed to 09:30-11:00 ET.

    Returns (closes, elapsed) where `elapsed[i]` is seconds after the
    bell. The vendor omits silent seconds, so `elapsed` is not a range
    and every window below is cut by the clock rather than by index.
    """
    off = et_offset(day)
    c = cols["c"]
    out_c, out_e = [], []
    for i in range(len(secs)):
        e = (secs[i] + off) % 86400 - BELL
        if 0 <= e <= 90 * 60:
            out_c.append(c[i])
            out_e.append(e)
    return out_c, out_e


def slice_at(elapsed, lo: int, hi: int):
    """Index bounds of the clock window [lo, hi) in elapsed seconds."""
    a = b = 0
    n = len(elapsed)
    while a < n and elapsed[a] < lo:
        a += 1
    b = a
    while b < n and elapsed[b] < hi:
        b += 1
    return a, b


def instrument_spread(store, *, window: int = 300, limit: int | None = None):
    """Every window's spread for one instrument, in price and in bp.

    A spread is a property of the instrument, so the figure reported is
    the median across sessions of each session's own median window --
    not a pooled estimate, which a few violent sessions would own.
    """
    days = sorted(store)
    if limit:
        days = days[-limit:]
    per = {k: [] for k in WINDOWS}
    per_bucket = {i: [] for i in range(len(BUCKETS))}
    px, fail, used = [], {k: [0, 0] for k in WINDOWS}, 0
    for day in days:
        secs, cols = store[day]
        closes, elapsed = session_closes(secs, cols, day)
        if len(closes) < 600:
            continue
        used += 1
        px.append(closes[len(closes) // 2])
        for name, (lo, hi) in WINDOWS.items():
            a, b = slice_at(elapsed, lo, hi)
            r = window_spread(closes, a, b, window=window)
            used_w, tried_w = fail[name]
            fail[name] = [used_w + r.get("measured", 0),
                          tried_w + r.get("windows", 0)]
            if r["ran"]:
                per[name].append(r["spread"])
        for i, (lo, hi) in enumerate(BUCKETS):
            a, b = slice_at(elapsed, lo, hi)
            r = window_spread(closes, a, b, window=window)
            if r["ran"]:
                per_bucket[i].append(r["spread"])

    def med(xs):
        if not xs:
            return None
        s = sorted(xs)
        return s[len(s) // 2]

    price = med(px)
    out = {"sessions": used, "price": price, "windows": {}, "bucket_bp": {}}
    for name in WINDOWS:
        m = med(per[name])
        meas, tried = fail[name]
        out["windows"][name] = {
            "spread": m,
            "bp": (1e4 * m / price) if (m and price) else None,
            "sessions_measured": len(per[name]),
            "window_success": (meas / tried) if tried else None,
        }
    for i in per_bucket:
        m = med(per_bucket[i])
        out["bucket_bp"][i] = (1e4 * m / price) if (m and price) else None
    return out


def stop_gap(cols, start: int, end: int, level: float, side: int):
    """How far past `level` the first crossing second goes.

    P820's estimator, unchanged, so the figures it produces sit beside
    P823's without re-scaling. `side` is +1 for a level crossed from
    below and -1 for one crossed from above.

    Two bounds are returned because the fill inside the crossing
    second is not observable and a single number would be a guess
    dressed as a measurement:

    * `to_close` -- the distance from the level to that second's
      close. Optimistic: it assumes the fill came at the end of the
      second, after any spike had reverted.
    * `to_extreme` -- the distance to that second's high (for a level
      crossed from below) or low (from above). Pessimistic: it
      assumes the fill came at the worst price printed in the second.

    A strategy is only worth deploying if it survives `to_extreme`.
    """
    h, low, c = cols["h"], cols["l"], cols["c"]
    for i in range(start, end):
        if side > 0 and h[i] >= level:
            return {"to_close": max(0.0, c[i] - level),
                    "to_extreme": max(0.0, h[i] - level)}, i
        if side < 0 and low[i] <= level:
            return {"to_close": max(0.0, level - c[i]),
                    "to_extreme": max(0.0, level - low[i])}, i
    return None, None
