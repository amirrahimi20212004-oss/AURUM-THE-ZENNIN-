"""P825 Q1, Q2 — concentration geometry, and the null it has to beat.

THE TAUTOLOGY THIS MODULE EXISTS TO AVOID
-----------------------------------------
"The top 10% of trades produce 300% of the profits" is true of almost
any trading record, including a coin flip. Sort anything heavy-tailed
by its own outcome and the top slice carries everything, because the
losers below it subtract. The statistic measures the SHAPE OF THE
DISTRIBUTION, not the presence of an edge, and it cannot be acted on
because the ranking is only knowable afterwards.

So every concentration measure here is computed twice:

  EX POST   trades ranked by what they actually returned. Reported
            because the brief asks for it, and labelled for what it
            is: a description of the tail, not a finding.
  EX ANTE   trades ranked by a forecast that existed before the
            trade. This is the only ranking a trader can use, and
            the only one whose concentration is actionable.

And the ex-post curve is compared against a NULL: the same geometry
on the same instruments with the direction chosen at random, which is
P822's forced-both-sides population. If the null's curve has the same
shape, concentration is a fact about markets rather than about this
strategy.

WHY THE CUMULATIVE CURVE OVERSHOOTS
-----------------------------------
Ranked best to worst, cumulative profit rises past 100% of the final
total and then falls back as the losers are added. The peak is the
"all of the profit" point: the fraction of trades you would hold if
you could discard every trade below them. It is always well under
100%, and quoting it as an achievement is the most common way this
analysis misleads.
"""

from __future__ import annotations

SHARES = (0.01, 0.05, 0.10, 0.20, 0.30, 0.50)


def _tot(v):
    return sum(v)


def profit_curve(values) -> dict:
    """Cumulative share of total profit, best trade first.

    `peak_share` is the fraction of trades at which cumulative profit
    is highest -- the point past which every further trade is, net,
    taking money away.
    """
    s = sorted(values, reverse=True)
    n = len(s)
    total = _tot(s)
    cum, run = [], 0.0
    for x in s:
        run += x
        cum.append(run)
    peak_i = max(range(n), key=lambda i: cum[i])
    return {
        "n": n, "total": total,
        "cum": cum,
        "peak_value": cum[peak_i],
        "peak_share_of_trades": (peak_i + 1) / n,
        "peak_multiple_of_total": (cum[peak_i] / total) if total else None,
        # measured against the curve's own PEAK, not against the net
        # total: when the net total is negative or near zero "what
        # fraction produces 90% of profits" has no answer, and the
        # peak is the quantity the question is really reaching for
        "share_for": {
            f"{int(q*100)}% of peak": _first_reaching(cum, q * cum[peak_i])
            for q in (0.5, 0.75, 0.9, 1.0)},
    }


def _first_reaching(cum, target):
    for i, c in enumerate(cum):
        if c >= target:
            return (i + 1) / len(cum)
    return None


def buckets(values, shares=SHARES) -> dict:
    """Top and bottom slices, ranked by the values themselves.

    Shares are taken against GROSS WINNINGS -- the sum of the positive
    trades -- not against the net total. The net total of a marginal
    strategy is a small number that can be either sign, and dividing
    by it turns a readable table into percentages like -170% and
    +180% that say nothing about concentration and everything about
    the denominator. Gross winnings is always positive and the share
    means what a reader expects it to mean.
    """
    s = sorted(values, reverse=True)
    n = len(s)
    total = _tot(s)
    gross = sum(x for x in s if x > 0)
    out = {}
    for q in shares:
        k = max(1, int(q * n))
        top, bot = s[:k], s[-k:]
        out[f"top {int(q*100)}%"] = {
            "n": k, "sum": sum(top), "mean": sum(top) / k,
            "share_of_gross": (sum(top) / gross) if gross else None}
        out[f"bottom {int(q*100)}%"] = {
            "n": k, "sum": sum(bot), "mean": sum(bot) / k,
            "share_of_gross": (sum(bot) / gross) if gross else None}
    out["_gross_winnings"] = gross
    out["_net_total"] = total
    return out


def gini_of_gains(values) -> float | None:
    """Gini over the POSITIVE part only.

    Gini is defined on a non-negative quantity. Trade returns are
    signed, and the usual fixes -- shifting everything up by the
    minimum, or taking absolute values -- both produce a number that
    moves when the loss tail moves and is not comparable between
    strategies. Restricting to gains gives a quantity with the
    standard meaning: how unevenly the winnings are spread. Losses
    are covered by the profit curve above, which keeps their sign.
    """
    g = sorted(x for x in values if x > 0)
    n = len(g)
    if n < 2:
        return None
    tot = sum(g)
    if tot <= 0:
        return None
    cum = 0.0
    for i, x in enumerate(g, start=1):
        cum += i * x
    return (2.0 * cum) / (n * tot) - (n + 1.0) / n


def lorenz(values, points: int = 21) -> list:
    """Lorenz points over the positive part, for plotting."""
    g = sorted(x for x in values if x > 0)
    n = len(g)
    if n < 2:
        return []
    tot = sum(g)
    out, run, j = [], 0.0, 0
    for k in range(points):
        frac = k / (points - 1)
        upto = int(frac * n)
        while j < upto:
            run += g[j]
            j += 1
        out.append((frac, run / tot if tot else 0.0))
    return out


def drawdown(values) -> dict:
    """Max drawdown of the equity curve in the given order."""
    eq = peak = 0.0
    worst = 0.0
    for x in values:
        eq += x
        peak = max(peak, eq)
        worst = min(worst, eq - peak)
    return {"max_drawdown": worst, "final": eq}


def compare(observed, null) -> dict:
    """Is the observed concentration different from the null's?"""
    po, pn = profit_curve(observed), profit_curve(null)
    return {
        "observed_peak_share": po["peak_share_of_trades"],
        "null_peak_share": pn["peak_share_of_trades"],
        "observed_gini": gini_of_gains(observed),
        "null_gini": gini_of_gains(null),
        "verdict":
            "concentration matches the null: it is a property of the "
            "return distribution, not of the strategy"
            if (po["peak_share_of_trades"] is not None
                and pn["peak_share_of_trades"] is not None
                and abs(po["peak_share_of_trades"]
                        - pn["peak_share_of_trades"]) < 0.05)
            else "concentration differs from the null",
    }
