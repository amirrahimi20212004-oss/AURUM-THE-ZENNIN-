"""P821 Q1, Q2, Q7 — what states exist, do they move the tree, how do they move.

The brief lists twenty-six candidate state dimensions and says do not
assume they matter. So nothing here is assumed: each dimension is cut
into levels, each cascade node is re-estimated inside each level, and
the spread between levels is tested against a permutation null built
by shuffling the level labels **within each instrument**. That control
matters because the panel mixes thirty-seven instruments whose base
rates differ: shuffling globally would compare FX days with index
days and call the difference a state effect.

**A state is only a state if it moves a probability.** A dimension
that splits the sample evenly and leaves every node's probability
unchanged is a label, not a state, and is reported as one.

Two kinds of state are measured and they answer different questions.

*Marginal states* are single dimensions -- volatility high/medium/low.
They are interpretable and they are what a person can act on.

*Joint states* come from clustering the standardised dimensions, so
they can capture "quiet but gappy" as distinct from "quiet and
gapless". They are not interpretable in the same way and they risk
finding structure in noise, which is why the same permutation control
is applied to them and why the cluster count is chosen by holdout
likelihood rather than by eye.
"""

from __future__ import annotations

import random
from itertools import pairwise
from math import sqrt


def discretise(rows, name, *, levels: int = 3, key="_symbol",
               fit_rows=None):
    """Quantile levels computed inside each instrument.

    Raw thresholds across the panel would encode instrument identity:
    P818 measured ATR spanning a factor of three million here, so a
    global "high volatility" bucket is a list of index futures.

    `fit_rows` takes the cut points from a different population than
    the one being labelled. P822 needs that: picking a level on the
    same rows you then report it on is the winner's curse, so the cuts
    and the pick come from an earlier block and only the labelling
    happens out of sample. Default None keeps the original behaviour.
    """
    by: dict = {}
    for r in (rows if fit_rows is None else fit_rows):
        v = r.get(name)
        if v is not None:
            by.setdefault(r[key], []).append(v)
    cuts = {}
    for sym, vals in by.items():
        vals.sort()
        if len(vals) < levels * 30:
            continue
        cuts[sym] = [vals[int(k * len(vals) / levels)]
                     for k in range(1, levels)]
    out = []
    for r in rows:
        v, c = r.get(name), cuts.get(r.get(key))
        if v is None or c is None:
            out.append(None)
            continue
        lv = 0
        for t in c:
            if v >= t:
                lv += 1
        out.append(lv)
    return out


def node_by_level(rows, labels, node) -> dict:
    """P(node) inside each level, on the subset that reached the node."""
    g: dict = {}
    for r, lv in zip(rows, labels, strict=True):
        v = r.get(node)
        if lv is None or v is None:
            continue
        g.setdefault(lv, []).append(v)
    out = {}
    for lv, v in sorted(g.items()):
        if len(v) < 100:
            continue
        p = sum(v) / len(v)
        out[lv] = {"n": len(v), "p": p,
                   "se": sqrt(max(p * (1 - p), 0) / len(v))}
    return out


def spread_test(rows, labels, node, *, draws: int = 200, seed: int = 821,
                key="_symbol") -> dict:
    """Is the max-minus-min spread across levels more than shuffling gives?

    The shuffle permutes level labels within each instrument, so the
    instrument mix, the level sizes and the node's base rate all
    survive and only the pairing is destroyed.
    """
    pairs = [(r, lv) for r, lv in zip(rows, labels, strict=True)
             if lv is not None and r.get(node) is not None]
    if len(pairs) < 500:
        return {"ran": False, "n": len(pairs)}
    base = node_by_level([p[0] for p in pairs], [p[1] for p in pairs], node)
    if len(base) < 2:
        return {"ran": False, "levels": len(base)}
    real = max(v["p"] for v in base.values()) - \
        min(v["p"] for v in base.values())

    bysym: dict = {}
    for i, (r, _lv) in enumerate(pairs):
        bysym.setdefault(r[key], []).append(i)
    rng = random.Random(seed)
    lv_all = [p[1] for p in pairs]
    rs = [p[0] for p in pairs]
    null = []
    for _ in range(draws):
        sh = list(lv_all)
        for idxs in bysym.values():
            vals = [lv_all[i] for i in idxs]
            rng.shuffle(vals)
            for i, v in zip(idxs, vals, strict=True):
                sh[i] = v
        b = node_by_level(rs, sh, node)
        if len(b) >= 2:
            null.append(max(v["p"] for v in b.values())
                        - min(v["p"] for v in b.values()))
    if not null:
        return {"ran": False}
    null.sort()
    k = sum(1 for v in null if v >= real)
    return {"ran": True, "spread": real, "levels": base,
            "null_p95": null[int(0.95 * len(null))],
            "null_median": null[len(null) // 2],
            "p": (k + 1) / (len(null) + 1),
            "clears": (k + 1) / (len(null) + 1) < 0.05}


def kmeans(vectors, k: int, *, seed: int = 821, iters: int = 40):
    """k-means++ on standardised vectors. Returns (labels, centroids).

    Hand-written because this environment has no numpy. The ++ seeding
    matters: uniform seeding on a panel this skewed regularly produces
    an empty cluster and a silently wrong k.
    """
    rng = random.Random(seed)
    n, d = len(vectors), len(vectors[0])
    cent = [list(vectors[rng.randrange(n)])]
    for _ in range(k - 1):
        dist = []
        for v in vectors:
            dist.append(min(sum((a - b) ** 2 for a, b in zip(v, c,
                                                             strict=True))
                            for c in cent))
        tot = sum(dist)
        if tot <= 0:
            cent.append(list(vectors[rng.randrange(n)]))
            continue
        t = rng.random() * tot
        acc = 0.0
        for v, dd in zip(vectors, dist, strict=True):
            acc += dd
            if acc >= t:
                cent.append(list(v))
                break
    lab = [0] * n
    for _ in range(iters):
        moved = False
        for i, v in enumerate(vectors):
            best, bd = 0, None
            for ci, c in enumerate(cent):
                dd = sum((a - b) ** 2 for a, b in zip(v, c, strict=True))
                if bd is None or dd < bd:
                    best, bd = ci, dd
            if lab[i] != best:
                lab[i] = best
                moved = True
        sums = [[0.0] * d for _ in range(k)]
        cnt = [0] * k
        for i, v in enumerate(vectors):
            cnt[lab[i]] += 1
            su = sums[lab[i]]
            for j, x in enumerate(v):
                su[j] += x
        for ci in range(k):
            if cnt[ci]:
                cent[ci] = [x / cnt[ci] for x in sums[ci]]
        if not moved:
            break
    return lab, cent


def transitions(rows, label_key, *, key="_symbol", day="_day") -> dict:
    """P(state tomorrow | state today), per instrument then pooled.

    Transitions are counted only between CONSECUTIVE sessions of the
    same instrument. Pooling across instruments without that check
    would invent a transition every time the sort order moved from one
    symbol to the next.
    """
    by: dict = {}
    for r in rows:
        if r.get(label_key) is not None:
            by.setdefault(r[key], []).append(r)
    counts: dict = {}
    n_pairs = 0
    for rs in by.values():
        rs.sort(key=lambda r: r[day])
        for a, b in pairwise(rs):
            counts.setdefault(a[label_key], {})
            counts[a[label_key]][b[label_key]] = \
                counts[a[label_key]].get(b[label_key], 0) + 1
            n_pairs += 1
    matrix, persist = {}, {}
    for frm, row in sorted(counts.items()):
        tot = sum(row.values())
        matrix[frm] = {to: c / tot for to, c in sorted(row.items())}
        persist[frm] = matrix[frm].get(frm, 0.0)
        matrix[frm]["_n"] = tot
    states = sorted(persist)
    # Expected persistence if tomorrow were independent of today.
    sizes = {st: sum(counts.get(st, {}).values()) for st in states}
    tot = sum(sizes.values()) or 1
    independent = {st: sizes[st] / tot for st in states}
    return {"pairs": n_pairs, "matrix": matrix, "persistence": persist,
            "persistence_if_independent": independent,
            "excess_persistence": {st: persist[st] - independent[st]
                                   for st in states}}
