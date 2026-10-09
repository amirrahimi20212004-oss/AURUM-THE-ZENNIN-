"""P812 nulls — what eighty-two features find in a market with no structure.

Eighty-two features, each cut ten ways, is a great many looks. The top
of that list is high whether or not any feature carries information, so
every statistic in this milestone is read against a null in which the
features are real, the outcomes are real, and only the link between them
has been destroyed.

**The null is a circular block shift.** Within each instrument the
outcome series is rotated by a whole number of months while the feature
rows stay where they are. Rotation preserves everything except the
alignment: each feature keeps its own serial correlation and its own
distribution, each outcome keeps the clustering of good and bad
stretches, and because the same month offset is applied to every
instrument at once, the fact that fifteen instruments share a bad
Tuesday survives too. Shuffling trades one at a time would destroy all
three and would return a null far too easy to beat.

Three corrections are reported side by side, because they answer
different questions. **Bonferroni** asks what threshold keeps the chance
of even one false positive below five percent, assuming the worst about
dependence. The **permutation maximum** asks the same question but
measures the dependence instead of assuming it, so it is the honest
version. **Benjamini-Hochberg** asks a different and gentler question:
which set of findings has an expected false-discovery rate below five
percent. A feature that clears the permutation maximum is strong; one
that only clears Benjamini-Hochberg is a member of a group that is
mostly real.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

SEED = 812_0001
DRAWS = 2000
MONTH_TRADES = 21  # a month of sessions, for the block length


def _by_symbol(rows):
    g = defaultdict(list)
    for r in rows:
        g[r["_symbol"]].append(r)
    for v in g.values():
        v.sort(key=lambda r: r["_day"])
    return g


def shifted_outcomes(rows, months: int):
    """The outcome column, rotated by `months` within every instrument.

    Returns a list parallel to `rows` in its original order.
    """
    groups = _by_symbol(rows)
    moved: dict[int, float] = {}
    for g in groups.values():
        n = len(g)
        if n < 2:
            for r in g:
                moved[id(r)] = r["_r"]
            continue
        k = (months * MONTH_TRADES) % n
        for i, r in enumerate(g):
            moved[id(r)] = g[(i + k) % n]["_r"]
    return [moved[id(r)] for r in rows]


class Harness:
    """Buckets computed once; only the outcome vector moves.

    Bucketing eighty-two features two thousand times would take hours.
    The buckets never change under the null - the null moves outcomes,
    not features - so they are built once and every draw is then a pass
    over integer indices.
    """

    def __init__(self, rows, names, k=10, scope="instrument", *, cost_bps=0.0):
        import partition

        self.rows = rows
        self.k = k
        self.cost_bps = cost_bps
        self.burden = [(r["_entry"] / r["_risk"]) / 1e4 for r in rows]
        vals = [g - cost_bps * b for g, b in
                zip((r["_r"] for r in rows), self.burden, strict=True)]
        m = sum(vals) / len(vals)
        self.sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
        self.names = []
        self.index: dict[str, list[list[int]]] = {}
        pos = {id(r): i for i, r in enumerate(rows)}
        for f in names:
            groups = partition.ordered_groups(rows, f, k, scope)
            slots = [[pos[id(r)] for r in g] for g in groups]
            # Two usable slots is enough for a top-minus-bottom test; the
            # Spearman statistic needs three and is left undefined below
            # when a flag offers only two.
            if sum(1 for s in slots if len(s) >= 30) < 2:
                continue
            self.names.append(f)
            self.index[f] = slots

    def outcome(self, gross) -> list[float]:
        """Gross outcomes charged the harness's friction, row by row."""
        if not self.cost_bps:
            return list(gross)
        return [g - self.cost_bps * b
                for g, b in zip(gross, self.burden, strict=True)]

    def statistics(self, outcomes) -> dict[str, tuple[float, float]]:
        """Per feature: (t of top minus bottom, Spearman of the ladder).

        The standard error uses the pooled spread of every outcome rather
        than each bucket's own. Under the null the buckets are draws from
        one distribution, so the pooled figure is the correct scale - and
        because it does not move between draws, a draw costs one sum per
        bucket instead of two passes.
        """
        sd = self.sd
        out = {}
        for f in self.names:
            slots = self.index[f]
            means: list[float | None] = []
            live: list[tuple[int, float]] = []
            for b, idx in enumerate(slots):
                if len(idx) < 30:
                    means.append(None)
                    continue
                total = 0.0
                for i in idx:
                    total += outcomes[i]
                m = total / len(idx)
                means.append(m)
                live.append((b, m))
            top, bot = means[-1], means[0]
            if top is None or bot is None or len(live) < 2:
                out[f] = (float("nan"), float("nan"))
                continue
            se = sd * math.sqrt(1.0 / len(slots[-1]) + 1.0 / len(slots[0]))
            t = (top - bot) / se if se else float("nan")
            spear = (_spearman([b for b, _ in live], [m for _, m in live])
                     if len(live) >= 3 else float("nan"))
            out[f] = (t, spear)
        return out


def _spearman(xs, ys) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys, strict=True))
    dx = math.sqrt(sum((a - mx) ** 2 for a in xs))
    dy = math.sqrt(sum((b - my) ** 2 for b in ys))
    return num / (dx * dy) if dx and dy else float("nan")


def run(rows, names, *, draws=DRAWS, seed=SEED, k=10, scope="instrument",
        cost_bps: float = 0.0) -> dict:
    """The whole family, tested at one friction rung.

    At a non-zero rung the outcome is net R: gross minus the cost times a
    burden that is a property of the trade's own stop, and therefore
    known before entry. So the null shifts the gross outcome and leaves
    the burden with its own row - shifting the burden too would destroy
    part of the very link being tested.
    """
    harness = Harness(rows, names, k, scope, cost_bps=cost_bps)
    observed = harness.statistics(harness.outcome([r["_r"] for r in rows]))
    rng = random.Random(seed)
    months = max(2, len(rows) // (MONTH_TRADES * 15))
    beat_t = dict.fromkeys(harness.names, 0)
    beat_s = dict.fromkeys(harness.names, 0)
    null_max_t: list[float] = []
    null_max_s: list[float] = []
    for _ in range(draws):
        shift = rng.randrange(1, max(3, months))
        stats = harness.statistics(harness.outcome(shifted_outcomes(rows, shift)))
        mt = ms = 0.0
        for f in harness.names:
            t, s = stats[f]
            ot, os_ = observed[f]
            if math.isfinite(t):
                mt = max(mt, abs(t))
                if abs(t) >= abs(ot):
                    beat_t[f] += 1
            if math.isfinite(s):
                ms = max(ms, abs(s))
                if abs(s) >= abs(os_):
                    beat_s[f] += 1
        null_max_t.append(mt)
        null_max_s.append(ms)
    null_max_t.sort()
    null_max_s.sort()
    q = int(0.95 * draws)
    rows_out = []
    for f in harness.names:
        t, s = observed[f]
        # A statistic that does not exist cannot have a p-value. A
        # two-level flag has no ordering, so its Spearman is undefined -
        # and an earlier version of this function gave exactly those
        # features the best p-value in the study, because the counter
        # that records "the null beat the observation" can never fire
        # against a NaN. Sixteen of seventeen apparent discoveries were
        # that bug. Undefined now reports None and is excluded from every
        # correction downstream.
        has_t, has_s = math.isfinite(t), math.isfinite(s)
        rows_out.append({
            "feature": f,
            "t": round(t, 3) if has_t else None,
            "spearman": round(s, 4) if has_s else None,
            "p_permutation_t": (
                round((beat_t[f] + 1) / (draws + 1), 5) if has_t else None),
            "p_permutation_spearman": (
                round((beat_s[f] + 1) / (draws + 1), 5) if has_s else None),
            "clears_permutation_max_t": bool(has_t and abs(t) >= null_max_t[q]),
            "clears_permutation_max_spearman": bool(
                has_s and abs(s) >= null_max_s[q]),
        })
    return {
        "features_tested": len(harness.names),
        "cost_bps": cost_bps,
        "draws": draws,
        "null": "circular block shift of outcomes by whole months, within instrument",
        "null_max_t_median": round(null_max_t[draws // 2], 3),
        "null_max_t_p95": round(null_max_t[q], 3),
        "null_max_spearman_median": round(null_max_s[draws // 2], 4),
        "null_max_spearman_p95": round(null_max_s[q], 4),
        "bonferroni_t_threshold": round(_normal_q(1 - 0.025 / len(harness.names)), 3),
        "results": rows_out,
    }


def _normal_q(p: float) -> float:
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def benjamini_hochberg(results, key="p_permutation_t", alpha=0.05) -> dict:
    """Benjamini-Hochberg over the tests that actually produced a p-value."""
    ordered = sorted((r for r in results if r.get(key) is not None),
                     key=lambda r: r[key])
    n = len(ordered)
    if not n:
        return {"alpha": alpha, "tested": 0, "discoveries": 0,
                "expected_false_discoveries": 0.0,
                "expected_false_if_all_null": 0.0, "features": []}
    cut = 0
    for i, r in enumerate(ordered, 1):
        if r[key] <= alpha * i / n:
            cut = i
    return {
        "alpha": alpha,
        "tested": n,
        "discoveries": cut,
        "expected_false_discoveries": round(alpha * cut, 2),
        "expected_false_if_all_null": round(alpha * n, 1),
        "features": [r["feature"] for r in ordered[:cut]],
    }
