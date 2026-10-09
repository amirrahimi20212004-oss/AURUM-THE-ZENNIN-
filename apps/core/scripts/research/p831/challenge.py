"""P831 Phase 6 — can this edge buy a funded account, at measured cost?

A funded-account challenge is a barrier problem, not an expectancy
problem. The account passes if cumulative profit reaches the target
before the drawdown limit is breached, and P825 established the
consequence that governs everything here: **a driftless series with
the same variance clears a symmetric challenge 25% to 40% of the
time**. So a raw pass rate says almost nothing. Only the lift over a
zero-drift series of identical variance does, and every figure this
module reports carries its own null beside it.

The null is built by shifting the SAME session returns to exactly
zero mean. That preserves the variance, the fat tails, the serial
structure and the clustering, and removes only the drift -- which is
the single quantity under test.

Risk is swept rather than chosen
--------------------------------
Pass probability is not monotone in risk. Too little and the target
is never reached inside the horizon; too much and the drawdown limit
is hit first. A single risk setting would therefore be a fitted
parameter wearing the clothes of an assumption, so the frontier is
reported whole.
"""

from __future__ import annotations

import random

# FTMO-style, the firm P822 settled on.
TARGET = 0.10           # profit target, fraction of starting balance
MAX_DD = 0.10           # maximum total drawdown from peak
DAILY_DD = 0.05         # maximum loss in one day
HORIZON = 250           # sessions before the attempt is abandoned


def run(day_returns, risk: float, rng: random.Random, *,
        target: float = TARGET, max_dd: float = MAX_DD,
        daily_dd: float = DAILY_DD, horizon: int = HORIZON) -> int:
    """One attempt. +1 passed, -1 breached, 0 ran out of sessions.

    Sessions are drawn with replacement from the observed set, which
    keeps each day's cross-instrument structure intact -- the day is
    the unit, so the sixteen instruments that share it stay together.
    """
    eq = peak = 1.0
    n = len(day_returns)
    for _ in range(horizon):
        r = day_returns[rng.randrange(n)] * risk
        if r <= -daily_dd:
            return -1
        eq *= (1.0 + r)
        peak = max(peak, eq)
        if eq <= peak * (1.0 - max_dd):
            return -1
        if eq >= 1.0 + target:
            return 1
    return 0


def rate(day_returns, risk: float, trials: int = 4000, seed: int = 831,
         **kw) -> dict:
    rng = random.Random(seed)
    passed = breached = 0
    for _ in range(trials):
        o = run(day_returns, risk, rng, **kw)
        passed += o == 1
        breached += o == -1
    return {"p_pass": passed / trials, "p_breach": breached / trials,
            "p_timeout": 1.0 - (passed + breached) / trials}


def with_null(day_returns, risk: float, trials: int = 4000, **kw) -> dict:
    """The pass rate, and the same series with its drift removed."""
    m = sum(day_returns) / len(day_returns)
    flat = [x - m for x in day_returns]
    obs = rate(day_returns, risk, trials, **kw)
    nul = rate(flat, risk, trials, seed=832, **kw)
    return {"risk": risk, "observed": obs["p_pass"], "null": nul["p_pass"],
            "lift": obs["p_pass"] - nul["p_pass"],
            "p_breach": obs["p_breach"],
            "null_breach": nul["p_breach"]}


def frontier(day_returns, risks=(0.005, 0.01, 0.02, 0.04, 0.08, 0.16),
             trials: int = 4000, **kw) -> list[dict]:
    return [with_null(day_returns, r, trials, **kw) for r in risks]
