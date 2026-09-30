"""P818 — the battery every finding has to survive.

The brief's rule is that no finding survives because it is profitable;
it survives because attempts to destroy it failed. This module is
those attempts. Each one removes a different kind of support, and a
result that only survives some of them is reported as surviving some
of them.

**Leave one year out, leave one instrument out.** The cheapest and
most revealing: an effect carried by 2020, or by NQ, is a fact about
2020 or about NQ.

**Placebos, which are the part usually skipped.** A placebo is a
treatment that cannot work. If it does, the machinery is measuring
itself. Three are implemented, and the third is the one that matters
for this programme:

* a *reversed tape*, where each session's bars are played backwards,
  keeping every marginal distribution and destroying only the arrow of
  time;
* a *scrambled tape*, where each session's bars are reordered at
  random, keeping the day's distribution and destroying its shape;
* a *displaced anchor*, where the identical rule is applied to a range
  starting at 13:00 rather than at the open. If the edge is a
  market-open effect, this is where it should disappear — and if it
  does not disappear, the "market-open effect" was a statement about
  arithmetic on intraday bars, not about the opening auction.
"""

from __future__ import annotations

import copy
import random
from array import array

import engine as eng
from stats import from_sums


def leave_one_out(groups: dict[str, list[float]]) -> dict:
    """Refit the pooled mean with each group removed in turn."""
    all_v = [v for g in groups.values() for v in g]
    if len(all_v) < 30:
        return {"ran": False}
    n = len(all_v)
    tot = sum(all_v)
    tot2 = sum(v * v for v in all_v)
    full = from_sums(n, tot, tot2)
    rows = []
    for k, g in sorted(groups.items()):
        if len(g) >= n - 10:
            continue
        s = sum(g)
        s2 = sum(v * v for v in g)
        st = from_sums(n - len(g), tot - s, tot2 - s2)
        rows.append({"dropped": k, "n": st["n"],
                     "mean": round(st["mean"], 5),
                     "t": round(st["t"], 3) if st["t"] is not None else None,
                     "delta": round(st["mean"] - full["mean"], 5),
                     "group_mean": round(s / len(g), 5),
                     "group_n": len(g)})
    rows.sort(key=lambda r: r["mean"])
    return {
        "ran": True,
        "full_mean": round(full["mean"], 5),
        "full_t": round(full["t"], 3),
        "worst_drop": rows[0] if rows else None,
        "best_drop": rows[-1] if rows else None,
        "all_positive_without_any_one": all(r["mean"] > 0 for r in rows),
        "all_t_above_2_without_any_one": all((r["t"] or 0) > 2
                                             for r in rows),
        "rows": rows,
    }


# --------------------------------------------------------------- placebos

def reversed_session(s):
    """The same session played backwards. Identical marginals, no arrow."""
    t = _shallow(s)
    n = len(s.o)
    # Reversing a candle series means swapping each bar's open and
    # close as well as reversing their order, or the synthetic tape
    # has a systematic drift the real one does not.
    t.o = array("d", [s.c[n - 1 - i] for i in range(n)])
    t.c = array("d", [s.o[n - 1 - i] for i in range(n)])
    t.h = array("d", [s.h[n - 1 - i] for i in range(n)])
    t.l = array("d", [s.l[n - 1 - i] for i in range(n)])
    t.v = array("d", [s.v[n - 1 - i] for i in range(n)])
    return t


def scrambled_session(s, rng):
    """The same bars in a random order. Keeps the day, destroys its shape."""
    t = _shallow(s)
    n = len(s.o)
    order = list(range(n))
    rng.shuffle(order)
    t.o = array("d", [s.o[i] for i in order])
    t.c = array("d", [s.c[i] for i in order])
    t.h = array("d", [s.h[i] for i in order])
    t.l = array("d", [s.l[i] for i in order])
    t.v = array("d", [s.v[i] for i in order])
    return t


def _shallow(s):
    return copy.copy(s)


def run_rule(sessions, *, or_bars: int, last_bar: int, target: float,
             logic: str = "immediate", floor: float = 0.0,
             anchor: int = 0) -> list[float]:
    """The reference rule, on whatever tape it is handed.

    `anchor` displaces the opening range away from the open, which is
    the placebo that tests the market-open claim directly: at
    anchor 42 the range is 13:00 to 13:30 and everything else about
    the rule is identical.
    """
    out = []
    for s in sessions:
        n = len(s)
        a = anchor
        if a + or_bars >= n:
            continue
        hi = max(s.h[i] for i in range(a, a + or_bars))
        lo = min(s.l[i] for i in range(a, a + or_bars))
        if hi - lo < floor:
            continue
        got = eng.find_entry_from(s, a, or_bars, min(a + last_bar, n - 1),
                                  logic, hi, lo, 0.0)
        if got is None:
            continue
        _i, fill, d, start = got
        if start >= n:
            continue
        risk = (fill - (lo if d > 0 else hi)) * d
        if risk < floor:
            continue
        rmax, rmin = eng.runners(s, start)
        r, _why, _xb = eng.resolve(fill, d, risk, target, rmax, rmin,
                                   s.c[-1])
        out.append(r)
    return out


def placebo_suite(sessions, *, or_bars: int, last_bar: int, target: float,
                  floor: float, seed: int = 818,
                  anchors=(0, 18, 42)) -> dict:
    """The real tape, two destroyed tapes, and three anchors."""
    rng = random.Random(seed)
    real = run_rule(sessions, or_bars=or_bars, last_bar=last_bar,
                    target=target, floor=floor)
    rev = run_rule([reversed_session(s) for s in sessions],
                   or_bars=or_bars, last_bar=last_bar, target=target,
                   floor=floor)
    scr = run_rule([scrambled_session(s, rng) for s in sessions],
                   or_bars=or_bars, last_bar=last_bar, target=target,
                   floor=floor)

    def stat(v):
        if len(v) < 30:
            return {"n": len(v)}
        st = from_sums(len(v), sum(v), sum(x * x for x in v))
        return {"n": st["n"], "mean": round(st["mean"], 5),
                "t": round(st["t"], 3)}

    by_anchor = {}
    for a in anchors:
        v = run_rule(sessions, or_bars=or_bars, last_bar=last_bar,
                     target=target, floor=floor, anchor=a)
        by_anchor[f"bar_{a}"] = stat(v)
    return {"real": stat(real), "reversed_tape": stat(rev),
            "scrambled_tape": stat(scr), "by_anchor": by_anchor}


def multiplicity(n_tested: int, p_values: list[float]) -> dict:
    """Benjamini-Hochberg beside Bonferroni, and the count that matters.

    Reported together on purpose. Bonferroni answers "is any of these
    real", which is the question a family-wise maximum statistic also
    answers and answers better. Benjamini-Hochberg answers "of the ones
    I would act on, what share are noise", which is the question a
    deployment actually faces when it picks a basket of configurations.
    """
    m = max(n_tested, len(p_values))
    if not p_values:
        return {"tested": m, "survive_bonferroni": 0, "survive_bh": 0}
    ps = sorted(p_values)
    bonf = sum(1 for p in ps if p < 0.05 / m)
    k = 0
    for i, p in enumerate(ps, start=1):
        if p <= 0.05 * i / m:
            k = i
    return {"tested": m, "nominally_significant": sum(1 for p in ps
                                                      if p < 0.05),
            "expected_false_at_05": round(0.05 * m, 1),
            "survive_bonferroni": bonf,
            "bonferroni_threshold": 0.05 / m,
            "survive_bh_fdr05": k,
            "smallest_p": ps[0]}
