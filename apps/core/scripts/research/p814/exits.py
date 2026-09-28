"""P814 exits — every structure the brief names, over one stored path.

The published rule takes a ten-to-one target, a one-R stop and a close
exit. P810 showed the ten-R channel decays while the time exit does not;
P812 measured the split precisely (+0.257 R per trade from targets,
+0.550 from the close). That makes the ten is-it-right question worth
asking, and P814 is the first milestone permitted to ask it.

Every function here takes a `TradePath` and returns `(r, reason, bar)`.
They share three conventions, and they share them so that the comparison
between exits is a comparison of exits:

* **the stop wins a tied bar** — if a bar contains both the exit level
  and the stop, the stop is taken. P804's convention, applied to every
  candidate including the ones it hurts;
* **the stop is never moved above breakeven by the rule itself** unless
  the rule is explicitly a trailing one;
* **an unresolved trade liquidates at the session close**, at the last
  bar's close, exactly as the published rule does.

Nothing here is fitted. Each structure is a named, fixed rule evaluated
once; the grid over target multiples is a grid, not a search, and every
rung of it is reported including the bad ones.
"""

from __future__ import annotations

import math

# The target grid the brief asks for, plus the published 10 for reference.
TARGETS = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0)
# Time cuts, in minutes from entry, on five-minute bars.
TIME_CUTS = (15, 30, 60, 90, 120)


def _close_out(p) -> tuple[float, str, int]:
    return (p.cl[-1] if p.bars else 0.0), "close", p.bars - 1


def fixed_target(p, multiple: float) -> tuple[float, str, int]:
    """Stop at -1R, target at +`multiple`R, else the close."""
    for i in range(p.bars):
        if p.dn[i] <= -1.0:
            return -1.0, "stop", i
        if p.up[i] >= multiple:
            return multiple, "target", i
    return _close_out(p)


def no_target(p) -> tuple[float, str, int]:
    """Stop at -1R and nothing else: the close does all the work."""
    for i in range(p.bars):
        if p.dn[i] <= -1.0:
            return -1.0, "stop", i
    return _close_out(p)


def time_stop(p, minutes: int, *, target: float | None = None
              ) -> tuple[float, str, int]:
    """Abandon the trade after `minutes`, unless it has already resolved."""
    cut = max(1, minutes // 5)
    for i in range(min(cut, p.bars)):
        if p.dn[i] <= -1.0:
            return -1.0, "stop", i
        if target is not None and p.up[i] >= target:
            return target, "target", i
    if cut >= p.bars:
        return _close_out(p)
    return p.cl[cut - 1], "time", cut - 1


def breakeven_after(p, trigger: float, *, target: float | None = None
                    ) -> tuple[float, str, int]:
    """Move the stop to entry once the trade has shown `trigger` R.

    The move takes effect on the bar *after* the trigger, because a stop
    cannot be moved on the strength of a price the bar has not yet
    printed. That one-bar lag is the difference between a rule and a
    fantasy.
    """
    armed = False
    for i in range(p.bars):
        floor = 0.0 if armed else -1.0
        if p.dn[i] <= floor:
            return floor, ("breakeven" if armed else "stop"), i
        if target is not None and p.up[i] >= target:
            return target, "target", i
        if p.up[i] >= trigger:
            armed = True
    return _close_out(p)


def trailing_r(p, distance: float, *, arm: float = 0.0
               ) -> tuple[float, str, int]:
    """Trail the stop `distance` R below the best R seen so far.

    Armed once the trade has shown `arm` R. The trail is computed from
    the *previous* bars' high-water mark, never from the current bar's
    own extreme, so the rule could actually have been placed.
    """
    best = 0.0
    armed = arm <= 0.0
    for i in range(p.bars):
        floor = (best - distance) if armed else -1.0
        floor = max(floor, -1.0)
        if p.dn[i] <= floor:
            return floor, ("trail" if armed else "stop"), i
        if p.up[i] > best:
            best = p.up[i]
        if not armed and best >= arm:
            armed = True
    return _close_out(p)


def chandelier(p, atr_r: float, k: float) -> tuple[float, str, int]:
    """A trail set k average-true-ranges below the high-water mark.

    `atr_r` is the instrument's ATR expressed in this trade's own risk
    units, so the rule scales with volatility rather than with the stop.
    """
    return trailing_r(p, max(0.05, k * atr_r))


def partial(p, first: float, share: float, *, runner: float | None = None
            ) -> tuple[float, str, int]:
    """Take `share` of the position off at `first` R, run the rest.

    The runner keeps the original stop unless `runner` names a target.
    A partial cannot improve the worst case — the remainder still risks
    its full distance — so this tests whether giving up tail upside for
    a higher hit rate is worth it, which is the question a funded
    account actually faces.
    """
    taken = False
    booked = 0.0
    for i in range(p.bars):
        if p.dn[i] <= -1.0:
            rest = (1.0 - share) if taken else 1.0
            return booked + rest * -1.0, ("stop_after_partial" if taken
                                          else "stop"), i
        if not taken and p.up[i] >= first:
            taken = True
            booked = share * first
        if taken and runner is not None and p.up[i] >= runner:
            return booked + (1.0 - share) * runner, "target", i
    rest = (1.0 - share) if taken else 1.0
    return booked + rest * (p.cl[-1] if p.bars else 0.0), "close", p.bars - 1


def scale_out(p, rungs: tuple[tuple[float, float], ...]
              ) -> tuple[float, str, int]:
    """Book successive fractions at successive R levels; run the remainder."""
    booked = 0.0
    remaining = 1.0
    hit = 0
    for i in range(p.bars):
        if p.dn[i] <= -1.0:
            return booked + remaining * -1.0, "stop", i
        while hit < len(rungs) and p.up[i] >= rungs[hit][0]:
            level, share = rungs[hit]
            share = min(share, remaining)
            booked += share * level
            remaining -= share
            hit += 1
            if remaining <= 1e-9:
                return booked, "scaled_out", i
    return booked + remaining * (p.cl[-1] if p.bars else 0.0), "close", p.bars - 1


# --------------------------------------------------------------- catalogue

def catalogue(atr_r_of=None) -> dict:
    """Every exit structure under test, as name -> callable(path).

    `atr_r_of` supplies each trade's ATR in risk units for the
    volatility-scaled rules; when absent those rules are skipped rather
    than given a made-up constant.
    """
    out: dict = {}
    for m in TARGETS:
        out[f"target {m:g}R"] = lambda p, m=m: fixed_target(p, m)
    out["no target (stop and close only)"] = no_target
    for t in TIME_CUTS:
        out[f"time cut {t}m, 10R target"] = lambda p, t=t: time_stop(p, t, target=10.0)
        out[f"time cut {t}m, no target"] = lambda p, t=t: time_stop(p, t)
    for trig in (1.0, 2.0, 3.0):
        out[f"breakeven after {trig:g}R, 10R target"] = (
            lambda p, g=trig: breakeven_after(p, g, target=10.0))
        out[f"breakeven after {trig:g}R, no target"] = (
            lambda p, g=trig: breakeven_after(p, g))
    for d in (1.0, 1.5, 2.0, 3.0):
        out[f"trail {d:g}R"] = lambda p, d=d: trailing_r(p, d)
        out[f"trail {d:g}R armed at 2R"] = lambda p, d=d: trailing_r(p, d, arm=2.0)
    for first, share in ((1.0, 0.5), (2.0, 0.5), (3.0, 0.5), (2.0, 0.75)):
        out[f"take {share:.0%} at {first:g}R, run to close"] = (
            lambda p, f=first, s=share: partial(p, f, s))
        out[f"take {share:.0%} at {first:g}R, run to 10R"] = (
            lambda p, f=first, s=share: partial(p, f, s, runner=10.0))
    out["scale 1/3 at 1R, 2R, 4R"] = lambda p: scale_out(
        p, ((1.0, 1 / 3), (2.0, 1 / 3), (4.0, 1 / 3)))
    out["scale 1/2 at 2R, 1/2 at 5R"] = lambda p: scale_out(
        p, ((2.0, 0.5), (5.0, 0.5)))
    if atr_r_of is not None:
        # The conventional chandelier multiples are 2x to 4x ATR, and on
        # this strategy they are inoperative: the ORB stop has a median
        # width of fourteen cents while the daily ATR is measured in
        # dollars, so a trail two ATRs below the high-water mark sits
        # further away than the whole day's range and never binds. The
        # rule then silently degenerates to "no target", which is a
        # different structure wearing a chandelier's name. The tight
        # multiples are therefore included so the family says something,
        # and the conventional ones are kept so the degeneracy is on the
        # record rather than hidden by omission.
        for k in (0.25, 0.5, 1.0, 2.0, 3.0, 4.0):
            out[f"chandelier {k:g}xATR"] = (
                lambda p, k=k: chandelier(p, atr_r_of(p), k))
    return out


# ------------------------------------------------------------- evaluation

def evaluate(paths, rule, *, cents=0.0) -> dict:
    """One exit structure over a population, gross and net of per-share cost.

    Cost is charged per share round trip, which is what an equity account
    pays; a partial or a scale-out pays it on every leg, so the cost is
    multiplied by the number of fills the structure actually needs.
    """
    rs, legs = [], []
    reasons: dict[str, int] = {}
    burdens = []
    for p in paths:
        r, reason, _bar = rule(p)
        n_legs = 2.0 if reason in ("stop_after_partial", "scaled_out") else 1.0
        rs.append(r)
        legs.append(n_legs)
        burdens.append(n_legs * p.burden_per_cent())
        reasons[reason] = reasons.get(reason, 0) + 1
    n = len(rs)
    if not n:
        return {"n": 0}
    gross = sum(rs) / n
    burden = sum(burdens) / n
    net = gross - cents * burden * 100.0 if cents else gross
    m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n else float("nan")
    wins = [x for x in rs if x > 0]
    return {
        "n": n,
        "gross": round(gross, 5),
        "net": round(net, 5),
        "se": round(se, 5),
        "t": round(gross / se, 3) if se else None,
        "win_rate": round(len(wins) / n, 4),
        "mean_win": round(sum(wins) / len(wins), 4) if wins else None,
        "breakeven_cents": round(gross / burden, 3) if burden > 0 else None,
        "mean_legs": round(sum(legs) / n, 3),
        "reasons": {k: round(v / n, 4) for k, v in sorted(reasons.items())},
    }
