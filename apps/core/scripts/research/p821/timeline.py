"""P821 Q3, Q4, Q8 — what is knowable at each moment of the opening auction.

A static forecast made at 10:00 throws away the fact that the auction
was observable for two hours before that and that the range was
observable while it formed. This module builds the feature vector a
model could legitimately have had at each of nine clock times, so that
the same tree node can be re-estimated at each and the *arrival of
information* can be measured rather than assumed.

The causal rule is absolute and it is the only thing that makes the
sequence meaningful: a snapshot at time T may read bars that CLOSED at
or before T and nothing else. A five-minute bar stamped 09:40 covers
09:40-09:45 and is therefore not available at 09:40; the snapshot at
09:45 is the first that may see it. Getting this wrong by one bar
would manufacture exactly the pattern the module is looking for --
probabilities sharpening as the open approaches -- out of nothing.

**Pre-open snapshots read the overnight session only.** They are built
from the corrected overnight window (P819 found the original contained
the session's own afternoon), and the quantities are deliberately
simple: where price is in its overnight range, how far it has come,
how volatile the night was, how it sits against the prior close. These
are the things a person actually looks at before an open.

**In-range snapshots read the partial range.** At 09:35 one bar has
closed and the "range" is one bar wide; by 10:00 six have. The
partial-range features are normalised by the partial width, so they
are comparable across clocks rather than growing with the window.
"""

from __future__ import annotations

from math import log, sqrt

# Clock, and how many five-minute RTH bars have CLOSED by then.
# 09:30 opens the session, so the bar covering 09:30-09:35 has closed
# by 09:35 and not before.
CLOCKS = (("08:00", -1), ("09:00", -1), ("09:15", -1), ("09:25", -1),
          ("09:30", 0), ("09:35", 1), ("09:40", 2), ("09:45", 3),
          ("10:00", 6))

PREOPEN_MINUTE = {"08:00": -90, "09:00": -30, "09:15": -15, "09:25": -5,
                  "09:30": 0}


def _overnight_upto(s, minute: int):
    """Overnight bars whose minute is at or before `minute`.

    `on_m` holds minutes relative to the session open, negative before
    it, with the previous evening shifted back by a day so the window
    reads in order -- the arrangement P819's fix established.
    """
    idx = [i for i, m in enumerate(s.on_m) if m <= minute]
    return idx


def preopen(s, clock: str) -> dict:
    """What the overnight tape says by `clock`, which is before the open."""
    cut = PREOPEN_MINUTE.get(clock, 0)
    idx = _overnight_upto(s, cut)
    if len(idx) < 12:
        return {}
    h = [s.on_h[i] for i in idx]
    low = [s.on_l[i] for i in idx]
    c = [s.on_c[i] for i in idx]
    v = [s.on_v[i] for i in idx]
    hi, lo, last, first = max(h), min(low), c[-1], c[0]
    rng = hi - lo
    pc = s.prev_close
    if not pc or pc <= 0 or last <= 0:
        return {}
    rets = [log(c[i] / c[i - 1]) for i in range(1, len(c))
            if c[i] > 0 and c[i - 1] > 0]
    rv = None
    if len(rets) > 4:
        m = sum(rets) / len(rets)
        rv = sqrt(sum((x - m) ** 2 for x in rets) / (len(rets) - 1))
    tot = sum(v) or 0.0
    return {
        # where price sits in the night's own range
        "pre_range_position": (last - lo) / rng if rng > 0 else None,
        "pre_range_width_bp": (rng / pc) * 1e4,
        "pre_return_bp": (log(last / first)) * 1e4 if first > 0 else None,
        "pre_gap_bp": (log(last / pc)) * 1e4,
        "pre_rv_bp": (rv * 1e4) if rv else None,
        "pre_bars": len(idx),
        "pre_volume": tot,
        # how much of the night's travel ended up as net movement:
        # near one is a drive, near zero is a rotation
        "pre_efficiency": (abs(last - first) / rng) if rng > 0 else None,
    }


def inrange(s, bars: int) -> dict:
    """What the forming opening range says once `bars` have closed."""
    if bars <= 0 or bars > len(s.c):
        return {}
    hi = max(s.h[i] for i in range(bars))
    lo = min(s.l[i] for i in range(bars))
    rng = hi - lo
    op, last = s.o[0], s.c[bars - 1]
    if rng <= 0 or op <= 0:
        return {}
    vol = sum(s.v[i] for i in range(bars))
    body = sum(abs(s.c[i] - s.o[i]) for i in range(bars))
    span = sum(s.h[i] - s.l[i] for i in range(bars)) or 1e-12
    turns = 0
    prev = 0.0
    for i in range(1, bars):
        d = s.c[i] - s.c[i - 1]
        if d * prev < 0:
            turns += 1
        if d != 0:
            prev = d
    return {
        "or_width_bp": (rng / op) * 1e4,
        "or_position": (last - lo) / rng,
        "or_drive": (last - op) / rng,
        "or_body_share": body / span,
        "or_rotation": turns / max(bars - 1, 1),
        "or_volume": vol,
        "or_bars_closed": bars,
        # how much of the range was already in place after the first bar
        "or_built_early": ((max(s.h[0], s.l[0]) - min(s.h[0], s.l[0]))
                           + (s.h[0] - s.l[0])) / (2 * rng),
    }


def snapshots(s) -> dict:
    """Every clock's feature vector for one session.

    Later clocks include the earlier clocks' features, because a model
    at 10:00 has not forgotten what it saw at 09:00. The point of the
    sequence is what each tick ADDS, and that is only visible if the
    vector is cumulative.
    """
    out: dict = {}
    carried: dict = {}
    for clock, bars in CLOCKS:
        if bars < 0 or clock == "09:30":
            f = preopen(s, clock)
            carried.update({f"{k}@{clock}": v for k, v in f.items()})
            # the latest value of each pre-open quantity, un-suffixed
            carried.update(f)
        else:
            f = inrange(s, bars)
            carried.update(f)
        out[clock] = dict(carried)
    return out


NAMES_PREOPEN = ("pre_range_position", "pre_range_width_bp",
                 "pre_return_bp", "pre_gap_bp", "pre_rv_bp",
                 "pre_efficiency", "pre_volume", "pre_bars")
NAMES_INRANGE = ("or_width_bp", "or_position", "or_drive",
                 "or_body_share", "or_rotation", "or_volume",
                 "or_built_early", "or_bars_closed")
NAMES = NAMES_PREOPEN + NAMES_INRANGE
