"""P827 — measuring information content without fooling ourselves.

ONE MISTAKE WOULD INVALIDATE THE WHOLE MILESTONE
------------------------------------------------
An intermarket feature takes ONE value per session and is then
attached to every instrument traded that session. On a sixteen-
instrument universe that is sixteen copies of the same number. Treat
those as sixteen observations and the standard error shrinks by four,
the t-statistic quadruples, and a feature with no content at all
clears any threshold you care to set.

This is the programme's recurring failure in a new costume -- P819
through P826 each found a quantity doing double duty somewhere -- and
it is the single thing most likely to produce a false discovery here.
Every statistic in this module therefore resamples SESSIONS, not
trades. A bootstrap draw takes a whole session's trades or none of
them, so the replication inside a session buys no precision, which is
correct, because it carries no independent information.

WHAT IS MEASURED
----------------
Three things, because they answer different questions and a source
can score on one and not another.

  rank correlation   monotone association, sign included, cheap and
                     comparable across features of different scale
  mutual information how much the feature says about the target in
                     bits, picking up non-monotone structure that a
                     correlation misses entirely
  decile spread      the economic version: top decile minus bottom
                     decile of the target, in the target's own units

Bins are cut on the FIT period and applied unchanged to the TEST
period. A quantile recomputed on the test period would let the test
set choose its own edges, which is a quiet way of fitting on it.

MULTIPLICITY
------------
Roughly two hundred and fifty features are measured. At the five per
cent level, twelve of them clear by construction. Every headline
number is therefore reported against a Bonferroni threshold for the
whole family, and the family's hit RATE is compared to the five per
cent a pure-noise family would give. A source that beats its own
noise rate is interesting; a source with three significant features
out of sixty is not.
"""

from __future__ import annotations

import random
from math import log2, sqrt


def ranks(xs: list[float]) -> list[float]:
    """Average ranks, ties shared, so Spearman is exact on ties."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        share = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[order[k]] = share
        i = j + 1
    return out


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sxx = syy = 0.0
    for x, y in zip(xs, ys, strict=True):
        dx, dy = x - mx, y - my
        sxy += dx * dy
        sxx += dx * dx
        syy += dy * dy
    if sxx <= 0 or syy <= 0:
        return 0.0
    return sxy / sqrt(sxx * syy)


def spearman(xs: list[float], ys: list[float]) -> float:
    return pearson(ranks(xs), ranks(ys))


def edges(xs: list[float], k: int) -> list[float]:
    """k-quantile cut points from a FIT sample, k-1 of them."""
    s = sorted(xs)
    return [s[int(len(s) * i / k)] for i in range(1, k)]


def bucket(x: float, cuts: list[float]) -> int:
    lo = 0
    for c in cuts:
        if x < c:
            return lo
        lo += 1
    return lo


def mutual_info(xb: list[int], yb: list[int]) -> float:
    """I(X;Y) in bits from two already-binned sequences.

    Plug-in, so it is biased UPWARD by roughly (bx-1)(by-1)/(2 n ln 2)
    bits whatever the truth. The bias is the same for every feature
    measured on the same grid and the same n, so the ranking is fair,
    and the driver subtracts a shuffled baseline before reporting a
    level.
    """
    n = len(xb)
    if n == 0:
        return 0.0
    px: dict[int, int] = {}
    py: dict[int, int] = {}
    pxy: dict[tuple[int, int], int] = {}
    for a, b in zip(xb, yb, strict=True):
        px[a] = px.get(a, 0) + 1
        py[b] = py.get(b, 0) + 1
        pxy[(a, b)] = pxy.get((a, b), 0) + 1
    out = 0.0
    for (a, b), c in pxy.items():
        joint = c / n
        out += joint * log2(joint / ((px[a] / n) * (py[b] / n)))
    return out


def by_session(rows: list[dict], key: str = "_day") -> dict:
    """Index rows by session so a bootstrap can draw whole sessions."""
    g: dict[str, list[dict]] = {}
    for r in rows:
        g.setdefault(str(r[key]), []).append(r)
    return g


def session_bootstrap(rows: list[dict], stat, draws: int = 400,
                      seed: int = 827) -> tuple[float, float, float]:
    """point estimate, bootstrap sd, bootstrap t -- clustered by day.

    Sessions are drawn with replacement until the resample holds about
    as many trades as the original. Drawing a fixed NUMBER of sessions
    would be fine too; drawing to a trade count keeps the resample
    comparable when session sizes vary, which they do once FOMC days
    and thin instruments are excluded.
    """
    point = stat(rows)
    if point is None:
        return 0.0, 0.0, 0.0
    g = list(by_session(rows).values())
    if len(g) < 20:
        return point, 0.0, 0.0
    rng = random.Random(seed)
    target = len(rows)
    vals: list[float] = []
    for _ in range(draws):
        got: list[dict] = []
        while len(got) < target:
            got.extend(g[rng.randrange(len(g))])
        v = stat(got)
        if v is not None:
            vals.append(v)
    if len(vals) < 20:
        return point, 0.0, 0.0
    m = sum(vals) / len(vals)
    sd = sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))
    return point, sd, (point / sd if sd > 0 else 0.0)


def decile_spread(xs: list[float], ys: list[float],
                  cuts: list[float]) -> float | None:
    """Top bucket mean minus bottom bucket mean, in the target's units."""
    top: list[float] = []
    bot: list[float] = []
    k = len(cuts)
    for x, y in zip(xs, ys, strict=True):
        b = bucket(x, cuts)
        if b == 0:
            bot.append(y)
        elif b == k:
            top.append(y)
    if len(top) < 30 or len(bot) < 30:
        return None
    return sum(top) / len(top) - sum(bot) / len(bot)


def bonferroni_z(family: int, alpha: float = 0.05) -> float:
    """Two-sided normal cut for alpha/family, by bisection.

    No scipy here, and the inverse normal is not worth a polynomial
    approximation when the error function is in the standard library.
    """
    from math import erfc
    want = alpha / family
    lo, hi = 0.0, 12.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if erfc(mid / sqrt(2.0)) > want:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0
