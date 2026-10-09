"""P825 Q6, Q7 — P(payout) that admits the edge might not be there.

EVERY PAYOUT NUMBER IN THIS PROGRAMME HAS BEEN CONDITIONAL
----------------------------------------------------------
P816 through P824 estimated P(payout) by resampling the observed daily
returns in blocks and walking each path against a firm's rules. That
answers a precise question: if the edge is exactly what we measured,
how often does a trader reach a withdrawal?

It is not the question anyone cares about. The measured edge is an
estimate with a standard error, and at the bands this milestone is
interested in the t-statistic is around 1.8 -- which means a
non-trivial probability that the true edge is zero or negative. A
simulation that resamples the observed days cannot see that: every
path it draws inherits the observed mean as if it were a fact.

The fix is one extra draw per path. Before resampling the days, draw
the TRUE mean from its sampling distribution and shift the daily
series to match. Paths where the draw comes out negative then behave
like what they are -- a strategy with no edge -- and the resulting
P(payout) is unconditional.

The difference is not cosmetic. A band with a large measured edge and
a small sample can have a high conditional P(payout) and a much lower
unconditional one, and it is the second number that describes what
happens if this is actually deployed.
"""

from __future__ import annotations

import random
from math import sqrt


def _stats(days):
    flat = [x for d in days for x in d]
    n = len(flat)
    if n < 2:
        return 0.0, 0.0, n
    m = sum(flat) / n
    sd = sqrt(sum((x - m) ** 2 for x in flat) / (n - 1))
    return m, sd / sqrt(n), n


def unconditional(days, firm, *, risk: float, two_stage, paths: int = 3000,
                  seed: int = 825, gate: float | None = None) -> dict:
    """P(payout) integrated over the uncertainty in the edge.

    Each outer draw picks a plausible true mean from the sampling
    distribution of the observed one, shifts every daily return by the
    difference, and runs a smaller inner simulation on that shifted
    series. Averaging over the outer draws integrates out the
    parameter uncertainty instead of conditioning on a point estimate.
    """
    mean, se, n = _stats(days)
    if n < 30 or se <= 0:
        return {"ran": False}
    rng = random.Random(seed)
    outer = 40
    inner = max(100, paths // outer)
    acc = {"p_pass": 0.0, "p_payout": 0.0, "p_ruin": 0.0}
    neg = 0
    for k in range(outer):
        draw = rng.gauss(mean, se)
        if draw < 0:
            neg += 1
        shift = draw - mean
        shifted = [[x + shift for x in d] for d in days]
        r = two_stage(shifted, firm, risk=risk, paths=inner,
                      seed=seed + k, gate=gate)
        if not r.get("ran"):
            continue
        acc["p_pass"] += r["p_pass"]
        acc["p_payout"] += r["p_payout"]
        acc["p_ruin"] += r.get("p_ruin") or 0.0
    for k in acc:
        acc[k] /= outer
    return {
        "ran": True, "observed_mean": mean, "se": se,
        "t": mean / se,
        "share_of_draws_with_no_edge": neg / outer,
        **acc,
    }


def compare(conditional: dict, unconditional_: dict) -> dict:
    """How much of the conditional payout was borrowed from certainty."""
    if not unconditional_.get("ran"):
        return {"ran": False}
    c = conditional.get("p_payout")
    u = unconditional_.get("p_payout")
    return {
        "conditional": c, "unconditional": u,
        "overstatement": (c - u) if (c is not None and u is not None)
        else None,
        "share_lost": ((c - u) / c) if (c and u is not None) else None,
        "draws_with_no_edge": unconditional_["share_of_draws_with_no_edge"],
    }
