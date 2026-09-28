"""P810 meta-analysis — how much the edge really moves, and what comes next.

A year's measured expectancy differs from the next year's for two
reasons: the edge itself moved, and the year was a small sample. Telling
those apart is the whole of a durability assessment, and a random-effects
model is the standard tool for it. It returns tau, the true
year-to-year dispersion after sampling noise is removed, and from tau a
prediction interval: not "where is the mean", which is a question about
the past, but "where will the next year land", which is the question
being asked.

DerSimonian and Laird for tau squared, Higgins, Thompson and Spiegelhalter
for the prediction interval. The t distribution is evaluated directly so
the intervals are not normal approximations at small k.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def _betacf(a: float, b: float, x: float) -> float:
    tiny, eps, itmax = 1e-30, 3e-12, 300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta, for the Student t distribution."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + b * math.log1p(-x) + a * math.log(x)
    ) * _betacf(b, a, 1.0 - x) / b


def t_cdf(t: float, df: float) -> float:
    if df <= 0:
        return float("nan")
    x = df / (df + t * t)
    p = 0.5 * betainc(df / 2.0, 0.5, x)
    return 1.0 - p if t > 0 else p


def t_quantile(p: float, df: float) -> float:
    """Inverse t by bisection. Accurate enough at any df this report uses."""
    lo, hi = -60.0, 60.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def normal_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


@dataclass(frozen=True, slots=True)
class RandomEffects:
    k: int
    fixed_mean: float
    mu: float
    se_mu: float
    tau: float
    tau2: float
    q: float
    i2: float
    ci95: tuple[float, float]
    prediction95: tuple[float, float]
    p_next_positive: float
    p_next_above: dict[str, float]

    def to_dict(self) -> dict:
        return {
            "units": self.k,
            "fixed_effect_mean": round(self.fixed_mean, 6),
            "random_effect_mean": round(self.mu, 6),
            "se_of_the_mean": round(self.se_mu, 6),
            "tau": round(self.tau, 6),
            "tau_squared": round(self.tau2, 8),
            "cochran_q": round(self.q, 3),
            "i_squared": round(self.i2, 4),
            "ci95_for_the_mean": [round(self.ci95[0], 6), round(self.ci95[1], 6)],
            "prediction95_for_a_new_unit": [
                round(self.prediction95[0], 6),
                round(self.prediction95[1], 6),
            ],
            "p_a_new_unit_is_positive": round(self.p_next_positive, 4),
            "p_a_new_unit_exceeds": {k: round(v, 4) for k, v in self.p_next_above.items()},
        }


def random_effects(
    effects: list[float], variances: list[float], *, thresholds=(0.0, 0.02, 0.05, 0.10)
) -> RandomEffects:
    """DerSimonian-Laird, with a prediction interval for one more unit."""
    k = len(effects)
    if k < 2:
        raise ValueError("a random-effects model needs at least two units")
    w = [1.0 / v if v > 0 else 0.0 for v in variances]
    sw = sum(w)
    fixed = sum(wi * yi for wi, yi in zip(w, effects, strict=False)) / sw
    q = sum(wi * (yi - fixed) ** 2 for wi, yi in zip(w, effects, strict=False))
    c = sw - sum(wi * wi for wi in w) / sw
    tau2 = max(0.0, (q - (k - 1)) / c) if c > 0 else 0.0
    ws = [1.0 / (v + tau2) for v in variances]
    sws = sum(ws)
    mu = sum(wi * yi for wi, yi in zip(ws, effects, strict=False)) / sws
    se_mu = math.sqrt(1.0 / sws)
    i2 = max(0.0, (q - (k - 1)) / q) if q > 0 else 0.0
    tcrit = t_quantile(0.975, max(1, k - 1))
    ci = (mu - tcrit * se_mu, mu + tcrit * se_mu)
    spread = math.sqrt(tau2 + se_mu * se_mu)
    pt = t_quantile(0.975, max(1, k - 2))
    pred = (mu - pt * spread, mu + pt * spread)
    df = max(1, k - 2)
    above = {}
    for thr in thresholds:
        z = (mu - thr) / spread if spread > 0 else (math.inf if mu > thr else -math.inf)
        above[f"{thr:+.2f}"] = 1.0 - t_cdf(-z, df) if math.isfinite(z) else (
            1.0 if mu > thr else 0.0
        )
    return RandomEffects(
        k=k,
        fixed_mean=fixed,
        mu=mu,
        se_mu=se_mu,
        tau=math.sqrt(tau2),
        tau2=tau2,
        q=q,
        i2=i2,
        ci95=ci,
        prediction95=pred,
        p_next_positive=above["+0.00"],
        p_next_above=above,
    )
