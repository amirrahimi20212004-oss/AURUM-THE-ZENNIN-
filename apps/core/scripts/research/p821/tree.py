"""P821 Q9 — the opening range as a cascade of small measurable events.

Twenty milestones tried to predict one thing: whether an opening-range
breakout makes money. That is a single hard question whose answer is
mostly noise. This module replaces it with a chain of easier ones:

    the range forms
      -> does price leave it PROMPTLY?          P(break)
        -> does it avoid an immediate whipsaw?  P(hold | break)
          -> does it extend half a stop?        P(0.5R | hold)
            -> a full stop?                     P(1R | 0.5R)
              -> two?                           P(2R | 1R)
                -> three?                       P(3R | 2R)

Each link is a conditional probability estimated on the subset that
reached the previous node, so each has its own sample, its own base
rate and its own calibration. The product reconstructs the thing
nobody could predict, and the factors say *where* it is lost.

**Why this is not just a different way of writing the same number.**
A rule's expectancy mixes a dozen effects into one scalar. The
cascade separates them: a state that raises P(break) and lowers
P(2R | 1R) is invisible in expectancy and obvious here. P820 found
that the auction forecasts how far price travels and not which way --
this is the decomposition in which "how far" is a measurable sequence
rather than a single regression target.

**R is defined once, by the stop.** P820's measurement was that the
stop width sets both the risk and the cost, and that a 1.5-range-width
stop is where signal-to-friction peaks. That is the geometry used
here, fixed, because this milestone is forbidden from searching for
parameters and the parameter has already been chosen on evidence.

**The first two nodes were degenerate in the first version and the
definitions here are the repair.** Measured as "does price leave the
range at any time before the close", P(break) came out at 0.9939, and
"survives its first retest" -- counting a break that was never tested
as survived -- came out at 0.9961. Both are true and neither is a
decision. Over six and a half hours a thirty-minute range is almost
always exited, so **"no break" is not a state that exists at the
session horizon**; what varies is *when*. And a stop at one and a half
range widths is rarely reached before price revisits the edge, so
"survived a retest" was mostly "was never retested".

So both are redefined to be about things that actually differ between
sessions:

* **break** -- price leaves the range within `prompt_bars` of the
  range closing, which is a window a trader can wait out. The
  unconditional "ever breaks" rate is still computed and reported as
  context, because its being ~1 is itself the finding that killed the
  original node.
* **hold** -- having broken, price does not trade through the OPPOSITE
  edge of the range within `prompt_bars` of the break. That is a
  whipsaw test rather than a retest test: coming back to the broken
  edge is ordinary, crossing the whole range is the event that hurts.

  An earlier version defined hold as "reaches half a stop before
  crossing the far edge", which made the next node degenerate at
  P = 0.9991 -- having required half a stop to hold, asking whether
  it reached half a stop is not a question. The two nodes now measure
  different things: hold is about the near term and a direction, r05
  is about distance.

A break and its test are still never allowed to share a bar: the hold
test is exposed from the bar after the break.
"""

from __future__ import annotations

NODES = ("break", "hold", "r05", "r10", "r20", "r30")

LABELS = {
    "break": "price leaves the range within the prompt window",
    "hold": "no whipsaw across the far edge within 30 min of the break",
    "r05": "extends half a stop",
    "r10": "extends one stop",
    "r20": "extends two stops",
    "r30": "extends three stops",
}

# Each node's parent: the subset it is conditional on. None = all sessions.
PARENT = {"break": None, "hold": "break", "r05": "hold",
          "r10": "r05", "r20": "r10", "r30": "r20"}

STOP_WIDTH = 1.5        # range widths; P820's signal-to-friction peak
PROMPT_BARS = 6         # 30 minutes after the range closes


def walk(s, nb: int, last_bar: int, *, stop_mult: float = STOP_WIDTH,
         prompt_bars: int = PROMPT_BARS) -> dict:
    """Resolve one session into the cascade, with the path quantities.

    Returns a dict whose node keys are 1, 0 or None -- None meaning the
    node was never reached, so it is excluded from that node's sample
    rather than counted as a failure. Mixing "did not happen" with
    "never had the chance" is the error this structure exists to avoid.
    """
    n = len(s.c)
    last = min(last_bar, n - 1)
    if last <= nb:
        return {"ran": False}
    or_hi = max(s.h[i] for i in range(nb))
    or_lo = min(s.l[i] for i in range(nb))
    w = or_hi - or_lo
    if w <= 0:
        return {"ran": False}
    risk = stop_mult * w

    out: dict = {"ran": True, "or_high": or_hi, "or_low": or_lo,
                 "width": w, "risk": risk}
    for k in NODES:
        out[k] = None

    # --- node 1: does price leave the range, promptly? -----------------
    # The scan runs to the close so that "ever breaks" and the time to
    # break are both recorded; the NODE is the prompt window.
    bi = d = fill = None
    for i in range(nb, last + 1):
        up = s.h[i] >= or_hi
        dn = s.l[i] <= or_lo
        if up and dn:
            # Both edges in one bar: unresolvable at this resolution.
            # Recorded, and the session is treated as no-break rather
            # than as a free choice of the convenient side.
            out["ambiguous_first_bar"] = True
            continue
        if up:
            bi, d, fill = i, 1, max(or_hi, s.o[i])
            break
        if dn:
            bi, d, fill = i, -1, min(or_lo, s.o[i])
            break
    out["ever_breaks"] = 1 if bi is not None else 0
    prompt = bi is not None and (bi - nb) < prompt_bars
    out["break"] = 1 if prompt else 0
    if bi is None:
        out["break_dir"] = 0
        return out
    out.update({"break_bar": bi, "break_dir": d, "entry": fill,
                "break_minutes": (bi - nb) * 5})
    if not prompt:
        # It broke, but outside the window the trader was waiting in.
        # Everything downstream is conditional on the node, so the rest
        # of the cascade is left as None rather than measured on a
        # trade that would not have been taken.
        return out

    edge = or_hi if d > 0 else or_lo
    targets = {"r05": fill + d * 0.5 * risk, "r10": fill + d * risk,
               "r20": fill + d * 2 * risk, "r30": fill + d * 3 * risk}

    # --- node 2: does it avoid an immediate whipsaw? -------------------
    # Price crossing the FAR edge of the range within prompt_bars of
    # the break. Exposed from the bar after the break, so one bar
    # cannot both break and fail. Nothing here refers to the R ladder,
    # so the next node stays a real question.
    far = or_lo if d > 0 else or_hi
    out["hold"] = 1
    retested = False
    window = min(bi + prompt_bars, last)
    for j in range(bi + 1, window + 1):
        back = (s.l[j] <= edge) if d > 0 else (s.h[j] >= edge)
        retested = retested or back
        crossed = (s.l[j] <= far) if d > 0 else (s.h[j] >= far)
        if crossed:
            out["hold"] = 0
            out["whipsaw_bar"] = j
            break
    out["retested"] = int(retested)
    if out["hold"] == 0:
        out["mfe_r"] = _mfe(s, bi, last, d, fill, risk)
        out["mae_r"] = -_mae(s, bi, last, d, fill, risk)
        out["exit_bar"] = out.get("whipsaw_bar", last)
        out["duration_min"] = (out["exit_bar"] - bi) * 5
        return out

    # --- nodes 3-6: how far does it extend? ----------------------------
    reached = {}
    for k in ("r05", "r10", "r20", "r30"):
        reached[k] = None
    cur = bi
    worst = 0.0
    for k, lvl in (("r05", targets["r05"]), ("r10", targets["r10"]),
                   ("r20", targets["r20"]), ("r30", targets["r30"])):
        hit = None
        for j in range(cur, last + 1):
            adverse = ((fill - s.l[j]) if d > 0 else (s.h[j] - fill)) / risk
            worst = max(worst, adverse)
            if adverse >= 1.0:
                break
            got = (s.h[j] >= lvl) if d > 0 else (s.l[j] <= lvl)
            if got:
                hit = j
                break
        if hit is None:
            reached[k] = 0
            break
        reached[k] = 1
        cur = hit
        out[f"{k}_bar"] = hit
    for k, v in reached.items():
        out[k] = v

    out["mae_r"] = -min(worst, 1.0)
    out["mfe_r"] = _mfe(s, bi, last, d, fill, risk)
    out["exit_bar"] = cur
    out["duration_min"] = (cur - bi) * 5
    return out


def _mae(s, lo: int, hi: int, d: int, fill: float, risk: float) -> float:
    """Maximum adverse excursion in R over [lo, hi], capped at the stop."""
    worst = 0.0
    for j in range(lo, hi + 1):
        adv = ((fill - s.l[j]) if d > 0 else (s.h[j] - fill)) / risk
        worst = max(worst, adv)
    return min(worst, 1.0)


def _mfe(s, lo: int, hi: int, d: int, fill: float, risk: float) -> float:
    """Maximum favourable excursion in R over [lo, hi]."""
    best = 0.0
    for j in range(lo, hi + 1):
        fav = ((s.h[j] - fill) if d > 0 else (fill - s.l[j])) / risk
        best = max(best, fav)
    return best


def chain(rows, nodes=NODES) -> dict:
    """Base rates for every node, each on the subset that reached it."""
    out = {}
    cum = 1.0
    for k in nodes:
        v = [r[k] for r in rows if r.get(k) is not None]
        if not v:
            out[k] = {"n": 0}
            continue
        p = sum(v) / len(v)
        cum *= p
        out[k] = {"n": len(v), "p": p, "cumulative": cum,
                  "parent": PARENT[k]}
    return out
