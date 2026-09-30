"""P818 Phase 5 — what the position was before the open.

The opening range does not begin from nothing. Somebody is already
long or short, the gap says at what price the disagreement was settled
overnight, and the Asian and London sessions say whether that
settlement was one move or two opposing ones. This phase asks how much
of the opening auction's behaviour is inherited rather than created.

Instruments differ in what "overnight" even means. A CME contract
trades through the night and has a real overnight path; a CFD wrapper
may not. Every function here returns None rather than a zero when the
bars are absent, because a missing overnight is not a flat one.
"""

from __future__ import annotations

# Eastern-clock boundaries of the two foreign sessions. Both are
# approximations of a continuous market's conventional hours; they are
# fixed here rather than tuned, and named so a reader can disagree.
ASIA_START, ASIA_END = 19 * 60, 3 * 60          # 19:00 -> 03:00 next day
LONDON_START, LONDON_END = 3 * 60, 9 * 60 + 30  # 03:00 -> 09:30


def _window_return(s, lo: int, hi: int, wrap: bool):
    """Close-to-close return over an Eastern-minute window of the overnight.

    The overnight bars carry *this* session's Eastern date, so the
    evening bars are already stored under the morning's key and only
    the minute-of-day distinguishes them. A window that crosses
    midnight therefore wraps, and one that does not, does not.
    """
    m = s.on_m
    if len(m) < 2:
        return None
    if wrap:
        sel = [i for i in range(len(m)) if m[i] >= lo or m[i] < hi]
    else:
        sel = [i for i in range(len(m)) if lo <= m[i] < hi]
    if len(sel) < 2:
        return None
    a, b = s.on_c[sel[0]], s.on_c[sel[-1]]
    return (b - a) / a if a > 0 else None


def features(s, nb: int, hist: dict) -> dict:
    prev = s.prev_close
    op = s.o[0]
    gap = (op - prev) / prev if prev else None

    on_hi = max(s.on_h) if len(s.on_h) else None
    on_lo = min(s.on_l) if len(s.on_l) else None
    on_first = s.on_c[0] if len(s.on_c) else None

    # Where in the overnight range the regular session opened. An open
    # at the top of the overnight range is a different inheritance from
    # an open in the middle of it, even at the same gap.
    if on_hi is not None and on_lo is not None and on_hi > on_lo:
        inventory = (op - on_lo) / (on_hi - on_lo)
    else:
        inventory = None

    overnight_return = (op - on_first) / on_first if on_first else None
    asia = _window_return(s, ASIA_START, ASIA_END, True)
    london = _window_return(s, LONDON_START, LONDON_END, False)
    alignment = None
    if asia is not None and london is not None:
        alignment = 1 if asia * london > 0 else (0 if asia * london == 0
                                                 else -1)

    # The gap-fill prior is empirical and strictly backward-looking:
    # among prior sessions whose gap was the same sign and a similar
    # size, how often did price trade back to the previous close before
    # the opening range ended. Computed by the caller over history.
    fill_prior = hist.get("gap_fill_prior")

    # Whether *this* gap filled inside the opening range is causal only
    # at the end of the range, which is where every entry begins.
    filled = None
    if gap is not None and prev:
        or_hi = max(s.h[i] for i in range(nb))
        or_lo = min(s.l[i] for i in range(nb))
        filled = 1 if (or_lo <= prev <= or_hi) else 0

    return {
        "on_gap": gap,
        "on_gap_dir": (0 if gap is None else
                       (1 if gap > 0 else (-1 if gap < 0 else 0))),
        "on_gap_abs": abs(gap) if gap is not None else None,
        "on_return": overnight_return,
        "on_asia_return": asia,
        "on_london_return": london,
        "on_alignment": alignment,
        "on_inventory": inventory,
        "on_gap_fill_prior": fill_prior,
        "on_gap_filled_in_or": filled,
    }


NAMES = ("on_gap", "on_gap_dir", "on_gap_abs", "on_return", "on_asia_return",
         "on_london_return", "on_alignment", "on_inventory",
         "on_gap_fill_prior", "on_gap_filled_in_or")
