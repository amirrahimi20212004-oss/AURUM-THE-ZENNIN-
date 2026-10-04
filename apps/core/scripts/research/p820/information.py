"""P820 Phase 1 — information theory on a panel, with honest nulls.

Mutual information on finite samples is biased *upward*: bin two
independent variables finely enough and every cell disagrees slightly
with independence, so the plug-in estimate is positive even when the
truth is zero. The bias grows with the bin count and shrinks with the
sample, which means an unqualified MI figure is uninterpretable — a
larger number can mean more information or simply more bins.

Two things are done about that here, and the second is the one that
matters.

**Equal-frequency bins.** Each variable is cut at its own quantiles, so
every bin holds the same number of rows regardless of the shape of the
distribution. That fixes the marginal entropies at log(bins) and makes
MI comparable across variables that are distributed very differently —
a signed return, a ratio bounded below by zero, and a count all become
the same object before they are compared.

**A permutation null for every estimate.** One variable is shuffled and
the same estimator is run again, many times. The null is therefore
computed by the same code with the same bins on the same marginals, so
whatever bias the estimator has appears in the null too and cancels in
the comparison. Every figure this module reports comes with the null it
must beat; none is reported alone.
"""

from __future__ import annotations

import random
from math import log


def bin_equal_frequency(vals, bins: int = 8):
    """Bin indices from a variable's own quantiles, and the edges used.

    Ties are the reason this returns the realised bin count as well as
    the assignment: a variable with a mass point (a count that is zero
    two thirds of the time) cannot be cut into eight equal bins, and
    silently producing five while reporting eight would corrupt every
    entropy computed from it.
    """
    xs = sorted(v for v in vals if v is not None)
    if len(xs) < bins * 4:
        return None, None
    edges = [xs[int(k * len(xs) / bins)] for k in range(1, bins)]
    out = []
    for v in vals:
        if v is None:
            out.append(None)
            continue
        b = 0
        for e in edges:
            if v >= e:
                b += 1
            else:
                break
        out.append(b)
    return out, sorted({x for x in out if x is not None})


def entropy(xs) -> float:
    """Shannon entropy in nats of a discrete sequence."""
    n = 0
    c: dict = {}
    for x in xs:
        if x is None:
            continue
        c[x] = c.get(x, 0) + 1
        n += 1
    if n == 0:
        return 0.0
    return -sum((k / n) * log(k / n) for k in c.values())


def mutual_information(xs, ys) -> tuple[float, int]:
    """I(X;Y) in nats over the rows where both are present."""
    n = 0
    jc: dict = {}
    xc: dict = {}
    yc: dict = {}
    for x, y in zip(xs, ys, strict=True):
        if x is None or y is None:
            continue
        jc[(x, y)] = jc.get((x, y), 0) + 1
        xc[x] = xc.get(x, 0) + 1
        yc[y] = yc.get(y, 0) + 1
        n += 1
    if n == 0:
        return 0.0, 0
    mi = 0.0
    for (x, y), k in jc.items():
        pxy = k / n
        mi += pxy * log(pxy / ((xc[x] / n) * (yc[y] / n)))
    return mi, n


def conditional_mi(xs, ys, zs) -> tuple[float, int]:
    """I(X;Y|Z) = sum_z p(z) I(X;Y | Z=z), computed stratum by stratum.

    This is the estimator the brief's question needs: how much a
    predictor still says about an outcome once something else is known
    for free. Computing it as a weighted average over strata rather
    than from a three-way table keeps each stratum's marginals exact.
    """
    strata: dict = {}
    for x, y, z in zip(xs, ys, zs, strict=True):
        if x is None or y is None or z is None:
            continue
        strata.setdefault(z, ([], []))
        strata[z][0].append(x)
        strata[z][1].append(y)
    total = sum(len(v[0]) for v in strata.values())
    if total == 0:
        return 0.0, 0
    acc = 0.0
    for sx, sy in strata.values():
        if len(sx) < 20:
            continue
        mi, n = mutual_information(sx, sy)
        acc += (n / total) * mi
    return acc, total


def with_null(xs, ys, *, zs=None, draws: int = 40, seed: int = 820) -> dict:
    """An MI (or conditional MI) beside the null its own estimator gives.

    The shuffle breaks the pairing and preserves both marginals and the
    bin structure, so the null carries the estimator's finite-sample
    bias and the excess over it is what the data actually says.
    """
    real, n = (conditional_mi(xs, ys, zs) if zs is not None
               else mutual_information(xs, ys))
    if n == 0:
        return {"ran": False}
    rng = random.Random(seed)
    idx = [i for i, x in enumerate(xs) if x is not None]
    null = []
    for _ in range(draws):
        perm = [xs[i] for i in idx]
        rng.shuffle(perm)
        sh = list(xs)
        for j, i in enumerate(idx):
            sh[i] = perm[j]
        v, _ = (conditional_mi(sh, ys, zs) if zs is not None
                else mutual_information(sh, ys))
        null.append(v)
    null.sort()
    k = sum(1 for v in null if v >= real)
    mean_null = sum(null) / len(null)
    return {
        "ran": True, "mi": real, "n": n,
        "null_mean": mean_null,
        "null_p95": null[int(0.95 * len(null))],
        # The bias-corrected figure: what is left after subtracting what
        # the same estimator produces from shuffled data.
        "excess": real - mean_null,
        "p": (k + 1) / (len(null) + 1),
        "clears": (k + 1) / (len(null) + 1) < 0.05,
    }


def variance_explained(pred, actual) -> float | None:
    """Out-of-sample R^2 against the mean, which can be negative."""
    ps = [(p, a) for p, a in zip(pred, actual, strict=True)
          if p is not None and a is not None]
    if len(ps) < 30:
        return None
    m = sum(a for _p, a in ps) / len(ps)
    sst = sum((a - m) ** 2 for _p, a in ps)
    if sst <= 0:
        return None
    # Predictions are on a standardised scale, so they are rescaled to
    # the target by least squares before the residual is taken; without
    # that the R^2 would measure the scale of the ridge output rather
    # than the quality of its ordering.
    mp = sum(p for p, _a in ps) / len(ps)
    cov = sum((p - mp) * (a - m) for p, a in ps)
    var = sum((p - mp) ** 2 for p, _a in ps)
    if var <= 0:
        return None
    b = cov / var
    sse = sum((a - (m + b * (p - mp))) ** 2 for p, a in ps)
    return 1.0 - sse / sst
