"""P821 Q12 — a probability that is wrong about its own confidence is useless.

An information coefficient says whether an ordering is right. It says
nothing about whether "70%" means seventy percent, and for a sizing
engine that is the only thing that matters: the whole point of P821 is
to decide how large to trade, and size is a function of the stated
probability, not of its rank.

Four quantities, and they measure different failures.

**Brier score** -- mean squared error of the probability. One number,
decomposes exactly into reliability minus resolution plus uncertainty
(Murphy's decomposition), and that decomposition is reported because
the single number hides the trade-off: a model that always predicts
the base rate is perfectly reliable and useless.

**Log loss** punishes confident mistakes far harder than Brier does.
A sizing engine that says 95% and is wrong has done something much
worse than one that says 60% and is wrong, and Brier barely notices
the difference.

**Expected calibration error** is the average gap between stated and
realised probability across bins, which is the quantity a trader would
check by hand.

**Sharpness** is the spread of the predictions themselves. It is not a
measure of quality -- it is the thing calibration is traded against.
A forecast pinned to the base rate is perfectly calibrated and carries
no information, so sharpness has to be reported beside calibration or
the pair can be gamed.

Recalibration is **isotonic**, fitted on past blocks only. Platt
scaling assumes the miscalibration is a logistic squash, which is
false whenever a model is over-confident at one end and under-
confident at the other -- the common case for a tree node near a hard
base rate. Isotonic assumes only monotonicity.
"""

from __future__ import annotations

from math import log

EPS = 1e-12


def reliability(preds, actual, *, bins: int = 10) -> dict:
    """Binned stated-versus-realised, plus the four scores.

    Bins are equal-count rather than equal-width. Equal-width bins on a
    forecast that lives in a narrow band put almost every observation
    in one bucket and report a calibration error computed from three
    points in the tails.
    """
    ps = [(p, a) for p, a in zip(preds, actual, strict=True)
          if p is not None and a is not None]
    if len(ps) < bins * 10:
        return {"ran": False, "n": len(ps)}
    ps.sort()
    n = len(ps)
    base = sum(a for _p, a in ps) / n
    rows, ece, mce = [], 0.0, 0.0
    for b in range(bins):
        lo, hi = b * n // bins, (b + 1) * n // bins
        g = ps[lo:hi]
        if not g:
            continue
        mp = sum(p for p, _a in g) / len(g)
        ma = sum(a for _p, a in g) / len(g)
        rows.append({"bin": b, "n": len(g), "stated": mp, "realised": ma,
                     "gap": ma - mp})
        ece += (len(g) / n) * abs(ma - mp)
        mce = max(mce, abs(ma - mp))

    brier = sum((p - a) ** 2 for p, a in ps) / n
    ll = -sum(a * log(max(p, EPS)) + (1 - a) * log(max(1 - p, EPS))
              for p, a in ps) / n
    # Murphy: Brier = reliability - resolution + uncertainty.
    rel = sum((r["n"] / n) * (r["stated"] - r["realised"]) ** 2
              for r in rows)
    res = sum((r["n"] / n) * (r["realised"] - base) ** 2 for r in rows)
    unc = base * (1 - base)
    mp_all = sum(p for p, _a in ps) / n
    sharp = (sum((p - mp_all) ** 2 for p, _a in ps) / n) ** 0.5

    # The reference a forecast has to beat: always predict the base rate.
    brier_base = sum((base - a) ** 2 for _p, a in ps) / n
    return {
        "ran": True, "n": n, "bins": rows, "base_rate": base,
        "brier": brier, "brier_base_rate_model": brier_base,
        "brier_skill_score": 1 - brier / brier_base if brier_base > 0 else None,
        "log_loss": ll,
        "expected_calibration_error": ece,
        "max_calibration_error": mce,
        "sharpness": sharp,
        "murphy": {"reliability": rel, "resolution": res,
                   "uncertainty": unc,
                   "check": rel - res + unc},
    }


class Isotonic:
    """Monotone recalibration by pool-adjacent-violators.

    Fitted on a past block and applied forward. The fit is a step
    function, so a prediction between two steps is interpolated rather
    than snapped -- snapping would make the recalibrated output
    discrete, and a sizing rule reading it would jump.
    """

    __slots__ = ("x", "y")

    def __init__(self):
        self.x: list[float] = []
        self.y: list[float] = []

    def fit(self, preds, actual):
        ps = sorted((p, a) for p, a in zip(preds, actual, strict=True)
                    if p is not None and a is not None)
        if len(ps) < 50:
            return self
        # Pool adjacent violators.
        blocks = [[p, a, 1] for p, a in ps]          # [x, mean y, weight]
        i = 0
        while i < len(blocks) - 1:
            if blocks[i][1] <= blocks[i + 1][1]:
                i += 1
                continue
            w = blocks[i][2] + blocks[i + 1][2]
            m = (blocks[i][1] * blocks[i][2]
                 + blocks[i + 1][1] * blocks[i + 1][2]) / w
            blocks[i] = [blocks[i][0], m, w]
            del blocks[i + 1]
            if i > 0:
                i -= 1
        self.x = [b[0] for b in blocks]
        self.y = [b[1] for b in blocks]
        return self

    def __call__(self, p: float) -> float:
        if not self.x or p is None:
            return p
        if p <= self.x[0]:
            return self.y[0]
        if p >= self.x[-1]:
            return self.y[-1]
        lo, hi = 0, len(self.x) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.x[mid] <= p:
                lo = mid
            else:
                hi = mid
        span = self.x[hi] - self.x[lo]
        if span <= 0:
            return self.y[lo]
        t = (p - self.x[lo]) / span
        return self.y[lo] + t * (self.y[hi] - self.y[lo])


def rolling_calibration(rows, pred_key, actual_key, *, blocks: int = 8,
                        key=lambda r: r["_day"]) -> dict:
    """Calibration measured block by block, to expose drift.

    A model calibrated on average can be badly calibrated in every
    individual period, with the errors cancelling. Reporting only the
    pooled figure would hide exactly the failure a live engine suffers
    from.
    """
    rs = sorted([r for r in rows
                 if r.get(pred_key) is not None
                 and r.get(actual_key) is not None], key=key)
    if len(rs) < blocks * 200:
        return {"ran": False, "n": len(rs)}
    size = len(rs) // blocks
    out = []
    for b in range(blocks):
        g = rs[b * size:(b + 1) * size]
        r = reliability([x[pred_key] for x in g],
                        [x[actual_key] for x in g], bins=5)
        if r.get("ran"):
            out.append({"block": b, "from": key(g[0]), "to": key(g[-1]),
                        "ece": r["expected_calibration_error"],
                        "brier": r["brier"],
                        "brier_skill_score": r["brier_skill_score"],
                        "base_rate": r["base_rate"]})
    if not out:
        return {"ran": False}
    eces = [o["ece"] for o in out]
    bases = [o["base_rate"] for o in out]
    return {"ran": True, "blocks": out,
            "ece_mean": sum(eces) / len(eces),
            "ece_worst": max(eces),
            "base_rate_drift": max(bases) - min(bases)}
