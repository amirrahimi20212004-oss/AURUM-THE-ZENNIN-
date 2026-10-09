"""P819 Phase 2 — what one-second bars can honestly say about the open.

P818 measured the opening range with six five-minute bars. This module
measures the same thirty minutes with eighteen hundred one-second bars,
which is a real increase in resolution and a limited one: a one-second
candle still has no quote beside it, so nothing here can classify a
print as buyer- or seller-initiated.

**The tick-rule series is named for what it is.** `tick_signed_volume`
signs each second's volume by that second's own close-to-close
direction. That is the Lee-Ready tick test with the quote leg removed,
and it is wrong whenever a second contains trades on both sides — which
at one second on a liquid instrument is most of them. It is computed
because it is the closest thing available and it is called a tick-rule
proxy in every output. It is never called delta.

**Absorption is the other proxy and the weaker one.** A second with
large volume and a small net move is consistent with size being
absorbed at a level; it is equally consistent with two-sided churn.
Without the book those cases are indistinguishable, and the entry in
the inventory says so.

Everything else here is a genuine measurement that five-minute bars
could not make: where inside the range the volume actually went, how
quickly the range reached its width, whether an excursion was accepted
or rejected, and where price stood relative to a session VWAP computed
from real intraday prints rather than from six candle midpoints.
"""

from __future__ import annotations

from math import sqrt

RTH_OPEN_SEC = (9 * 60 + 30) * 60      # 09:30 Eastern, seconds past midnight
OR_SECONDS = 30 * 60                   # the reference thirty-minute range


def vwap(px, vol, lo: int, hi: int) -> float | None:
    num = den = 0.0
    for i in range(lo, hi):
        num += px[i] * vol[i]
        den += vol[i]
    return num / den if den > 0 else None


def _profile(c, v, lo: int, hi: int, bins: int = 40):
    """Volume at price across the window, as a fixed-bin histogram.

    A volume profile, not a time-at-price profile: the vendor gives
    volume per second and not a tick count, so the market-profile
    vocabulary of TPOs does not apply and is not borrowed.
    """
    pmin = min(c[i] for i in range(lo, hi))
    pmax = max(c[i] for i in range(lo, hi))
    if pmax <= pmin:
        return None, pmin, pmax
    w = (pmax - pmin) / bins
    hist = [0.0] * bins
    for i in range(lo, hi):
        b = int((c[i] - pmin) / w)
        hist[min(b, bins - 1)] += v[i]
    return hist, pmin, pmax


def value_area(hist, pmin, pmax, share: float = 0.70):
    """The contiguous price band holding `share` of the window's volume."""
    if not hist:
        return None
    n = len(hist)
    total = sum(hist)
    if total <= 0:
        return None
    poc = max(range(n), key=lambda i: hist[i])
    lo = hi = poc
    acc = hist[poc]
    while acc < share * total and (lo > 0 or hi < n - 1):
        left = hist[lo - 1] if lo > 0 else -1.0
        right = hist[hi + 1] if hi < n - 1 else -1.0
        if right >= left:
            hi += 1
            acc += hist[hi]
        else:
            lo -= 1
            acc += hist[lo]
    w = (pmax - pmin) / n
    return {"poc": pmin + (poc + 0.5) * w,
            "val": pmin + lo * w, "vah": pmin + (hi + 1) * w,
            "width_share": (hi - lo + 1) / n}


def features(secs, cols, or_seconds: int = OR_SECONDS) -> dict | None:
    """Every Phase 2 variable the one-second tape supports, for one session.

    Reads only the opening range. The window is closed at its end and
    nothing after it is touched, so every value is causal for any entry
    that can follow.
    """
    o, h, low, c, v = cols["o"], cols["h"], cols["l"], cols["c"], cols["v"]
    n = len(secs)
    if n < 300:
        return None
    # Locate 09:30 Eastern by the session's own first bar at or after it.
    day0 = secs[0] - (secs[0] % 86400)
    start = None
    for i in range(n):
        e = (secs[i] - day0) % 86400
        if e >= 13 * 3600:          # 13:00 UTC is 09:00 or 08:00 Eastern
            start = i
            break
    if start is None:
        return None
    # The open is the first second whose price moves; use the first bar
    # of the contiguous run that has volume, which is the session open.
    while start < n - 1 and v[start] <= 0:
        start += 1
    t0 = secs[start]
    end = start
    while end < n and secs[end] < t0 + or_seconds:
        end += 1
    if end - start < 200:
        return None

    or_hi = max(h[i] for i in range(start, end))
    or_lo = min(low[i] for i in range(start, end))
    rng = or_hi - or_lo
    if rng <= 0:
        return None
    op, cl = o[start], c[end - 1]
    total_v = sum(v[i] for i in range(start, end))
    m = end - start

    # --- where the volume went ------------------------------------------
    vals = sorted((v[i] for i in range(start, end)), reverse=True)
    top1 = sum(vals[:max(1, m // 100)]) / total_v if total_v else None
    top10 = sum(vals[:max(1, m // 10)]) / total_v if total_v else None
    nz = sum(1 for i in range(start, end) if v[i] > 0)
    # Burstiness: the coefficient of variation of one-second volume.
    mu = total_v / m if m else 0.0
    sd = sqrt(sum((v[i] - mu) ** 2 for i in range(start, end)) / m) if m else 0.0
    burst = sd / mu if mu > 0 else None
    # Clustering: lag-1 autocorrelation of one-second volume.
    num = sum((v[i] - mu) * (v[i - 1] - mu) for i in range(start + 1, end))
    den = sum((v[i] - mu) ** 2 for i in range(start, end))
    vclust = num / den if den > 0 else None

    # --- how the range was built ----------------------------------------
    # Expansion rate: the fraction of the range's final width in place
    # after each quarter of its duration. The quarters are cut by the
    # clock, not by bar index: the vendor stores only seconds that
    # printed, so an index quarter is a quarter of the *prints*, and
    # prints are far denser just after the bell. Cutting by index would
    # make every instrument look like it expanded late.
    q = []
    for frac in (0.25, 0.5, 0.75):
        e2 = start
        while e2 < end and secs[e2] < t0 + or_seconds * frac:
            e2 += 1
        if e2 <= start:
            e2 = start + 1
        hh = max(h[i] for i in range(start, e2))
        ll = min(low[i] for i in range(start, e2))
        q.append((hh - ll) / rng)
    # Rotation: direction changes in the one-second close series.
    turns = 0
    prev = 0.0
    for i in range(start + 1, end):
        d = c[i] - c[i - 1]
        if d * prev < 0:
            turns += 1
        if d != 0:
            prev = d
    rotation = turns / (m - 1) if m > 1 else None

    # --- acceptance and rejection ---------------------------------------
    hist, pmin, pmax = _profile(c, v, start, end)
    va = value_area(hist, pmin, pmax) if hist else None
    # Rejection: the share of the range's price extent that carried under
    # a tenth of the average bin's volume — levels visited and left.
    thin = None
    if hist:
        avg = sum(hist) / len(hist)
        thin = sum(1 for x in hist if x < 0.1 * avg) / len(hist)

    # --- VWAP, from real one-second prints -------------------------------
    w = vwap(c, v, start, end)
    vwap_pos = (cl - w) / rng if w else None
    above = sum(1 for i in range(start, end) if c[i] > (w or cl))
    vwap_share_above = above / m if m else None

    # --- the tick-rule proxy. Not delta. ---------------------------------
    signed = 0.0
    for i in range(start + 1, end):
        d = c[i] - c[i - 1]
        if d > 0:
            signed += v[i]
        elif d < 0:
            signed -= v[i]
    tick_ratio = signed / total_v if total_v else None

    # --- the absorption proxy. Also not what it is named after. ----------
    absorb = 0.0
    for i in range(start, end):
        if v[i] > 3.0 * mu and abs(c[i] - o[i]) < 0.1 * (h[i] - low[i] + 1e-12):
            absorb += v[i]
    absorb_share = absorb / total_v if total_v else None

    return {
        "or_high": or_hi, "or_low": or_lo, "or_open": op, "or_close": cl,
        "or_width": rng, "or_volume": total_v, "bars": m,
        # Trading density: the share of the window's wall-clock seconds
        # that carried at least one print. `nz / m` would be ~1 by
        # construction, because the vendor omits silent seconds entirely.
        "sec_trade_density": nz / or_seconds,
        # concentration and clustering
        "sec_vol_top1pct": top1,
        "sec_vol_top10pct": top10,
        "sec_vol_burstiness": burst,
        "sec_vol_clustering": vclust,
        # construction
        "sec_expansion_q1": q[0], "sec_expansion_q2": q[1],
        "sec_expansion_q3": q[2],
        "sec_rotation": rotation,
        "sec_drive": (cl - op) / rng,
        "sec_close_location": (cl - or_lo) / rng,
        # acceptance / rejection
        "sec_value_width": va["width_share"] if va else None,
        "sec_poc_location": ((va["poc"] - or_lo) / rng) if va else None,
        "sec_thin_share": thin,
        # vwap
        "sec_vwap_position": vwap_pos,
        "sec_vwap_share_above": vwap_share_above,
        # the two proxies, named as proxies
        "proxy_tick_signed_ratio": tick_ratio,
        "proxy_absorption_share": absorb_share,
    }


NAMES = ("sec_vol_top1pct", "sec_vol_top10pct", "sec_vol_burstiness",
         "sec_vol_clustering", "sec_expansion_q1", "sec_expansion_q2",
         "sec_expansion_q3", "sec_rotation", "sec_drive",
         "sec_close_location", "sec_value_width", "sec_poc_location",
         "sec_thin_share", "sec_vwap_position", "sec_vwap_share_above",
         "sec_trade_density",
         "proxy_tick_signed_ratio", "proxy_absorption_share")
