"""P819 — the smallest honest predictor, and the measurement that matters.

The milestone's question is not "can ORB be improved" but "does the
information available when the opening range closes exceed what ORB
extracts from it". That is a question about an information set, not
about a rule, so it needs a model that uses the whole feature vector
rather than one variable at a time — and the weakest such model that
will answer it, because a strong one would answer a different question
about its own capacity.

**Ridge regression by normal equations, solved by Gaussian elimination.**
Fifty features give a fifty-by-fifty system, which is a hundred and
twenty thousand operations and needs no library. The ridge penalty is
not tuned on the outcome: it is fixed at a value that keeps the system
conditioned, and the sensitivity of every headline number to it is
reported. A model chosen for its score is a model that has seen the
score.

**The measurement is the out-of-sample information coefficient** — the
rank correlation between a prediction made from data available at 10:00
and what actually happened afterwards. It is computed on a rolling
origin: fit on the trailing window, predict the next block, never look
forward. Rank correlation rather than R-squared because the outcome has
fat tails and one session should not set the answer.

**And it is compared against three things**, because an information
coefficient alone means nothing. What ORB itself achieves on the same
target. What the same pipeline achieves when the target is shuffled.
And what it achieves when the features are shuffled. If the real number
does not clear both shuffles, there is no information, only a fit.
"""

from __future__ import annotations

import random
from math import sqrt


def encode(rows, names, *, max_levels: int = 6,
           keep: tuple = ("_", "y_", "t_")):
    """Split the feature list into numeric columns and one-hot indicators.

    A categorical cannot be handed to a regression as an integer code
    without asserting that its levels are ordered and evenly spaced,
    which for a liquidity state is false. Dropping them instead would
    understate the information set, and understating it is exactly the
    error this milestone is trying not to make. So they are one-hot
    encoded, and the encoding is fitted on the rows given rather than on
    any later block.

    `keep` names the prefixes of the non-feature columns carried through
    to the encoded rows -- identifiers and targets. It is a parameter
    rather than a literal because a caller that adds a target under a
    new prefix gets it silently dropped otherwise, and then every model
    on it reports "did not run" with no indication of why. P820 lost a
    run to exactly that.
    """
    numeric, cats = [], []
    for n in names:
        vals = [r.get(n) for r in rows[:4000] if r.get(n) is not None]
        if not vals:
            continue
        if all(isinstance(v, (int, float)) and not isinstance(v, bool)
               for v in vals):
            numeric.append(n)
        elif len({str(v) for v in vals}) <= max_levels:
            cats.append((n, sorted({str(v) for v in vals})))
    cols = list(numeric)
    for n, levels in cats:
        cols.extend(f"{n}={lv}" for lv in levels)
    out = []
    for r in rows:
        d = {c: r.get(c) for c in numeric}
        for n, levels in cats:
            v = r.get(n)
            for lv in levels:
                d[f"{n}={lv}"] = (1.0 if str(v) == lv else 0.0) \
                    if v is not None else None
        d.update({k: r[k] for k in r if k.startswith(keep)})
        out.append(d)
    return out, cols


def standardise(rows, names, ref=None):
    """Centre and scale by the reference block's robust statistics."""
    src = ref if ref is not None else rows
    stats = {}
    for n in names:
        v = sorted(r[n] for r in src if r.get(n) is not None)
        if len(v) < 20:
            stats[n] = (0.0, 1.0)
            continue
        med = v[len(v) // 2]
        q1, q3 = v[len(v) // 4], v[3 * len(v) // 4]
        scale = (q3 - q1) / 1.349
        stats[n] = (med, scale if scale > 1e-12 else 1.0)
    out = []
    for r in rows:
        x = []
        for n in names:
            med, sc = stats[n]
            val = r.get(n)
            z = 0.0 if val is None else (val - med) / sc
            x.append(max(-4.0, min(4.0, z)))
        out.append(x)
    return out, stats


def ridge(X, y, lam: float = 10.0):
    """Solve (X'X + lam I) b = X'y by Gaussian elimination with pivoting."""
    n, k = len(X), len(X[0])
    if n <= k + 2:
        return None
    a = [[0.0] * (k + 1) for _ in range(k)]
    for i in range(n):
        xi, yi = X[i], y[i]
        for p in range(k):
            xp = xi[p]
            if xp == 0.0:
                continue
            row = a[p]
            for q in range(p, k):
                row[q] += xp * xi[q]
            row[k] += xp * yi
    for p in range(k):
        a[p][p] += lam
        for q in range(p):
            a[p][q] = a[q][p]
    for p in range(k):
        piv = max(range(p, k), key=lambda r: abs(a[r][p]))
        if abs(a[piv][p]) < 1e-12:
            return None
        a[p], a[piv] = a[piv], a[p]
        d = a[p][p]
        for q in range(p, k + 1):
            a[p][q] /= d
        for r in range(k):
            if r == p:
                continue
            f = a[r][p]
            if f == 0.0:
                continue
            for q in range(p, k + 1):
                a[r][q] -= f * a[p][q]
    return [a[i][k] for i in range(k)]


def predict(x, beta):
    return sum(a * b for a, b in zip(x, beta, strict=True))


def _ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(xs, ys):
    if len(xs) < 8:
        return None
    a, b = _ranks(list(xs)), _ranks(list(ys))
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=True))
    da = sqrt(sum((x - ma) ** 2 for x in a))
    db = sqrt(sum((y - mb) ** 2 for y in b))
    return num / (da * db) if da > 0 and db > 0 else None


def solve(xtx, xty, k: int, lam: float):
    """Solve (X'X + lam I) b = X'y from prebuilt cross-products."""
    a = [[xtx[p][q] + (lam if p == q else 0.0) for q in range(k)] + [xty[p]]
         for p in range(k)]
    for p in range(k):
        piv = max(range(p, k), key=lambda r: abs(a[r][p]))
        if abs(a[piv][p]) < 1e-12:
            return None
        a[p], a[piv] = a[piv], a[p]
        d = a[p][p]
        for q in range(p, k + 1):
            a[p][q] /= d
        for r in range(k):
            if r == p:
                continue
            f = a[r][p]
            if f == 0.0:
                continue
            for q in range(p, k + 1):
                a[r][q] -= f * a[p][q]
    return [a[i][k] for i in range(k)]


def rolling_ic(rows, names, target, *, train: int = 400, step: int = 100,
               lam: float = 10.0, key=lambda r: r["_day"], keep: bool = False):
    """Out-of-sample information coefficient on an expanding origin.

    Rows are sorted by date and cut into blocks. Each block is predicted
    by a model fitted only on the rows before it, so no prediction has
    seen its own outcome or anything after it.

    The cross-product matrix is accumulated rather than rebuilt. An
    expanding window adds rows and never removes them, so X'X after
    block b is X'X after block b-1 plus the new rows' contribution, and
    the whole pass costs one sweep instead of one per block. On this
    panel that is the difference between four minutes and four hours,
    and the answer is identical either way.

    Standardisation is fixed on the first training block. That keeps it
    causal — the first block is entirely past — and it is what makes the
    accumulation valid, since a rescaling partway through would
    invalidate everything already summed.
    """
    rs = sorted([r for r in rows if r.get(target) is not None], key=key)
    n = len(rs)
    if n < train + step:
        return {"ran": False, "n": n}
    k = len(names)
    X, _st = standardise(rs, names, ref=rs[:train])
    y = [r[target] for r in rs]
    xtx = [[0.0] * k for _ in range(k)]
    xty = [0.0] * k
    filled = 0

    def absorb(lo, hi):
        for i in range(lo, hi):
            xi, yi = X[i], y[i]
            for p in range(k):
                xp = xi[p]
                if xp == 0.0:
                    continue
                row = xtx[p]
                for q in range(p, k):
                    row[q] += xp * xi[q]
                xty[p] += xp * yi

    preds, actual, scored, blocks = [], [], [], 0
    for s in range(train, n - 1, step):
        absorb(filled, s)
        filled = s
        test = rs[s:s + step]
        if len(test) < 20:
            break
        full = [[xtx[min(p, q)][max(p, q)] for q in range(k)]
                for p in range(k)]
        beta = solve(full, xty, k, lam)
        if beta is None:
            continue
        for i in range(s, min(s + step, n)):
            preds.append(predict(X[i], beta))
            actual.append(y[i])
            scored.append(rs[i])
        blocks += 1
    if len(preds) < 60:
        return {"ran": False, "n": len(preds)}
    ic = spearman(preds, actual)
    out = {"ran": True, "n": len(preds), "blocks": blocks,
           "ic": round(ic, 5) if ic is not None else None,
           "train": train, "step": step, "lam": lam}
    if keep:
        # The out-of-sample predictions themselves, in scoring order,
        # with the rows they belong to. An information coefficient says
        # whether the ordering is right; only the predictions say what
        # the ordering is worth, and only the rows say on which days.
        out["preds"], out["actual"], out["scored"] = preds, actual, scored
    return out


def ic_with_controls(rows, names, target, *, draws: int = 60, seed: int = 819,
                     **kw):
    """The real information coefficient beside two shuffles.

    Shuffling the target destroys the relationship and keeps everything
    else — the feature correlations, the fitting procedure, the block
    structure. Shuffling the features destroys the relationship and
    keeps the target's own serial structure. A real IC has to clear
    both, and the second is the one that catches a pipeline that is
    simply fitting a trend.
    """
    real = rolling_ic(rows, names, target, **kw)
    if not real.get("ran"):
        return {"real": real, "ran": False}
    rng = random.Random(seed)
    null_y, null_x = [], []
    for _ in range(draws):
        ys = [r[target] for r in rows if r.get(target) is not None]
        rng.shuffle(ys)
        it = iter(ys)
        shuffled = [{**r, target: next(it)} for r in rows
                    if r.get(target) is not None]
        a = rolling_ic(shuffled, names, target, **kw)
        if a.get("ic") is not None:
            null_y.append(abs(a["ic"]))
        idx = list(range(len(rows)))
        rng.shuffle(idx)
        swapped = [{**rows[i], **{n: rows[j].get(n) for n in names}}
                   for i, j in enumerate(idx)]
        b = rolling_ic(swapped, names, target, **kw)
        if b.get("ic") is not None:
            null_x.append(abs(b["ic"]))
    out = {"real": real, "ran": True}
    for label, null in (("shuffled_target", null_y),
                        ("shuffled_features", null_x)):
        if not null:
            out[label] = {"ran": False}
            continue
        null.sort()
        obs = abs(real["ic"])
        k = sum(1 for x in null if x >= obs)
        out[label] = {"draws": len(null),
                      "null_p95": round(null[int(0.95 * len(null))], 5),
                      "p": round((k + 1) / (len(null) + 1), 4),
                      "clears": (k + 1) / (len(null) + 1) < 0.05}
    return out
