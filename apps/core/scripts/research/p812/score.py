"""P812 quality score — can a trade be ranked before it is taken?

The brief forbids optimisation, so nothing here is fitted. The score is
built in three declared steps and each step's rule was written down
before the numbers were read:

1. **Rank features by how much they know**, using mutual information
   between the feature's decile and the trade's outcome class, and the
   classic information value against a binary "did this trade make
   money" target. Both are computed on the discovery years only.
2. **Keep only features that survived the family-wise permutation**, so
   that a feature cannot enter the score merely by being the best of
   eighty.
3. **Combine by rank averaging with declared signs.** Each surviving
   feature contributes its own within-instrument percentile, flipped if
   its discovery-set association was negative. No weights are estimated,
   because an estimated weight is a fitted parameter and this is not an
   optimisation.

The score is then cut at the top ten, twenty, thirty and fifty percent
and each slice is measured on data that had no part in building it.

A note on what "better" means. Selecting the trades with the highest
gross expectancy is not the same as selecting the best trades, because
the states with the highest gross expectancy in this strategy are the
states with the narrowest stops, and a narrow stop multiplies every
basis point of friction. Every slice is therefore reported gross and
net, and the net column is the one that decides.
"""

from __future__ import annotations

import math
from collections import defaultdict

import partition


def _deciles(rows, feature, k=10):
    slots = partition.ordered_groups(rows, feature, k)
    out = {}
    for b, g in enumerate(slots):
        for r in g:
            out[id(r)] = b
    return out, len(slots)


def mutual_information(rows, feature, *, k=10) -> float:
    """Between the feature's bucket and the trade's exit class, in bits.

    The exit class - stop, close, target - is the outcome the rule
    actually produces, and it carries more than the sign of R does.
    """
    buckets, nb = _deciles(rows, feature, k)
    if nb < 2:
        return float("nan")
    joint: dict[tuple[int, str], int] = defaultdict(int)
    px: dict[int, int] = defaultdict(int)
    py: dict[str, int] = defaultdict(int)
    n = 0
    for r in rows:
        b = buckets.get(id(r))
        if b is None:
            continue
        y = r["_exit"]
        joint[(b, y)] += 1
        px[b] += 1
        py[y] += 1
        n += 1
    if n < 100:
        return float("nan")
    mi = 0.0
    for (b, y), c in joint.items():
        p = c / n
        mi += p * math.log2(p / ((px[b] / n) * (py[y] / n)))
    return mi


def information_value(rows, feature, *, k=10) -> float:
    """Classic IV against a binary target: did the trade make money?"""
    buckets, nb = _deciles(rows, feature, k)
    if nb < 2:
        return float("nan")
    good: dict[int, int] = defaultdict(int)
    bad: dict[int, int] = defaultdict(int)
    for r in rows:
        b = buckets.get(id(r))
        if b is None:
            continue
        if r["_r"] > 0:
            good[b] += 1
        else:
            bad[b] += 1
    g, b_ = sum(good.values()), sum(bad.values())
    if g < 50 or b_ < 50:
        return float("nan")
    iv = 0.0
    for bucket in set(good) | set(bad):
        pg = max(good[bucket], 0.5) / g
        pb = max(bad[bucket], 0.5) / b_
        iv += (pg - pb) * math.log(pg / pb)
    return iv


def direction(rows, feature, *, k=10) -> int:
    """+1 if higher values paid more on the discovery set, -1 otherwise."""
    slots = partition.ordered_groups(rows, feature, k)
    live = [(i, s) for i, s in enumerate(slots) if len(s) >= 30]
    if len(live) < 2:
        return 0
    top = sum(r["_r"] for r in live[-1][1]) / len(live[-1][1])
    bot = sum(r["_r"] for r in live[0][1]) / len(live[0][1])
    return 1 if top >= bot else -1


def percentiles(rows, feature) -> dict[int, float]:
    """Within-instrument mid-rank position of each row, in [0, 1]."""
    import concentration
    return concentration.midrank_positions(rows, feature)


class Score:
    """A rank-average of declared features, with declared signs."""

    def __init__(self, chosen: list[tuple[str, int]]):
        self.chosen = chosen

    def values(self, rows) -> dict[int, float]:
        if not self.chosen:
            return {}
        parts = []
        for f, sign in self.chosen:
            pos = percentiles(rows, f)
            parts.append((pos, sign))
        out: dict[int, float] = {}
        for r in rows:
            vals = [(p[id(r)] if sign > 0 else 1.0 - p[id(r)])
                    for p, sign in parts if id(r) in p]
            if len(vals) == len(parts):
                out[id(r)] = sum(vals) / len(vals)
        return out

    def top_fraction(self, rows, frac: float):
        """The predicate selecting the best `frac` of `rows` by this score.

        The cut is taken within instrument so that a score slice is not
        simply a slice of whichever ticker scores highest overall.
        """
        vals = self.values(rows)
        keep: set[int] = set()
        groups: dict[str, list] = defaultdict(list)
        for r in rows:
            if id(r) in vals:
                groups[r["_symbol"]].append(r)
        for g in groups.values():
            g.sort(key=lambda r: -vals[id(r)])
            for r in g[: max(1, round(frac * len(g)))]:
                keep.add(id(r))
        return keep


def rank_features(rows, names, *, k=10) -> list[dict]:
    """Every feature's information content on the discovery set."""
    out = []
    for f in names:
        mi = mutual_information(rows, f, k=k)
        iv = information_value(rows, f, k=k)
        if not math.isfinite(mi) and not math.isfinite(iv):
            continue
        out.append({
            "feature": f,
            "mutual_information_bits": round(mi, 6) if math.isfinite(mi) else None,
            "information_value": round(iv, 5) if math.isfinite(iv) else None,
            "direction": direction(rows, f, k=k),
        })
    out.sort(key=lambda d: -(d["mutual_information_bits"] or 0))
    return out


def evaluate(rows, score: Score, fractions=(0.1, 0.2, 0.3, 0.5),
             *, cost_bps=(0.0, 1.0, 3.0)) -> dict:
    """Each slice against the whole population, gross and net."""
    import holdout

    out = {"baseline": {f"{c:g}bps": holdout.stats(rows, cost_bps=c) for c in cost_bps}}
    out["slices"] = {}
    for frac in fractions:
        keep = score.top_fraction(rows, frac)
        sel = [r for r in rows if id(r) in keep]
        row = {"n": len(sel), "selectivity": round(len(sel) / len(rows), 4)}
        for c in cost_bps:
            s = holdout.stats(sel, cost_bps=c)
            base = out["baseline"][f"{c:g}bps"]
            row[f"{c:g}bps"] = {
                **s,
                "lift": (round(s["expectancy"] - base["expectancy"], 5)
                         if s["n"] and base["n"] else None),
            }
        if sel:
            rs = [r["_r"] for r in sel]
            row["drawdown_r"] = round(partition.drawdown(rs), 1)
            row["target_rate"] = round(
                sum(1 for r in sel if r["_exit"] == "target") / len(sel), 5)
            row["total_r"] = round(sum(rs), 1)
        out["slices"][f"top_{int(frac * 100)}pct"] = row
    return out
