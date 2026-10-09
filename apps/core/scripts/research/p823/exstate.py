"""P823 Q7 — an execution-state taxonomy built only from what bars show.

The brief names nine states: thin, thick, vacuum, absorption,
exhaustion, replenishment, sweep, initiative, passive. Several of them
are book concepts. Absorption means resting size soaking an aggressor;
a bar can show the footprint that leaves (volume up, range flat) but
cannot show the resting size, so what is classified here is the
footprint and it is named for the footprint.

Every state is computed on a window that CLOSES BEFORE the decision
second, so the classification is available at the moment it would be
used. Two axes carry it, each normalised inside the instrument-day so
that a "busy" second means busy for that instrument on that day rather
than busy compared with silver in 2025:

    range rate    price travelled per second
    volume rate   contracts per second

    high range, low volume    VACUUM        price moves on nothing
    low range, high volume    ABSORPTION    size trades, price does not
    high range, high volume   INITIATIVE    a real move with size
    low range, low volume     QUIET         nothing happening
    directional run           SWEEP         consecutive seconds one way

SWEEP is tested first because it is a statement about sequence rather
than about level, and a sweep is usually also an initiative second;
reporting it as initiative would lose the thing that distinguishes it.
"""

from __future__ import annotations

STATES = ("SWEEP", "VACUUM", "ABSORPTION", "INITIATIVE", "QUIET", "NORMAL")
WINDOW_S = 60
SWEEP_RUN = 5


def _median(v):
    s = sorted(v)
    return s[len(s) // 2] if s else 0.0


def day_scale(d, i0: int, i1: int) -> dict:
    """Per-second range and volume medians over the reference window."""
    rng = [d.h[i] - d.lo[i] for i in range(i0, i1)]
    vol = [d.v[i] for i in range(i0, i1)]
    return {"range": _median(rng) or 1e-12, "volume": _median(vol) or 1e-12}


def classify(d, i_at: int, scale: dict, window_s: int = WINDOW_S) -> dict:
    """The execution state of the `window_s` seconds ending at `i_at`.

    The window ends at the bar BEFORE `i_at`, never including it: the
    decision second is the thing being predicted, not an input.
    """
    t_end = d.ts[i_at]
    i_lo = i_at
    while i_lo > 0 and d.ts[i_lo - 1] >= t_end - window_s:
        i_lo -= 1
    if i_at - i_lo < 10:
        return {"state": "NORMAL", "range_rate": 1.0, "volume_rate": 1.0,
                "run": 0, "n": i_at - i_lo}
    rng = _median([d.h[i] - d.lo[i] for i in range(i_lo, i_at)])
    vol = _median([d.v[i] for i in range(i_lo, i_at)])
    rr, vr = rng / scale["range"], vol / scale["volume"]
    run, best = 0, 0
    prev = None
    for i in range(i_lo, i_at):
        step = d.c[i] - d.o[i]
        sgn = (step > 0) - (step < 0)
        run = run + 1 if (sgn and sgn == prev) else (1 if sgn else 0)
        best = max(best, run)
        prev = sgn if sgn else prev
    if best >= SWEEP_RUN and rr >= 1.0:
        st = "SWEEP"
    elif rr >= 1.25 and vr < 0.9:
        st = "VACUUM"
    elif rr < 0.8 and vr >= 1.1:
        st = "ABSORPTION"
    elif rr >= 1.25 and vr >= 1.1:
        st = "INITIATIVE"
    elif rr < 0.8 and vr < 0.9:
        st = "QUIET"
    else:
        st = "NORMAL"
    return {"state": st, "range_rate": rr, "volume_rate": vr,
            "run": best, "n": i_at - i_lo}
