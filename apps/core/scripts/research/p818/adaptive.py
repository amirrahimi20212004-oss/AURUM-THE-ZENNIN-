"""P818 Phases 15, 16 and 18 — can the rule choose its own parameters?

The brief's premise is that the best parameter is a moving target and
the useful thing to learn is *when it moves*. That turns into three
concrete questions, and this module answers them with one protocol so
they are comparable.

**The protocol.** Train on the trailing window, validate on the next
slice, deploy on the slice after that, roll forward, repeat. Nothing
in a deployment month is visible to the selection that produced it.
That is the only property that makes the result mean anything, and it
is enforced here by construction: `select` is handed a period list that
stops before the deployment period begins.

**The four arms, and why the last two exist.** Adaptive selection is
compared against the static best chosen once, and against the frozen
reference rule — but also against *random* selection from the same
candidate set, and against an oracle that is told the answer. Random
is the floor: if adaptation does not beat drawing a configuration out
of a hat, it has learned nothing, and a walk-forward that only reports
the first two comparisons cannot tell. The oracle is the ceiling: the
gap between random and oracle is all the skill there is to have, and
adaptive's position in that gap is the honest score.
"""

from __future__ import annotations

import random
from statistics import median


def periods_between(periods, lo, hi):
    return [p for p in periods if lo <= p < hi]


def select_best(history: dict[str, dict[object, list[float]]], candidates,
                periods, *, min_trades: int = 40):
    """The candidate with the best mean over the given periods.

    Ties are broken toward the candidate with more trades, which is a
    rule rather than a preference: among two configurations that look
    equally good, the one measured on more evidence is the one whose
    estimate will move less next month.
    """
    best, best_key = None, None
    for c in candidates:
        n = tot = 0.0
        for p in periods:
            d = history.get(p, {}).get(c)
            if d:
                n += d[0]
                tot += d[1]
        if n < min_trades:
            continue
        m = tot / n
        key = (m, n)
        if best is None or key > best:
            best, best_key = key, c
    return best_key


def walk_forward(history, candidates, periods, *, train: int = 36,
                 validate: int = 6, deploy: int = 1, seed: int = 818,
                 reference=None):
    """Roll the protocol across the panel and score five arms.

    `history` maps period -> candidate -> [n, sum of R]. Periods are
    sorted strings, so a month key works and so does a quarter.
    """
    periods = sorted(periods)
    rng = random.Random(seed)
    arms: dict[str, list[tuple[str, float, float]]] = {
        k: [] for k in ("adaptive", "static", "reference", "random",
                        "oracle")}
    picks: list[tuple[str, object]] = []
    static_pick = None
    start = train + validate
    for i in range(start, len(periods) - deploy + 1, deploy):
        tr = periods[i - train - validate:i - validate]
        va = periods[i - validate:i]
        dep = periods[i:i + deploy]
        # Selection sees training and validation, never deployment.
        pick = select_best(history, candidates, tr + va)
        if pick is None:
            continue
        if static_pick is None:
            static_pick = select_best(history, candidates, tr + va)
        picks.append((dep[0], pick))
        oracle = select_best(history, candidates, dep, min_trades=1)
        rnd = candidates[rng.randrange(len(candidates))]
        for name, cand in (("adaptive", pick), ("static", static_pick),
                           ("reference", reference), ("random", rnd),
                           ("oracle", oracle)):
            if cand is None:
                continue
            n = tot = 0.0
            for p in dep:
                d = history.get(p, {}).get(cand)
                if d:
                    n += d[0]
                    tot += d[1]
            if n:
                arms[name].append((dep[0], n, tot))
    out = {}
    for name, rows in arms.items():
        n = sum(r[1] for r in rows)
        tot = sum(r[2] for r in rows)
        if not n:
            out[name] = {"periods": 0}
            continue
        means = [r[2] / r[1] for r in rows if r[1] >= 5]
        out[name] = {
            "periods": len(rows), "trades": int(n), "mean": tot / n,
            "period_mean_median": median(means) if means else None,
            "periods_positive": sum(1 for m in means if m > 0),
            "periods_scored": len(means),
        }
    # Where adaptive sits between the floor and the ceiling. Below zero
    # means the adaptation is worse than drawing at random.
    r_, o_ = out.get("random", {}), out.get("oracle", {})
    a_ = out.get("adaptive", {})
    if all(x.get("mean") is not None for x in (r_, o_, a_)) and \
            o_["mean"] > r_["mean"]:
        out["adaptive_skill_fraction"] = round(
            (a_["mean"] - r_["mean"]) / (o_["mean"] - r_["mean"]), 4)
    out["_picks"] = picks
    out["_n_distinct_picks"] = len({p for _d, p in picks})
    return out


def conditional_selection(history_by_regime, candidates, regimes):
    """Phase 15: does the best configuration depend on the regime?

    One selection per regime label, fitted on that regime's history
    alone. The question is not whether the winners differ — with enough
    candidates they always will — but whether the *gain* from switching
    survives the randomisation control the caller applies afterwards.
    """
    out = {}
    for reg in regimes:
        h = history_by_regime.get(reg, {})
        pick = select_best(h, candidates, list(h))
        n = tot = 0.0
        for p in h:
            d = h[p].get(pick)
            if d:
                n += d[0]
                tot += d[1]
        out[reg] = {"pick": pick, "n": int(n),
                    "mean": tot / n if n else None}
    return out


class MetaModel:
    """Phase 18: a classifier that picks today's variant from today's state.

    Deliberately a lookup table over a discretised state rather than
    anything learned by gradient descent. Two reasons. The state space
    the brief describes has a handful of cells, so a table is not an
    approximation of the right model, it *is* the right model. And a
    table can be read: when the meta-model chooses ORB-B on a
    compressed Friday, that fact is inspectable, which matters more for
    a deployment decision than a fraction of a basis point.
    """

    def __init__(self, variants, state_fn):
        self.variants = list(variants)
        self.state_fn = state_fn
        self.table: dict[object, object] = {}
        self.fallback = None
        self.support: dict[object, int] = {}

    def fit(self, rows, *, min_support: int = 60):
        """rows: (state key, variant, R). Never called on deployment data."""
        agg: dict[tuple, list[float]] = {}
        for st, var, r in rows:
            a = agg.setdefault((st, var), [0.0, 0.0])
            a[0] += 1
            a[1] += r
        by_state: dict[object, list[tuple[object, float, float]]] = {}
        for (st, var), (n, tot) in agg.items():
            by_state.setdefault(st, []).append((var, n, tot / n))
        overall: dict[object, list[float]] = {}
        for (_st, var), (n, tot) in agg.items():
            a = overall.setdefault(var, [0.0, 0.0])
            a[0] += n
            a[1] += tot
        self.fallback = max(overall, key=lambda v: overall[v][1]
                            / overall[v][0]) if overall else None
        for st, cands in by_state.items():
            ok = [c for c in cands if c[1] >= min_support]
            if not ok:
                continue
            best = max(ok, key=lambda c: c[2])
            self.table[st] = best[0]
            self.support[st] = int(best[1])
        return self

    def predict(self, state) -> object:
        return self.table.get(state, self.fallback)

    def describe(self) -> dict:
        return {"states_learned": len(self.table),
                "fallback": self.fallback,
                "table": {str(k): v for k, v in
                          sorted(self.table.items(), key=lambda kv: str(kv[0]))},
                "support": {str(k): v for k, v in self.support.items()},
                "distinct_variants_used": len(set(self.table.values()))}
