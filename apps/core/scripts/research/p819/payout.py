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

# P820 Phase 7: the five firms the brief names, with P800's rules and
# P800's own grades for how well each was retrieved. A grade is carried
# because two of these were never fully verified and a simulation that
# hides that is asserting more than it knows.
#
# `gate` is the profit that must be earned in the FUNDED account before
# a first withdrawal. It is the part the programme ignored for a long
# time and it dominates: Apex and MyFundedFutures require 4.2% of the
# account on top of a 6% evaluation, which is a second evaluation
# wearing a different name.
NAMED_FIRMS = (
    (Firm("FTMO", 0.10, 0.10, 0.05, False, 120), 0.010, "PRIMARY_FULL"),
    (Firm("Topstep", 0.06, 0.03, None, True, 120), 0.0075, "PRIMARY_FULL"),
    (Firm("Apex", 0.06, 0.04, None, True, 120), 0.042, "SNIPPET_ONLY"),
    (Firm("MyFundedFutures", 0.06, 0.04, None, True, 120), 0.042,
     "PRIMARY_FULL"),
    (Firm("FundedNext", 0.06, 0.04, None, True, 120), 0.005,
     "PRIMARY_FULL"),
    (Firm("Tradeify", 0.06, 0.04, None, True, 120), 0.005, "UNVERIFIED"),
)

# The funded stage when no firm-specific gate is given.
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


def _days_to(days, firm: Firm, risk: float, gate: float, rng):
    """As `_attempt`, but also returns how many days the attempt took."""
    eq = 0.0
    peak = 0.0
    sample = _sample(days, firm.max_days, rng)
    for n, day in enumerate(sample, 1):
        start = eq
        for r in day:
            eq += risk * r
            floor = (peak - firm.drawdown) if firm.trailing else -firm.drawdown
            if eq <= floor:
                return "breached", n
            peak = max(peak, eq)
        if firm.daily_limit is not None and (eq - start) <= -firm.daily_limit:
            return "breached", n
        if eq >= gate:
            return "passed", n
    return "expired", firm.max_days


def two_stage(days, firm: Firm, *, risk: float, paths: int = 4000,
              seed: int = 819, gate: float | None = None) -> dict:
    """P(pass), P(reach the first withdrawal), their product, and timing.

    The second stage is simulated only for the paths that cleared the
    first, which is what makes the product a joint probability rather
    than the product of two marginals computed on different samples.

    `gate` is the funded-stage profit needed before a first withdrawal.
    Passing the firm's own gate rather than a single constant is what
    makes Phase 7's firm ranking mean anything: on a 6% evaluation, a
    4.2% withdrawal gate is most of a second evaluation.

    Risk of ruin is reported as the breach probability across BOTH
    stages, which is the quantity a trader actually faces -- breaching
    a funded account after passing is still losing the account.
    """
    if not days:
        return {"ran": False}
    g = WITHDRAWAL_GATE if gate is None else gate
    rng = random.Random(seed)
    passed = breached = expired = paid = 0
    funded_breach = 0
    to_pass, to_pay = [], []
    for _ in range(paths):
        res, n1 = _days_to(days, firm, risk, firm.target, rng)
        if res == "passed":
            passed += 1
            to_pass.append(n1)
            res2, n2 = _days_to(days, firm, risk, g, rng)
            if res2 == "passed":
                paid += 1
                to_pay.append(n1 + n2)
            elif res2 == "breached":
                funded_breach += 1
        elif res == "breached":
            breached += 1
        else:
            expired += 1

    def med(v):
        return sorted(v)[len(v) // 2] if v else None
    return {"ran": True, "paths": paths, "risk": risk, "firm": firm.name,
            "withdrawal_gate": g,
            "p_pass": passed / paths,
            "p_breach": breached / paths,
            "p_expire": expired / paths,
            "p_withdraw_given_pass": (paid / passed) if passed else None,
            "p_payout": paid / paths,
            # Ruin across both stages: the account is lost either way.
            "p_ruin": (breached + funded_breach) / paths,
            "median_days_to_pass": med(to_pass),
            "median_days_to_payout": med(to_pay)}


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


def named_sweep(days, *, risks=(0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015),
                paths: int = 3000, seed: int = 820) -> list[dict]:
    """Phase 7: the five named firms at the six risk fractions asked for."""
    out = []
    for firm, gate, grade in NAMED_FIRMS:
        for x in risks:
            r = two_stage(days, firm, risk=x, paths=paths, seed=seed,
                          gate=gate)
            if r.get("ran"):
                r["grade"] = grade
                out.append(r)
    return out
