"""P814 survival — what a trade tells you about itself after it starts.

P812 established that the time exit carries most of the expectancy. That
raises a question none of the earlier milestones could ask, because none
of them had the path: **how early does a trade reveal what it will be?**

Three things are measured.

**Conditional expectancy given survival.** A trade that is still alive
after thirty minutes is a different object from one taken at random.
How different, and does the difference keep growing, decides whether
survival is itself a tradeable signal.

**Conditional expectancy given the mark.** Survival is binary; the R
standing at a checkpoint is not. If expectancy rises monotonically with
the mark, a trade can be *upgraded* - sized up, or held past a cut that
would otherwise close it. If trades sitting below some mark are
reliably worse than nothing, a trade can be *abandoned*.

**The cost of the information.** Waiting is not free: a trade abandoned
at thirty minutes has already paid the entry spread and will pay the
exit one, and a trade upgraded at thirty minutes has already given up
the move that got it there. Every figure is reported net as well as
gross so the reader can see what the waiting cost.

Nothing here modifies the rule. It measures what the rule's own trades
were doing while they ran.
"""

from __future__ import annotations

import math
from itertools import pairwise

CHECKPOINTS = (15, 30, 60, 90, 120)


def _bar_of(minutes: int) -> int:
    return max(1, minutes // 5)


def state_at(p, minutes: int):
    """Where the trade stood at a checkpoint: alive, stopped, or resolved.

    Returns (status, mark) where mark is the R at that bar's close for a
    live trade, the realised R for a resolved one.
    """
    cut = _bar_of(minutes)
    if cut >= p.bars:
        return "session_over", p.cl[-1] if p.bars else 0.0
    for i in range(cut):
        if p.dn[i] <= -1.0:
            return "stopped", -1.0
        if p.up[i] >= 10.0:
            return "target", 10.0
    return "alive", p.cl[cut - 1]


def _stats(rs):
    n = len(rs)
    if n < 30:
        return {"n": n}
    m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
    se = sd / math.sqrt(n)
    return {"n": n, "mean": round(m, 5), "se": round(se, 5),
            "t": round(m / se, 3) if se else None,
            "win_rate": round(sum(1 for x in rs if x > 0) / n, 4)}


def survival_curve(paths, *, cents=0.0) -> list[dict]:
    """Expectancy of the published rule, conditional on still being alive."""
    base = [p.published_r - cents * p.burden_per_cent() * 100.0 for p in paths]
    out = [{"checkpoint_minutes": 0, "share_alive": 1.0,
            **_stats(base), "label": "every trade"}]
    for t in CHECKPOINTS:
        alive, stopped = [], 0
        for p in paths:
            s, _ = state_at(p, t)
            if s in ("alive", "session_over"):
                alive.append(p.published_r - cents * p.burden_per_cent() * 100.0)
            elif s == "stopped":
                stopped += 1
        out.append({
            "checkpoint_minutes": t,
            "share_alive": round(len(alive) / len(paths), 4),
            "share_stopped_already": round(stopped / len(paths), 4),
            **_stats(alive),
            "label": f"alive at {t} minutes",
        })
    return out


def mark_ladder(paths, minutes: int, *, bands=(-1.0, -0.5, 0.0, 0.5, 1.0, 2.0),
                cents=0.0) -> list[dict]:
    """Final outcome, grouped by where the trade stood at a checkpoint.

    The bands are fixed R levels rather than quantiles, because the
    question is operational - *at this mark, do I stay in?* - and a
    quantile band cannot be acted on without knowing the distribution
    in advance.
    """
    rows = []
    buckets: dict[str, list] = {}
    for p in paths:
        s, mark = state_at(p, minutes)
        if s != "alive":
            continue
        label = f"< {bands[0]:+g}"
        for lo, hi in pairwise(bands):
            if lo <= mark < hi:
                label = f"{lo:+g} to {hi:+g}"
                break
        else:
            if mark >= bands[-1]:
                label = f">= {bands[-1]:+g}"
        buckets.setdefault(label, []).append(p)
    order = [f"< {bands[0]:+g}"] + [
        f"{lo:+g} to {hi:+g}" for lo, hi in pairwise(bands)
    ] + [f">= {bands[-1]:+g}"]
    for label in order:
        got = buckets.get(label, [])
        if len(got) < 30:
            continue
        rs = [p.published_r - cents * p.burden_per_cent() * 100.0 for p in got]
        rows.append({
            "mark_band": label,
            **_stats(rs),
            "share_of_live": round(len(got) / max(1, sum(
                len(v) for v in buckets.values())), 4),
            "eventual_target_rate": round(
                sum(1 for p in got if p.published_exit == "target") / len(got), 4),
            "eventual_stop_rate": round(
                sum(1 for p in got if p.published_exit == "stop") / len(got), 4),
        })
    return rows


def abandon_gain(paths, minutes: int, threshold: float, *, cents=0.0) -> dict:
    """What closing every trade below `threshold` at the checkpoint is worth.

    The abandoned trades are closed at the checkpoint's mark, which is a
    price that existed, and pay a second round trip for the privilege.
    The comparison is against leaving them alone.
    """
    kept, abandoned_actual, abandoned_if_held = [], [], []
    for p in paths:
        s, mark = state_at(p, minutes)
        cost = cents * p.burden_per_cent() * 100.0
        if s == "alive" and mark < threshold:
            abandoned_actual.append(mark - cost)
            abandoned_if_held.append(p.published_r - cost)
        else:
            kept.append(p.published_r - cost)
    n = len(paths)
    if len(abandoned_actual) < 30:
        return {"abandoned": len(abandoned_actual), "usable": False}
    before = (sum(kept) + sum(abandoned_if_held)) / n
    after = (sum(kept) + sum(abandoned_actual)) / n
    return {
        "usable": True,
        "checkpoint_minutes": minutes,
        "threshold_r": threshold,
        "abandoned": len(abandoned_actual),
        "share_abandoned": round(len(abandoned_actual) / n, 4),
        "abandoned_mean_if_held": round(
            sum(abandoned_if_held) / len(abandoned_if_held), 5),
        "abandoned_mean_if_cut": round(
            sum(abandoned_actual) / len(abandoned_actual), 5),
        "population_before": round(before, 5),
        "population_after": round(after, 5),
        "gain": round(after - before, 5),
    }
