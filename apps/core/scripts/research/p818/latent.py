"""P818 Phase 9 — is there one opening-range breakout, or several?

The premise worth taking seriously is that "ORB" names a family. A
session that gaps, compresses and then expands through yesterday's high
is not the same trade as one that opens inside balance and rotates; if
the two are averaged together, the average describes neither. This
phase looks for that structure without being told where it is.

**Four algorithms, hand-written, because there is no scipy here.**
k-means for a partition, a diagonal Gaussian mixture for a soft one
with a model-selection criterion attached, a density clusterer in the
spirit of HDBSCAN for clusters that need not be round, and a hidden
Markov model — the only one of the four that knows the sessions came
in an order, which for a regime question is the whole point.

**And one control that matters more than any of them.** Clustering
always finds clusters. The question is never whether a partition
exists but whether the partition knows anything about the outcome, and
the honest test is to shuffle the cluster labels inside month blocks
and ask how often chance separates expectancy this well. Every result
in this phase is reported with that number beside it.
"""

from __future__ import annotations

import random
from math import exp, inf, log, pi, sqrt

LOG2PI = log(2.0 * pi)


# ----------------------------------------------------------- preparation

def standardise(rows: list[list[float | None]]) -> tuple[list[list[float]],
                                                         list[dict]]:
    """Median-fill, then centre and scale. Robust scale, not the standard
    deviation: one crisis session should not set the unit of measurement."""
    d = len(rows[0])
    cols = []
    for j in range(d):
        v = sorted(x[j] for x in rows if x[j] is not None)
        med = v[len(v) // 2] if v else 0.0
        if len(v) >= 8:
            q1, q3 = v[len(v) // 4], v[3 * len(v) // 4]
            scale = (q3 - q1) / 1.349
        else:
            scale = 1.0
        cols.append({"median": med, "scale": scale if scale > 1e-12 else 1.0})
    out = [[((x[j] if x[j] is not None else cols[j]["median"])
             - cols[j]["median"]) / cols[j]["scale"] for j in range(d)]
           for x in rows]
    # Winsorise at four robust deviations. A clustering algorithm given
    # an unbounded outlier will devote a cluster to it.
    for r in out:
        for j in range(d):
            if r[j] > 4.0:
                r[j] = 4.0
            elif r[j] < -4.0:
                r[j] = -4.0
    return out, cols


def pca(x: list[list[float]], k: int, *, iters: int = 80) -> list[list[float]]:
    """Project onto the top k components by power iteration with deflation.

    Enough for whitening a dozen correlated features; not a substitute
    for a real eigensolver, and not asked to be.
    """
    n, d = len(x), len(x[0])
    mean = [sum(r[j] for r in x) / n for j in range(d)]
    xc = [[r[j] - mean[j] for j in range(d)] for r in x]
    comps: list[list[float]] = []
    rng = random.Random(9)
    for _ in range(k):
        v = [rng.gauss(0, 1) for _ in range(d)]
        nv = sqrt(sum(a * a for a in v)) or 1.0
        v = [a / nv for a in v]
        for _ in range(iters):
            w = [0.0] * d
            for r in xc:
                dot = 0.0
                for j in range(d):
                    dot += r[j] * v[j]
                for j in range(d):
                    w[j] += dot * r[j]
            for c in comps:                       # deflate
                dot = sum(w[j] * c[j] for j in range(d))
                for j in range(d):
                    w[j] -= dot * c[j]
            nw = sqrt(sum(a * a for a in w))
            if nw < 1e-12:
                break
            v = [a / nw for a in w]
        comps.append(v)
    return [[sum(r[j] * c[j] for j in range(d)) for c in comps] for r in xc]


# ---------------------------------------------------------------- k-means

def kmeans(x, k, *, seed=818, iters=60):
    n, d = len(x), len(x[0])
    rng = random.Random(seed)
    # k-means++ seeding: a bad start is the main source of a bad answer.
    cent = [list(x[rng.randrange(n)])]
    for _ in range(k - 1):
        dist = []
        for r in x:
            best = inf
            for c in cent:
                s = 0.0
                for j in range(d):
                    s += (r[j] - c[j]) ** 2
                best = s if s < best else best
            dist.append(best)
        tot = sum(dist)
        if tot <= 0:
            cent.append(list(x[rng.randrange(n)]))
            continue
        pick = rng.random() * tot
        acc = 0.0
        for i, v in enumerate(dist):
            acc += v
            if acc >= pick:
                cent.append(list(x[i]))
                break
    lab = [0] * n
    for _ in range(iters):
        moved = 0
        for i, r in enumerate(x):
            best, bi = inf, 0
            for ci, c in enumerate(cent):
                s = 0.0
                for j in range(d):
                    s += (r[j] - c[j]) ** 2
                    if s >= best:
                        break
                if s < best:
                    best, bi = s, ci
            if lab[i] != bi:
                moved += 1
            lab[i] = bi
        new = [[0.0] * d for _ in range(k)]
        cnt = [0] * k
        for i, r in enumerate(x):
            c = new[lab[i]]
            for j in range(d):
                c[j] += r[j]
            cnt[lab[i]] += 1
        for ci in range(k):
            if cnt[ci]:
                cent[ci] = [v / cnt[ci] for v in new[ci]]
            else:
                cent[ci] = list(x[rng.randrange(n)])
        if not moved:
            break
    inertia = 0.0
    for i, r in enumerate(x):
        c = cent[lab[i]]
        inertia += sum((r[j] - c[j]) ** 2 for j in range(d))
    return lab, cent, inertia


# --------------------------------------------------- Gaussian mixture, EM

def gmm(x, k, *, seed=818, iters=120, tol=1e-6, floor=1e-4):
    """Diagonal-covariance mixture by expectation-maximisation.

    Diagonal rather than full: at a dozen dimensions a full covariance
    needs seventy-eight free parameters per component and this sample
    will not identify them, so the extra flexibility buys overfitting
    and nothing else. Returns the BIC, which is what actually answers
    the brief's question about how many archetypes exist.
    """
    n, d = len(x), len(x[0])
    lab, cent, _ = kmeans(x, k, seed=seed)
    var = [[0.0] * d for _ in range(k)]
    cnt = [0] * k
    for i, r in enumerate(x):
        c = cent[lab[i]]
        v = var[lab[i]]
        for j in range(d):
            v[j] += (r[j] - c[j]) ** 2
        cnt[lab[i]] += 1
    for ci in range(k):
        m = max(cnt[ci], 1)
        var[ci] = [max(v / m, floor) for v in var[ci]]
    w = [max(c, 1) / n for c in cnt]
    prev = -inf
    resp = [[0.0] * k for _ in range(n)]
    for _ in range(iters):
        ll = 0.0
        for i, r in enumerate(x):
            lp = []
            for ci in range(k):
                c, v = cent[ci], var[ci]
                s = 0.0
                for j in range(d):
                    s += (r[j] - c[j]) ** 2 / v[j] + log(v[j])
                lp.append(log(w[ci] + 1e-300) - 0.5 * (s + d * LOG2PI))
            mx = max(lp)
            ex = [exp(q - mx) for q in lp]
            tot = sum(ex) or 1e-300
            ll += mx + log(tot)
            rr = resp[i]
            for ci in range(k):
                rr[ci] = ex[ci] / tot
        if ll - prev < tol * abs(ll):
            prev = ll
            break
        prev = ll
        for ci in range(k):
            sw = sum(resp[i][ci] for i in range(n)) + 1e-300
            w[ci] = sw / n
            cent[ci] = [sum(resp[i][ci] * x[i][j] for i in range(n)) / sw
                        for j in range(d)]
            c = cent[ci]
            var[ci] = [max(sum(resp[i][ci] * (x[i][j] - c[j]) ** 2
                               for i in range(n)) / sw, floor)
                       for j in range(d)]
    params = k * (2 * d + 1) - 1
    return {"labels": [max(range(k), key=lambda ci: resp[i][ci])
                       for i in range(n)],
            "weights": w, "means": cent, "vars": var,
            "loglik": prev, "bic": -2.0 * prev + params * log(n),
            "aic": -2.0 * prev + 2.0 * params, "k": k}


# ------------------------------------------- density clustering, HDBSCAN-ish

def density_clusters(x, *, min_pts=25, min_size=120):
    """Mutual-reachability single linkage, cut by the largest stability gap.

    The real HDBSCAN condenses the whole hierarchy and extracts by
    excess of mass. This keeps the two parts that do the work — core
    distances, so a sparse region cannot masquerade as a cluster, and a
    minimum-spanning-tree linkage, so clusters need not be convex — and
    cuts the tree at the level that leaves the most clusters above the
    minimum size. Points left below it are noise, which is a category
    k-means does not have and this data needs.
    """
    n = len(x)
    d = len(x[0])

    def dist(a, b):
        s = 0.0
        for j in range(d):
            s += (a[j] - b[j]) ** 2
        return sqrt(s)

    core = []
    for i in range(n):
        ds = sorted(dist(x[i], x[j]) for j in range(n) if j != i)
        core.append(ds[min(min_pts, len(ds)) - 1] if ds else 0.0)

    # Prim's minimum spanning tree on the mutual-reachability metric.
    in_tree = [False] * n
    best = [inf] * n
    parent = [-1] * n
    best[0] = 0.0
    edges = []
    for _ in range(n):
        u, bu = -1, inf
        for i in range(n):
            if not in_tree[i] and best[i] < bu:
                u, bu = i, best[i]
        if u < 0:
            break
        in_tree[u] = True
        if parent[u] >= 0:
            edges.append((bu, parent[u], u))
        for v in range(n):
            if in_tree[v]:
                continue
            w = max(core[u], core[v], dist(x[u], x[v]))
            if w < best[v]:
                best[v], parent[v] = w, u
        best[u] = inf
    edges.sort()

    # Walk the linkage upward, recording how many components exceed the
    # minimum size at each level, and cut where that count is highest.
    par = list(range(n))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    size = [1] * n
    levels = []
    for w, a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
            size[rb] += size[ra]
        big = sum(1 for i in range(n) if find(i) == i and size[find(i)]
                  >= min_size)
        levels.append((big, w))
    if not levels:
        return [0] * n, 1
    target_w = min((w for big, w in levels
                    if big == max(b for b, _ in levels)), default=edges[-1][0])

    par = list(range(n))
    size = [1] * n
    for w, a, b in edges:
        if w > target_w:
            break
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
            size[rb] += size[ra]
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    lab = [-1] * n
    c = 0
    for members in sorted(groups.values(), key=len, reverse=True):
        if len(members) < min_size:
            continue
        for i in members:
            lab[i] = c
        c += 1
    return lab, c


# ------------------------------------------ hidden Markov, the ordered one

def hmm(x, k, *, seed=818, iters=60, floor=1e-4):
    """Gaussian-emission HMM by Baum-Welch, scaled forward-backward.

    The only model here that uses the fact that session t+1 follows
    session t. A regime that persists is a different claim from a
    cluster that recurs, and the transition matrix is where the
    difference shows up: an estimated self-transition near the marginal
    frequency means there is no regime, only a mixture.
    """
    n, d = len(x), len(x[0])
    lab, cent, _ = kmeans(x, k, seed=seed)
    var = [[1.0] * d for _ in range(k)]
    for ci in range(k):
        mem = [x[i] for i in range(n) if lab[i] == ci] or x
        for j in range(d):
            m = sum(r[j] for r in mem) / len(mem)
            var[ci][j] = max(sum((r[j] - m) ** 2 for r in mem) / len(mem),
                             floor)
    A = [[1.0 / k] * k for _ in range(k)]
    pi0 = [1.0 / k] * k

    def emis(i, ci):
        c, v = cent[ci], var[ci]
        s = 0.0
        for j in range(d):
            s += (x[i][j] - c[j]) ** 2 / v[j] + log(v[j])
        return exp(max(-0.5 * (s + d * LOG2PI), -700.0))

    ll_prev = -inf
    gamma = [[0.0] * k for _ in range(n)]
    for _ in range(iters):
        B = [[emis(i, ci) for ci in range(k)] for i in range(n)]
        alpha = [[0.0] * k for _ in range(n)]
        scale = [0.0] * n
        for ci in range(k):
            alpha[0][ci] = pi0[ci] * B[0][ci]
        scale[0] = sum(alpha[0]) or 1e-300
        alpha[0] = [a / scale[0] for a in alpha[0]]
        for t in range(1, n):
            for ci in range(k):
                alpha[t][ci] = B[t][ci] * sum(alpha[t - 1][cj] * A[cj][ci]
                                              for cj in range(k))
            scale[t] = sum(alpha[t]) or 1e-300
            alpha[t] = [a / scale[t] for a in alpha[t]]
        beta = [[0.0] * k for _ in range(n)]
        beta[-1] = [1.0] * k
        for t in range(n - 2, -1, -1):
            for ci in range(k):
                beta[t][ci] = sum(A[ci][cj] * B[t + 1][cj] * beta[t + 1][cj]
                                  for cj in range(k)) / scale[t + 1]
        ll = sum(log(s) for s in scale)
        for t in range(n):
            tot = sum(alpha[t][ci] * beta[t][ci] for ci in range(k)) or 1e-300
            for ci in range(k):
                gamma[t][ci] = alpha[t][ci] * beta[t][ci] / tot
        xi = [[0.0] * k for _ in range(k)]
        for t in range(n - 1):
            tot = 0.0
            cell = [[alpha[t][ci] * A[ci][cj] * B[t + 1][cj] * beta[t + 1][cj]
                     for cj in range(k)] for ci in range(k)]
            for ci in range(k):
                tot += sum(cell[ci])
            tot = tot or 1e-300
            for ci in range(k):
                for cj in range(k):
                    xi[ci][cj] += cell[ci][cj] / tot
        for ci in range(k):
            s = sum(xi[ci]) or 1e-300
            A[ci] = [v / s for v in xi[ci]]
        pi0 = list(gamma[0])
        for ci in range(k):
            w = sum(gamma[t][ci] for t in range(n)) or 1e-300
            cent[ci] = [sum(gamma[t][ci] * x[t][j] for t in range(n)) / w
                        for j in range(d)]
            c = cent[ci]
            var[ci] = [max(sum(gamma[t][ci] * (x[t][j] - c[j]) ** 2
                               for t in range(n)) / w, floor)
                       for j in range(d)]
        if ll - ll_prev < 1e-6 * abs(ll):
            ll_prev = ll
            break
        ll_prev = ll
    states = [max(range(k), key=lambda ci: gamma[t][ci]) for t in range(n)]
    params = k * k - 1 + k * 2 * d
    return {"states": states, "transition": A, "means": cent, "vars": var,
            "loglik": ll_prev, "bic": -2.0 * ll_prev + params * log(n),
            "k": k,
            "persistence": [A[ci][ci] for ci in range(k)]}
