"""P827 — the session-clustered measurement kernel.

WHY THIS IS NOT A BOOTSTRAP
---------------------------
An intermarket feature is constant within a session. That single fact
makes a trade-level standard error wrong by a factor of roughly the
square root of the universe size, and it also makes the correction
cheap, because every statistic collapses to a sum over SESSIONS.

Write the trade-level regression of target on feature. Because the
feature takes one value per session, the cluster-robust variance

    Var(b) = D^-2 * sum_g (x_g - xbar)^2 * (sum_{i in g} e_i)^2
    D      = sum_g n_g (x_g - xbar)^2

needs only each session's trade count, its summed residual and its
feature value. Three numbers per session, two thousand eight hundred
sessions, no resampling at all. A block bootstrap would give the same
answer after four hundred times the work, so one is run on the
headline results as a check and the rest are analytic.

This also makes the placebo affordable. A placebo permutes which
session gets which feature value and recomputes the whole family's
largest statistic; three hundred features times two hundred
permutations is a few hundred million operations on session
aggregates rather than a few hundred billion on trades. Without the
collapse the placebo -- the only honest multiplicity control here --
would simply not be runnable.
"""

from __future__ import annotations

from math import erfc, sqrt


def ranks01(xs: list[float]) -> list[float]:
    """Average ranks mapped onto 0..1, ties shared."""
    n = len(xs)
    if n < 2:
        return [0.5] * n
    order = sorted(range(n), key=lambda i: xs[i])
    out = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        share = (i + j) / 2.0
        for k in range(i, j + 1):
            out[order[k]] = share / (n - 1)
        i = j + 1
    return out


class Target:
    """A target collapsed to per-session aggregates, once.

    Holds the trade-level values in session order plus, for each
    session, the count and the sum of the centred target. Everything
    the kernel needs is in those two vectors, so a feature costs
    O(sessions) to score instead of O(trades).
    """

    def __init__(self, sess: list[str], vals: list[list[float]],
                 name: str):
        self.name = name
        self.sess = sess
        self.n = [len(v) for v in vals]
        self.total = sum(self.n)
        flat = [y for v in vals for y in v]
        # Ranked once, globally, so a feature cannot change the
        # target's representation by being measured against it.
        rk = ranks01(flat)
        mean_rk = sum(rk) / len(rk)
        self.rmean = mean_rk
        pos, self.rs, self.ys = 0, [], []
        mean_y = sum(flat) / len(flat)
        self.ymean = mean_y
        for c in self.n:
            chunk = rk[pos:pos + c]
            self.rs.append(sum(z - mean_rk for z in chunk))
            self.ys.append(sum(flat[pos:pos + c]))
            pos += c
        self.rvar = sum((z - mean_rk) ** 2 for z in rk)
        self.rankbin = None    # filled lazily by bin_target()
        self.flatrank = rk
        self.flat = flat

    def bin_target(self, k: int = 3) -> list[list[int]]:
        """Per-session lists of the target's quantile bin, cached."""
        if self.rankbin is not None:
            return self.rankbin
        cuts = [i / k for i in range(1, k)]
        out, pos = [], 0
        for c in self.n:
            chunk = self.flatrank[pos:pos + c]
            out.append([sum(1 for q in cuts if z >= q) for z in chunk])
            pos += c
        self.rankbin = out
        return out


def score(x: list[float], tgt: Target) -> dict[str, float]:
    """Rank association with a session-clustered t, in O(sessions).

    x is one value per session, already rank-transformed by the
    caller. Sessions where the feature is missing are passed as None
    and dropped from both sides together.
    """
    idx = [i for i, v in enumerate(x) if v is not None]
    if len(idx) < 200:
        return {}
    wn = sum(tgt.n[i] for i in idx)
    xbar = sum(x[i] * tgt.n[i] for i in idx) / wn
    num = den = 0.0
    for i in idx:
        d = x[i] - xbar
        num += d * tgt.rs[i]
        den += tgt.n[i] * d * d
    if den <= 0:
        return {}
    b = num / den
    var = 0.0
    for i in idx:
        d = x[i] - xbar
        resid = tgt.rs[i] - b * tgt.n[i] * d
        var += d * d * resid * resid
    var /= den * den
    se = sqrt(var) if var > 0 else 0.0
    t = b / se if se > 0 else 0.0
    sx2 = sum(tgt.n[i] * (x[i] - xbar) ** 2 for i in idx)
    rho = b * sqrt(sx2 / tgt.rvar) if tgt.rvar > 0 else 0.0
    return {"rho": rho, "t": t, "b": b, "se": se,
            "n_trades": wn, "n_sess": len(idx)}


def fast_t(x: list[float], tgt: Target, idx: list[int]) -> float:
    """The t alone, for the placebo loop, with the index precomputed."""
    wn = sum(tgt.n[i] for i in idx)
    xbar = sum(x[i] * tgt.n[i] for i in idx) / wn
    num = den = 0.0
    for i in idx:
        d = x[i] - xbar
        num += d * tgt.rs[i]
        den += tgt.n[i] * d * d
    if den <= 0:
        return 0.0
    b = num / den
    var = 0.0
    for i in idx:
        d = x[i] - xbar
        resid = tgt.rs[i] - b * tgt.n[i] * d
        var += d * d * resid * resid
    var /= den * den
    return b / sqrt(var) if var > 0 else 0.0


def spread(x: list[float], tgt: Target, k: int = 5) -> float | None:
    """Top versus bottom quintile of the feature, in the target's units.

    Quintiles are cut on the sessions actually present for this
    feature, so a feature with gaps is not penalised for them.
    """
    idx = [i for i, v in enumerate(x) if v is not None]
    if len(idx) < 200:
        return None
    s = sorted(x[i] for i in idx)
    lo_cut, hi_cut = s[len(s) // k], s[(k - 1) * len(s) // k]
    lo_s = lo_n = hi_s = hi_n = 0.0
    for i in idx:
        if x[i] <= lo_cut:
            lo_s += tgt.ys[i]
            lo_n += tgt.n[i]
        elif x[i] >= hi_cut:
            hi_s += tgt.ys[i]
            hi_n += tgt.n[i]
    if lo_n < 100 or hi_n < 100:
        return None
    return hi_s / hi_n - lo_s / lo_n


def mutual_bits(x: list[float], tgt: Target, kx: int = 5,
                ky: int = 3) -> float | None:
    """I(feature; target) in millibits, minus its own plug-in bias.

    The plug-in estimator is biased upward by about
    (kx-1)(ky-1) / (2 n ln 2) bits whatever the truth, which on a
    5x3 grid and thirty thousand trades is about 0.19 millibits. It
    is subtracted so that a reported value near zero means near zero.
    """
    from math import log2
    idx = [i for i, v in enumerate(x) if v is not None]
    if len(idx) < 200:
        return None
    s = sorted(x[i] for i in idx)
    cuts = [s[j * len(s) // kx] for j in range(1, kx)]
    yb = tgt.bin_target(ky)
    grid = [[0] * ky for _ in range(kx)]
    for i in idx:
        b = sum(1 for c in cuts if x[i] >= c)
        row = grid[b]
        for q in yb[i]:
            row[q] += 1
    n = sum(sum(r) for r in grid)
    if n < 200:
        return None
    rows = [sum(r) for r in grid]
    cols = [sum(grid[a][q] for a in range(kx)) for q in range(ky)]
    mi = 0.0
    for a in range(kx):
        for q in range(ky):
            c = grid[a][q]
            if c and rows[a] and cols[q]:
                mi += (c / n) * log2((c / n) / ((rows[a] / n) *
                                                (cols[q] / n)))
    bias = (kx - 1) * (ky - 1) / (2.0 * n * 0.6931471805599453)
    return 1000.0 * (mi - bias)


def two_sided_p(t: float) -> float:
    return erfc(abs(t) / sqrt(2.0))


def bonferroni_t(family: int, alpha: float = 0.05) -> float:
    want = alpha / max(family, 1)
    lo, hi = 0.0, 12.0
    for _ in range(90):
        mid = (lo + hi) / 2.0
        if erfc(mid / sqrt(2.0)) > want:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0
