"""P819 — the objective itself: P(pass evaluation) x P(reach withdrawal).

Every milestone in this programme has been told to maximise the chance
of being paid, and every milestone has reported expectancy instead,
because expectancy is one number and a payout probability needs a
simulator. This module is that simulator, so the objective can be
measured rather than approximated by a proxy that correlates with it.

**Why expectancy is the wrong proxy.** A prop evaluation is a barrier
problem: an account passes by touching a profit target before touching
a drawdown limit. Two strategies with identical expectancy can have
very different pass rates if one reaches the target in a few large
winners and the other grinds, because the drawdown limit is a *path*
constraint and expectancy is a *terminal* quantity. P814 measured this
directly: the exit that maximised expectancy passed an evaluation less
often than one that did not.

**The firm geometries** are the ones P814 established from published
rulebooks, and are stated as data rather than hidden in the code:

* FTMO-style — 10% profit target, 10% maximum drawdown measured from
  the starting balance, 5% daily loss limit;
* Topstep-style — 6% target, 3% drawdown *trailing* the equity peak,
  which is much harsher and is the standard futures geometry.

**The bootstrap resamples days, not trades.** A day on which four
instruments all stopped out is one bad day for a drawdown limit, not
four independent draws, so the unit of resampling is the calendar day
with every instrument's outcome attached. Blocks of consecutive days
preserve streaks, which P813 showed are present.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

BLOCK = 5            # trading week; preserves the streak structure


@dataclass(frozen=True)
class Firm:
    """One firm's barrier geometry. Fractions of the starting balance."""

    name: str
    target: float           # profit needed to pass
    drawdown: float         # maximum loss permitted
    daily_limit: float | None   # maximum loss in one day, None if absent
    trailing: bool          # drawdown measured from the equity peak?
    max_days: int           # trading days before the attempt expires


FIRMS = (
    Firm("FTMO-style", 0.10, 0.10, 0.05, False, 120),
    Firm("Topstep-style", 0.06, 0.03, None, True, 120),
)

# The funded stage. The account is live; the gate is the profit needed
# before a first withdrawal may be requested. Drawdown rules carry over.
WITHDRAWAL_GATE = 0.05


def _sample(days, n, rng):
    """`n` days drawn as consecutive blocks, wrapping at the end."""
    m = len(days)
    out = []
    while len(out) < n:
        i = rng.randrange(m)
        out.extend(days[(i + k) % m] for k in range(BLOCK))
    return out[:n]


def _attempt(days, firm: Firm, risk: float, gate: float, rng) -> str:
    """One attempt. Returns 'passed', 'breached' or 'expired'.

    Equity is tracked in fractions of the starting balance and risk is
    fixed fractional on that balance, which is how these accounts
    actually size: the drawdown limit is quoted in account currency, so
    compounding the risk would change the barrier geometry mid-attempt.
    """
    eq = 0.0
    peak = 0.0
    for day in _sample(days, firm.max_days, rng):
        start = eq
        for r in day:
            eq += risk * r
            floor = (peak - firm.drawdown) if firm.trailing else -firm.drawdown
            if eq <= floor:
                return "breached"
            peak = max(peak, eq)
        if firm.daily_limit is not None and (eq - start) <= -firm.daily_limit:
            return "breached"
        if eq >= gate:
            return "passed"
    return "expired"


def two_stage(days, firm: Firm, *, risk: float, paths: int = 4000,
              seed: int = 819) -> dict:
    """P(pass) and P(reach the first withdrawal), and their product.

    The second stage is simulated only for the paths that cleared the
    first, which is what makes the product a joint probability rather
    than the product of two marginals computed on different samples.
    """
    if not days:
        return {"ran": False}
    rng = random.Random(seed)
    passed = breached = expired = 0
    paid = 0
    for _ in range(paths):
        res = _attempt(days, firm, risk, firm.target, rng)
        if res == "passed":
            passed += 1
            # Funded. Same drawdown geometry, a fresh balance, and the
            # gate is the first withdrawal rather than the pass target.
            if _attempt(days, firm, risk, WITHDRAWAL_GATE, rng) == "passed":
                paid += 1
        elif res == "breached":
            breached += 1
        else:
            expired += 1
    return {"ran": True, "paths": paths, "risk": risk, "firm": firm.name,
            "p_pass": passed / paths,
            "p_breach": breached / paths,
            "p_expire": expired / paths,
            "p_withdraw_given_pass": (paid / passed) if passed else None,
            "p_payout": paid / paths}


def daily(rows, *, key="_day", value="y_orb_net") -> list[list[float]]:
    """Group per-session outcomes into days, keeping same-day trades together.

    Days on which nothing traded are kept as empty days: an evaluation
    has a calendar and a strategy that sits out is spending it.
    """
    by: dict[str, list[float]] = {}
    for r in rows:
        v = r.get(value)
        by.setdefault(r[key], [])
        if v is not None:
            by[r[key]].append(v)
    return [by[d] for d in sorted(by)]


def sweep(days, *, risks=(0.0025, 0.005, 0.0075, 0.01), paths: int = 4000,
          seed: int = 819) -> list[dict]:
    """Every firm at every risk fraction, because the answer moves with both."""
    return [two_stage(days, f, risk=x, paths=paths, seed=seed)
            for f in FIRMS for x in risks]
