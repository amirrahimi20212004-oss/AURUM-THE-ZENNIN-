"""P815 archetypes — naming what kind of session this is, causally.

Phase 5 asks whether ORB is "simply a proxy for session-type
identification". Answering that needs the taxonomy a profile trader
actually uses, and it needs one distinction the brief does not draw but
the data forces:

**Open types are causal. Day types are not.**

The four open types - Drive, Test Drive, Rejection Reverse, Auction -
are decided by what happens between 09:30 and 10:00. With a
thirty-minute opening range and an entry no earlier than 10:00, that
whole window has closed before the decision point, so an open type is a
legitimate pre-entry feature.

The three day types - Trend, Double Distribution, Neutral - are
properties of the completed session. They cannot be known at 10:00 and
must never be used as same-day features; doing so would be the
textbook version of the leak P812 spent a phase hunting. They enter
this study in exactly two ways: as **yesterday's** structure, which is
causal and is what Phase 3 asks for, and as a **descriptive**
association reported with an explicit non-causal label, which is the
only honest way to answer "is ORB a proxy for trend days?" - because
that question is itself about a quantity nobody can observe at entry.

Definitions follow Dalton's, mechanised. Where a threshold is needed it
is stated here rather than tuned: these are descriptive categories, not
parameters, and moving them to improve a result would turn the taxonomy
into a search.
"""

from __future__ import annotations

OR_BARS = 6        # 09:30 .. 10:00
IB_BARS = 12       # 09:30 .. 10:30, the initial balance

OPEN_TYPES = ("open_drive_up", "open_drive_down", "open_test_drive_up",
              "open_test_drive_down", "open_rejection_reverse_up",
              "open_rejection_reverse_down", "open_auction")
DAY_TYPES = ("trend_up", "trend_down", "double_distribution", "neutral",
             "normal", "normal_variation", "balanced")

# Thresholds, declared once. Each is the conventional figure from the
# profile literature rounded to something a reader can check by eye.
DRIVE_PULLBACK = 0.15      # a drive never gives back this much of the range
EXTREME_CLOSE = 0.25       # "closing on its high" means the top quarter
PROBE_MIN, PROBE_MAX = 0.10, 0.40   # a test drive probes this far, first
REVERSE_THROUGH = 0.25     # a rejection closes this far past the open
TREND_CLOSE = 0.15         # a trend day closes in the outer sixth
TREND_EXPANSION = 2.0      # and at least doubles its initial balance
DD_EXPANSION = 1.8
NORMAL_CONTAINMENT = 0.85  # a normal day keeps this much inside the IB


def open_type(bars) -> str:
    """Classify the 09:30-10:00 auction. Causal for a 10:00 entry."""
    o = bars[0].open
    hi = max(b.high for b in bars[:OR_BARS])
    lo = min(b.low for b in bars[:OR_BARS])
    rng = hi - lo
    if rng <= 0:
        return "open_auction"
    close = bars[OR_BARS - 1].close
    pos = (close - lo) / rng                      # 0 = on the low, 1 = high

    # how far price went each way from the open, in units of the range
    up_from_open = (hi - o) / rng
    dn_from_open = (o - lo) / rng

    # the order matters: which extreme was reached first?
    first_up = first_dn = None
    for i, b in enumerate(bars[:OR_BARS]):
        if first_up is None and b.high >= hi - 1e-12:
            first_up = i
        if first_dn is None and b.low <= lo + 1e-12:
            first_dn = i
    if first_up is None:
        first_up = OR_BARS
    if first_dn is None:
        first_dn = OR_BARS

    # Open Drive: away from the open in one direction, almost no give-back,
    # closing at that extreme.
    if dn_from_open <= DRIVE_PULLBACK and pos >= 1 - EXTREME_CLOSE:
        return "open_drive_up"
    if up_from_open <= DRIVE_PULLBACK and pos <= EXTREME_CLOSE:
        return "open_drive_down"

    # Open Rejection Reverse: went one way, was rejected, closed well past
    # the open the other way.
    if (up_from_open >= PROBE_MAX and first_up < first_dn
            and (o - close) / rng >= REVERSE_THROUGH):
        return "open_rejection_reverse_down"
    if (dn_from_open >= PROBE_MAX and first_dn < first_up
            and (close - o) / rng >= REVERSE_THROUGH):
        return "open_rejection_reverse_up"

    # Open Test Drive: a shallow probe against the eventual direction,
    # then a drive that closes at the far extreme.
    if (PROBE_MIN <= dn_from_open < PROBE_MAX and first_dn < first_up
            and pos >= 1 - EXTREME_CLOSE):
        return "open_test_drive_up"
    if (PROBE_MIN <= up_from_open < PROBE_MAX and first_up < first_dn
            and pos <= EXTREME_CLOSE):
        return "open_test_drive_down"

    return "open_auction"


def _bimodal(bars) -> bool:
    """Two separated price acceptances with a thin middle.

    A ten-bin histogram of the session's closes, weighted equally per
    bar because five-minute bars are equal units of time. Bimodal when
    the two tallest bins are at least three bins apart and the lowest
    bin between them holds under forty per cent of the smaller peak.
    """
    closes = [b.close for b in bars]
    lo, hi = min(closes), max(closes)
    if hi <= lo:
        return False
    bins = [0] * 10
    for c in closes:
        k = min(9, int((c - lo) / (hi - lo) * 10))
        bins[k] += 1
    order = sorted(range(10), key=lambda i: -bins[i])
    a, b = order[0], order[1]
    for cand in order[1:]:
        if abs(cand - a) >= 3:
            b = cand
            break
    else:
        return False
    if abs(b - a) < 3:
        return False
    lo_i, hi_i = min(a, b), max(a, b)
    trough = min(bins[lo_i + 1:hi_i])
    return trough <= 0.40 * min(bins[a], bins[b])


def day_type(bars) -> str:
    """Classify the completed session. NOT causal for the same day."""
    if len(bars) < IB_BARS + 6:
        return "balanced"
    ib_hi = max(b.high for b in bars[:IB_BARS])
    ib_lo = min(b.low for b in bars[:IB_BARS])
    ib = ib_hi - ib_lo
    hi = max(b.high for b in bars)
    lo = min(b.low for b in bars)
    rng = hi - lo
    if rng <= 0 or ib <= 0:
        return "balanced"
    close = bars[-1].close
    pos = (close - lo) / rng
    expansion = rng / ib
    up_ext = hi > ib_hi + 1e-12
    dn_ext = lo < ib_lo - 1e-12

    if expansion >= TREND_EXPANSION and pos >= 1 - TREND_CLOSE and up_ext:
        return "trend_up"
    if expansion >= TREND_EXPANSION and pos <= TREND_CLOSE and dn_ext:
        return "trend_down"
    if expansion >= DD_EXPANSION and _bimodal(bars):
        return "double_distribution"
    if up_ext and dn_ext:
        return "neutral"
    if ib / rng >= NORMAL_CONTAINMENT:
        return "normal"
    if expansion < DD_EXPANSION and (up_ext or dn_ext):
        return "normal_variation"
    return "balanced"


def profile(bars) -> dict:
    """Everything the taxonomy knows about one session, with causality flagged.

    The causal boundary is bar six, not bar twelve. A thirty-minute
    opening range lets the breakout fire on the very first bar after it
    closes, so the earliest possible entry is 10:00 and only the six
    bars before it are guaranteed to have happened. The initial balance
    is the first *hour*, which is a profile trader's unit and not a
    causal one here: on a session that broke out at 10:00, half the
    initial balance is still in the future. It therefore sits with the
    non-causal keys despite being the natural denominator for expansion.
    """
    ib_hi = max(b.high for b in bars[:IB_BARS]) if len(bars) >= IB_BARS else None
    ib_lo = min(b.low for b in bars[:IB_BARS]) if len(bars) >= IB_BARS else None
    hi = max(b.high for b in bars)
    lo = min(b.low for b in bars)
    or_hi = max(b.high for b in bars[:OR_BARS])
    or_lo = min(b.low for b in bars[:OR_BARS])
    o = bars[0].open
    return {
        # --- causal at a 10:00 entry: nothing past bar six is read
        "open_type": open_type(bars),
        "or_range_pct": round(100.0 * (or_hi - or_lo) / o, 4) if o else None,
        "or_close_position": round(
            (bars[OR_BARS - 1].close - or_lo) / (or_hi - or_lo), 4)
        if or_hi > or_lo else 0.5,
        "or_efficiency": round(
            abs(bars[OR_BARS - 1].close - o) / (or_hi - or_lo), 4)
        if or_hi > or_lo else 0.0,
        # --- NOT causal for this session; legitimate only as yesterday's
        "day_type": day_type(bars),
        "ib_range_pct": round(100.0 * (ib_hi - ib_lo) / o, 4)
        if ib_hi is not None and o else None,
        "day_range_pct": round(100.0 * (hi - lo) / o, 4) if o else None,
        "expansion_over_ib": round((hi - lo) / (ib_hi - ib_lo), 4)
        if ib_hi is not None and ib_hi > ib_lo else None,
        "close_position": round((bars[-1].close - lo) / (hi - lo), 4)
        if hi > lo else 0.5,
        "directional_efficiency": round(
            abs(bars[-1].close - o) / (hi - lo), 4) if hi > lo else 0.0,
    }


CAUSAL_KEYS = ("open_type", "or_range_pct", "or_close_position", "or_efficiency")
NON_CAUSAL_KEYS = ("day_type", "ib_range_pct", "day_range_pct",
                   "expansion_over_ib", "close_position",
                   "directional_efficiency")
