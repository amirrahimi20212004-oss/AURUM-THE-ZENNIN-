"""P814 quality — can a trade be graded before it is taken?

This is the question the whole milestone turns on. Everything else
describes; this predicts, and prediction is the only thing a
deployment decision can use.

The construction is deliberately the dullest one that could work, for
two reasons. A dull model cannot overfit in ways that are hard to see,
and a dull model that fails takes the interesting models down with it -
if additive bin means carry no signal out of sample, a gradient-boosted
ensemble on the same eighty features is not going to find one that
survives, it is going to find a better way to memorise discovery.

    score(trade) = sum over features of shrunk_bin_mean(feature, trade)

Bin edges, bin means and the feature list are all frozen on discovery
and never touched again. Each bin mean is shrunk toward the discovery
grand mean by its own sample size, which is the empirical-Bayes
correction P811 needed and P812 needed again: a bin holding ninety
trades and a bin holding nine thousand do not deserve the same weight,
and an unshrunk sum hands the loudest voice to the emptiest bin.

The score is then read out of sample in three ways, in ascending order
of how much they hurt:

* **deciles** - does expectancy rise with the score on holdout?
* **the achievable filter** - take the top half, or the top decile, and
  measure what that is worth net of cost, against the oracle ceiling
  that a perfect classifier would reach;
* **walk-forward** - refit every year on everything before it, trade
  the next year, and never look ahead.

A score that ranks beautifully on discovery and flatly out of sample is
the expected outcome given P812's result, and it is reported as an
outcome rather than tuned until it stops being one.
"""

from __future__ import annotations

import math
from collections import defaultdict

SHRINK_K = 400.0     # trades; a bin with this many is weighted one half
MAX_FEATURES = 12
MIN_BIN = 150


def _edges(values, bins: int):
    v = sorted(values)
    out = []
    for i in range(1, bins):
        x = v[min(len(v) - 1, i * len(v) // bins)]
        if not out or x > out[-1]:
            out.append(x)
    return out


def _bin_of(x, edges) -> int:
    lo, hi = 0, len(edges)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < edges[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo


class Scorer:
    """Bin edges and shrunk bin means, frozen on one sample."""

    __slots__ = ("bins", "edges", "features", "grand", "tables")

    def __init__(self, rows, features, *, bins: int = 8,
                 target=lambda r: r["_r"]):
        self.features = list(features)
        self.bins = bins
        self.grand = sum(target(r) for r in rows) / len(rows)
        self.edges: dict[str, list[float]] = {}
        self.tables: dict[str, dict[int, float]] = {}
        for name in self.features:
            vals = [r.get(name) for r in rows]
            if any(v is None or isinstance(v, str) for v in vals):
                continue
            distinct = len(set(vals))
            if distinct < 2:
                continue
            e = _edges(vals, min(bins, distinct))
            if not e:
                continue
            got: dict[int, list[float]] = defaultdict(list)
            for r, v in zip(rows, vals, strict=True):
                got[_bin_of(v, e)].append(target(r))
            table = {}
            for k, v in got.items():
                if len(v) < MIN_BIN:
                    table[k] = 0.0
                    continue
                m = sum(v) / len(v)
                w = len(v) / (len(v) + SHRINK_K)
                table[k] = w * (m - self.grand)
            self.edges[name] = e
            self.tables[name] = table
        self.features = [f for f in self.features if f in self.tables]

    def score(self, row) -> float:
        total = 0.0
        for name in self.features:
            v = row.get(name)
            if v is None or isinstance(v, str):
                continue
            total += self.tables[name].get(_bin_of(v, self.edges[name]), 0.0)
        return total


def _stats(v):
    n = len(v)
    if n < 30:
        return {"n": n}
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    se = sd / math.sqrt(n)
    return {"n": n, "mean": round(m, 5), "se": round(se, 5),
            "t": round(m / se, 3) if se else None}


def deciles(rows, scorer, *, value=lambda r: r["_r"], k: int = 10) -> list[dict]:
    """Expectancy by score decile, on whatever sample is handed in."""
    scored = sorted(((scorer.score(r), i) for i, r in enumerate(rows)))
    out = []
    per = len(scored) // k
    for d in range(k):
        lo = d * per
        hi = len(scored) if d == k - 1 else (d + 1) * per
        chunk = [rows[i] for _s, i in scored[lo:hi]]
        if not chunk:
            continue
        out.append({
            "decile": d + 1,
            "score_from": round(scored[lo][0], 5),
            "score_to": round(scored[hi - 1][0], 5),
            **_stats([value(r) for r in chunk]),
            "stop_rate": round(
                sum(1 for r in chunk if r["_r"] <= -1.0 + 1e-9) / len(chunk), 4),
        })
    return out


def achievable(rows, scorer, *, value, share: float) -> dict:
    """What taking the best `share` of trades is worth, and against what.

    The oracle ceiling is the same share taken with perfect foresight.
    Reporting the filter alone would let a recovery of two per cent of
    what was available read as a success.
    """
    scored = sorted(((scorer.score(r), i) for i, r in enumerate(rows)),
                    reverse=True)
    keep = max(1, int(share * len(scored)))
    chosen = [rows[i] for _s, i in scored[:keep]]
    v_all = [value(r) for r in rows]
    v_sel = [value(r) for r in chosen]
    perfect = sorted(v_all, reverse=True)[:keep]
    base = sum(v_all) / len(v_all)
    got = sum(v_sel) / len(v_sel)
    ceiling = sum(perfect) / len(perfect)
    gap = ceiling - base
    return {
        "share_taken": share,
        "trades_taken": keep,
        "baseline": round(base, 5),
        "selected": round(got, 5),
        "oracle_ceiling": round(ceiling, 5),
        "lift": round(got - base, 5),
        "fraction_of_the_oracle_gap_recovered": round((got - base) / gap, 5)
        if gap > 0 else None,
        **{f"selected_{k}": v for k, v in _stats(v_sel).items()},
    }


def walk_forward(rows, features, *, value, share: float = 0.5,
                 min_history: int = 4000, bins: int = 8) -> dict:
    """Refit every year on the past, trade the next year. No lookahead.

    The only honest test of a score, and the only one whose number a
    deployment decision can use.
    """
    by_year: dict[str, list] = defaultdict(list)
    for r in rows:
        by_year[r["_day"][:4]].append(r)
    years = sorted(by_year)
    history: list = []
    out, sel_tot, base_tot, n_tot = [], 0.0, 0.0, 0
    for y in years:
        live = by_year[y]
        if len(history) >= min_history:
            sc = Scorer(history, features, bins=bins)
            scored = sorted(((sc.score(r), i) for i, r in enumerate(live)),
                            reverse=True)
            keep = max(1, int(share * len(scored)))
            chosen = [live[i] for _s, i in scored[:keep]]
            got = sum(value(r) for r in chosen) / len(chosen)
            base = sum(value(r) for r in live) / len(live)
            sel_tot += got * len(chosen)
            base_tot += base * len(live)
            n_tot += len(chosen)
            out.append({"year": y, "n_available": len(live), "n_taken": keep,
                        "selected": round(got, 5), "baseline": round(base, 5),
                        "lift": round(got - base, 5),
                        "history": len(history)})
        history.extend(live)
    wins = sum(1 for r in out if r["lift"] > 0)
    return {
        "years": len(out),
        "years_the_filter_helped": wins,
        "pooled_selected": round(sel_tot / n_tot, 5) if n_tot else None,
        "pooled_baseline": round(base_tot / sum(
            r["n_available"] for r in out), 5) if out else None,
        "rows": out,
    }


def _corr(a, b) -> float | None:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = math.sqrt(sum((x - ma) ** 2 for x in a))
    vb = math.sqrt(sum((x - mb) ** 2 for x in b))
    if not va or not vb:
        return None
    return sum((a[i] - ma) * (b[i] - mb) for i in range(n)) / (va * vb)


def pick_features(screen_rows, rows=None, *, max_features: int = MAX_FEATURES,
                  alpha: float = 0.05, max_r: float = 0.9) -> list[str]:
    """Features that beat their own null, deduplicated, best first.

    Beating the null is a low bar and is not evidence of usefulness; it
    is the minimum for being allowed in at all. Deduplication is not
    optional in an additive score: the screen's top twelve contained
    one exact duplicate pair (`rv20` and `realised_vol20_annualised`,
    r = 1.000 - the second was added by this milestone in ignorance of
    the first) and one pair at r = 0.996, and summing a bin table twice
    doubles that variable's weight for no reason but an accident of
    naming. A feature is dropped when it correlates above `max_r` with
    one already accepted, keeping the higher-ranked of the two.
    """
    ok = [r for r in screen_rows
          if (r.get("mi_p") or 1) <= alpha and (r.get("mi_bits_excess") or 0) > 0]
    ok.sort(key=lambda r: -(r["mi_bits_excess"] or 0))
    names = [r["feature"] for r in ok]
    if rows is None:
        return names[:max_features]
    cols: dict[str, list[float]] = {}
    for f in names:
        v = [r.get(f) for r in rows]
        if all(isinstance(x, (int, float)) for x in v):
            cols[f] = v
    kept: list[str] = []
    for f in names:
        if f not in cols:
            continue
        if any((_corr(cols[f], cols[k]) or 0) > max_r for k in kept):
            continue
        kept.append(f)
        if len(kept) >= max_features:
            break
    return kept
