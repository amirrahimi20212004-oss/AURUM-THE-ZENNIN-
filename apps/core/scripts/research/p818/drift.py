"""P818 Phases 14 and 17 — parameters move, and the question is when.

Phase 14 asks how long a chosen parameter stays the right one. Phase 17
asks whether the moment it stops being right can be detected from the
returns alone, before the loss column makes it obvious. They belong
together because the answer to the second is only useful if the answer
to the first is "not very long".

**Four detectors, all online, all hand-written.** They fail in
different directions and that is why all four are here. CUSUM and
Page-Hinkley are cheap and need a tolerance parameter chosen in
advance, which on a noisy series is most of the answer. ADWIN needs no
tolerance — it keeps a window, tries every split of it, and drops the
old part when a Hoeffding bound says the two halves cannot be the same
distribution — and pays for that with a false-alarm rate that has to
be set by a confidence level instead. Bayesian change-point detection
tracks a posterior over how long the current regime has lasted, which
is the only one of the four that reports uncertainty rather than a
verdict.

**The control this phase needs.** A detector fires on a random walk
too. Every alarm rate below is reported beside the rate the same
detector produces on the same series with its order shuffled, because
a detector that fires eleven times on real data and ten times on
scrambled data has detected the calendar.
"""

from __future__ import annotations

import random
from math import exp, inf, lgamma, log, pi, sqrt

# ------------------------------------------------------------- detectors

class CUSUM:
    """Two-sided cumulative sum. Alarms when drift accumulates past h."""

    def __init__(self, k: float = 0.5, h: float = 5.0):
        self.k, self.h = k, h
        self.gp = self.gn = 0.0
        self.n = 0
        self.mean = 0.0
        self.m2 = 0.0

    def update(self, x: float) -> bool:
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)
        if self.n < 30:
            return False
        sd = sqrt(self.m2 / (self.n - 1)) or 1e-12
        z = (x - self.mean) / sd
        self.gp = max(0.0, self.gp + z - self.k)
        self.gn = max(0.0, self.gn - z - self.k)
        if self.gp > self.h or self.gn > self.h:
            self.gp = self.gn = 0.0
            self.n, self.mean, self.m2 = 0, 0.0, 0.0
            return True
        return False


class PageHinkley:
    """Page-Hinkley, on standardised increments so lambda means the same
    thing on an R series as on a basis-point series."""

    def __init__(self, delta: float = 0.005, lam: float = 15.0):
        self.delta, self.lam = delta, lam
        self.n = 0
        self.mean = 0.0
        self.m2 = 0.0
        self.mt = 0.0
        self.mt_min = 0.0
        self.mt_max = 0.0

    def update(self, x: float) -> bool:
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)
        if self.n < 30:
            return False
        sd = sqrt(self.m2 / (self.n - 1)) or 1e-12
        z = (x - self.mean) / sd
        self.mt += z - self.delta
        self.mt_min = min(self.mt_min, self.mt)
        self.mt_max = max(self.mt_max, self.mt)
        if (self.mt - self.mt_min > self.lam) or \
           (self.mt_max - self.mt > self.lam):
            lam, delta = self.lam, self.delta
            self.__init__(delta, lam)
            return True
        return False


class ADWIN:
    """Adaptive windowing — no tolerance to choose, only a confidence.

    Keeps a window of recent values and, at every arrival, tries every
    split of it. If the two sides' means differ by more than a
    Hoeffding bound allows for their sizes, the older side is dropped
    and a change is declared. The bucket structure of the published
    algorithm is replaced here by a capped raw window, which is slower
    per step and exact rather than approximate; at a few thousand
    points that trade is free.
    """

    def __init__(self, delta: float = 0.002, max_window: int = 800,
                 min_side: int = 30):
        self.delta = delta
        self.max_window = max_window
        self.min_side = min_side
        self.w: list[float] = []

    def update(self, x: float) -> bool:
        self.w.append(x)
        if len(self.w) > self.max_window:
            del self.w[0]
        n = len(self.w)
        if n < 2 * self.min_side:
            return False
        total = sum(self.w)
        mu = total / n
        var = sum((v - mu) ** 2 for v in self.w) / n
        left_sum = 0.0
        for i in range(1, n):
            left_sum += self.w[i - 1]
            n0, n1 = i, n - i
            if n0 < self.min_side or n1 < self.min_side:
                continue
            m0 = left_sum / n0
            m1 = (total - left_sum) / n1
            m = 1.0 / (1.0 / n0 + 1.0 / n1)
            dd = log(2.0 * log(n) / self.delta) if n > 2 else 1.0
            eps = sqrt(2.0 / m * var * dd) + 2.0 / (3.0 * m) * dd
            if abs(m0 - m1) > eps:
                del self.w[:i]
                return True
        return False


def bocpd(xs, *, hazard: float = 1.0 / 250.0, mu0: float = 0.0,
          kappa0: float = 1.0, alpha0: float = 1.0, beta0: float = 1.0,
          threshold: float = 0.5, burn_in: int = 50):
    """Bayesian online change-point detection, Gaussian-conjugate.

    Returns, for each step, the posterior probability that the current
    run length is short — that is, that a change has just happened.
    Unlike the three detectors above this gives a graded answer, which
    is what a deployment actually needs: "probably a new regime" is an
    instruction to size down, not to stop.
    """
    n = len(xs)
    mu = [mu0]
    kap = [kappa0]
    al = [alpha0]
    be = [beta0]
    rl = [1.0]
    changes = []
    probs = []
    for t in range(n):
        x = xs[t]
        pred = []
        for i in range(len(rl)):
            df = 2.0 * al[i]
            scale2 = be[i] * (kap[i] + 1.0) / (al[i] * kap[i])
            z = (x - mu[i]) ** 2 / scale2
            lp = (lgamma((df + 1.0) / 2.0) - lgamma(df / 2.0)
                  - 0.5 * log(pi * df * scale2)
                  - (df + 1.0) / 2.0 * log(1.0 + z / df))
            pred.append(exp(max(lp, -700.0)))
        growth = [rl[i] * pred[i] * (1.0 - hazard) for i in range(len(rl))]
        cp = sum(rl[i] * pred[i] * hazard for i in range(len(rl)))
        new = [cp, *growth]
        tot = sum(new) or 1e-300
        new = [v / tot for v in new]
        nmu = [mu0]
        nkap = [kappa0]
        nal = [alpha0]
        nbe = [beta0]
        for i in range(len(rl)):
            k1 = kap[i] + 1.0
            nmu.append((kap[i] * mu[i] + x) / k1)
            nkap.append(k1)
            nal.append(al[i] + 0.5)
            nbe.append(be[i] + kap[i] * (x - mu[i]) ** 2 / (2.0 * k1))
        # Truncate the run-length posterior; the tail carries no mass.
        if len(new) > 400:
            new = new[:400]
            nmu, nkap, nal, nbe = (nmu[:400], nkap[:400], nal[:400],
                                   nbe[:400])
            s = sum(new) or 1e-300
            new = [v / s for v in new]
        rl, mu, kap, al, be = new, nmu, nkap, nal, nbe
        p_short = sum(rl[:10])
        probs.append(p_short)
        # The run length is short at the start by construction, so the
        # first bars always look like a change. Burn in, and then count
        # only a *rise* across the threshold rather than every step
        # spent above it, so one regime shift is one change point.
        if t >= burn_in and p_short > threshold and probs[t - 1] <= threshold:
            changes.append(t)
    return {"change_points": changes, "p_recent_change": probs}


def calibrate(series, factory, grid, *, target_per_1000: float = 1.0,
              reps: int = 5, seed: int = 818) -> float:
    """Pick a detector threshold by its false-alarm rate, not by eye.

    The threshold is set on *shuffled* copies of the very series being
    tested — same values, same marginal distribution, no time
    structure — and the smallest threshold whose false-alarm rate is
    under the target is kept. That makes every detector below
    comparable at a fixed false-positive budget, and it means the
    thresholds were never chosen by looking at whether the answer came
    out interesting.
    """
    rng = random.Random(seed)
    n = max(len(series), 1)
    for h in grid:
        rate = 0.0
        for _ in range(reps):
            sh = list(series)
            rng.shuffle(sh)
            det = factory(h)
            rate += sum(1 for v in sh if det.update(v))
        if 1000.0 * rate / (reps * n) <= target_per_1000:
            return h
    return grid[-1]


def alarm_rate(series, detector_factory) -> dict:
    """How often a detector fires, and how often it fires on noise.

    The second number is the one that matters. A detector is only
    telling you something if it fires materially more often on the real
    sequence than on the same values in a scrambled order.
    """
    det = detector_factory()
    fires = [i for i, v in enumerate(series) if det.update(v)]
    rng = random.Random(818)
    shuffled = list(series)
    rng.shuffle(shuffled)
    det2 = detector_factory()
    fires_null = [i for i, v in enumerate(shuffled) if det2.update(v)]
    n = max(len(series), 1)
    return {"alarms": len(fires), "alarms_per_1000": 1000.0 * len(fires) / n,
            "alarms_shuffled": len(fires_null),
            "alarms_shuffled_per_1000": 1000.0 * len(fires_null) / n,
            "lift": (len(fires) / len(fires_null)) if fires_null else None,
            "first_alarm": fires[0] if fires else None,
            "positions": fires[:40]}


# -------------------------------------------------- Phase 14: does it drift?

def rolling_best(per_period: dict[str, dict], axis_values) -> list:
    """The best value of one axis in each period, in order."""
    out = []
    for period in sorted(per_period):
        d = per_period[period]
        cand = [(v, d[v]) for v in axis_values if d.get(v) is not None]
        if not cand:
            continue
        out.append((period, max(cand, key=lambda kv: kv[1])[0]))
    return out


def persistence(seq) -> dict:
    """How often last period's best value is still best, and by how much.

    Two numbers, because they answer different questions. The hit rate
    says whether the argmax is stable. The rank correlation says
    whether the *ordering* is stable even when the winner changes,
    which is the property a deployment actually leans on: a
    configuration that is second best every year is fine.
    """
    if len(seq) < 3:
        return {"ran": False}
    vals = [v for _p, v in seq]
    same = sum(1 for i in range(1, len(vals)) if vals[i] == vals[i - 1])
    counts: dict[object, int] = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    mode_n = max(counts.values())
    return {"ran": True, "periods": len(vals),
            "carryover_rate": round(same / (len(vals) - 1), 4),
            "distinct_winners": len(counts),
            "modal_winner": max(counts, key=lambda k: counts[k]),
            "modal_share": round(mode_n / len(vals), 4),
            # Under no persistence the carry-over rate is one over the
            # number of distinct values ever seen; the excess over that
            # is the part worth acting on.
            "carryover_excess": round(
                same / (len(vals) - 1) - 1.0 / max(len(counts), 1), 4)}


def half_life(series) -> dict:
    """How fast the advantage of a fitted choice decays, by autocorrelation.

    Fits a one-parameter exponential to the autocorrelation of the
    series and reports where it crosses a half. A half-life shorter
    than the refit interval means the fitted parameter is stale before
    it is deployed, which is the finding this phase exists to make
    checkable.
    """
    n = len(series)
    if n < 12:
        return {"ran": False}
    m = sum(series) / n
    den = sum((v - m) ** 2 for v in series)
    if den <= 0:
        return {"ran": False}
    acf = []
    for lag in range(1, min(n // 2, 24)):
        num = sum((series[i] - m) * (series[i - lag] - m)
                  for i in range(lag, n))
        acf.append(num / den)
    hl = None
    for lag, v in enumerate(acf, start=1):
        if v <= 0.5:
            hl = lag
            break
    rho = acf[0] if acf else 0.0
    model_hl = (log(0.5) / log(rho)) if 0 < rho < 1 else inf
    return {"ran": True, "lag1_autocorr": round(rho, 4),
            "empirical_half_life": hl,
            "model_half_life": (round(model_hl, 2)
                                if model_hl != inf else None),
            "acf": [round(v, 4) for v in acf[:12]]}
