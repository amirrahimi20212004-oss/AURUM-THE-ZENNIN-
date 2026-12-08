"""R1 round-number event detection (frozen rules; R1_STAGE0_DESIGN.md §2-§3). Causal: every decision uses bars up to the
current bar only. Nothing here computes a post-completion (forward) return.

Per RTH session (09:30-15:59 ET, 1-minute bars of one contract), for each level L on a grid and each approach direction:
  ARMED (up)  : some bar since the session start / the last completion at L closed <= L - A, and no bar since then traded >= L
  TOUCH       : first bar with high >= L while armed  -> event opens
  PENETRATION : traded beyond L by >= 1 tick (high >= L + 0.25) at any bar before completion
  CROSS       : first bar from the touch bar on whose close >= L + 0.25 (a 1-minute close beyond L)  -> completion
  REJECT      : first bar (before any CROSS) whose low <= L - D  -> completion (touch without crossing; a FAILED CROSSING if
                penetration occurred, a PURE TOUCH otherwise)
  Same bar meets both: the close decides -> CROSS.
  TIMEOUT     : neither within T minutes, or session end / last eligible completion minute -> UNRESOLVED (excluded)
Downward approaches mirror all rules. A = 1.0 u, D = 0.5 u, T = 60 min; u = trailing volatility unit (point in time).
"""
from __future__ import annotations

import numpy as np

TICK = 0.25
A_MULT, D_MULT, T_MIN = 1.0, 0.5, 60
LAST_COMPLETION_IDX = 359          # bar index from 09:30: completion at or before the 15:29 bar (outcome window stays in RTH)
GRID = 100.0
PLACEBO_OFFSETS = np.r_[np.arange(10, 21), np.arange(30, 41), np.arange(60, 71), np.arange(80, 91)].astype(float)


def levels_near(lo, hi, offset=0.0, spacing=GRID):
    k0, k1 = int(np.floor((lo - offset) / spacing)) - 1, int(np.ceil((hi - offset) / spacing)) + 1
    return [k * spacing + offset for k in range(k0, k1 + 1)]


def detect(o, h, l, c, u, offset=0.0):
    """o,h,l,c: arrays of one session's RTH 1-minute bars (index 0 = 09:30). u: volatility unit (points, from prior
    sessions). Returns a list of event dicts (one per resolved or unresolved interaction)."""
    n = len(c)
    A, D = A_MULT * u, D_MULT * u
    out = []
    for L in levels_near(np.nanmin(l), np.nanmax(h), offset):
        for d in (+1, -1):                                   # +1 approach from below (upward), -1 from above
            armed, i = False, 0
            while i < n:
                if not armed:
                    if (d == 1 and c[i] <= L - A) or (d == -1 and c[i] >= L + A):
                        armed = True
                    i += 1
                    continue
                touched = h[i] >= L if d == 1 else l[i] <= L
                if not touched:
                    i += 1
                    continue
                # event opens at bar i
                start, pen, typ, j = i, False, "UNRESOLVED", i
                while j < n and j - start < T_MIN and j <= LAST_COMPLETION_IDX:
                    pen = pen or ((h[j] >= L + TICK) if d == 1 else (l[j] <= L - TICK))
                    crossed = c[j] >= L + TICK if d == 1 else c[j] <= L - TICK
                    rejected = l[j] <= L - D if d == 1 else h[j] >= L + D
                    if crossed:
                        typ = "CROSS"
                        break
                    if rejected:
                        typ = "REJECT_PENETRATED" if pen else "REJECT_PURE_TOUCH"
                        break
                    j += 1
                out.append(dict(level=L, offset=offset, direction=d, open_idx=start,
                                complete_idx=(j if typ != "UNRESOLVED" else None), type=typ, penetrated=bool(pen),
                                ref_price=(float(c[j]) if typ != "UNRESOLVED" else None)))
                armed = False                                 # must re-arm (move >= A away) before a new event at L, d
                i = (j + 1) if typ != "UNRESOLVED" else (j if j > start else start + 1)
    return out
