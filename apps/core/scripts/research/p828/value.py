"""P828 — measuring what an action change is worth, honestly.

PAIRED, CLUSTERED, AND COMMITTED
--------------------------------
Three choices, each of which changes the answer.

PAIRED. Two policies are compared on the SAME sessions, so the
comparison differences away the session effect that dominates the
variance. An unpaired comparison of two policies each averaging about
+0.01 R with a standard deviation near 1.0 has no power at all; the
paired difference does.

CLUSTERED. A session contributes up to sixteen trades, one per
instrument, and they move together. Inference is on the per-day mean
of the paired difference, never on the trades, for the same reason
P827 clustered: trade-level standard errors are wrong by roughly the
square root of the universe size.

COMMITTED. The policy is chosen on a fit period and applied unchanged
to a held-out period. The alternative -- choosing per trade with
hindsight -- is the oracle, which is computed separately, labelled
unattainable, and never mixed in.

WHY SIZING IS NOT LIKE THE OTHERS
---------------------------------
A size multiplier cannot move a stop fill, so it acts on the R series
rather than on the tape. And a CONSTANT multiplier changes mean and
standard deviation in the same proportion: it cannot change the
Sharpe ratio, and it cannot change whether an edge exists. Sizing can
only add value in two ways -- by being conditional, which collapses
it back into the information question P827 answered, or by changing
path dependence in a barrier problem, which is real and belongs in
the payout phase rather than here.

Stating that in advance stops the sizing axis from looking valuable
for the wrong reason.
"""

from __future__ import annotations

from math import sqrt


def daily(rows, key="day", val="d"):
    """Collapse paired differences to one number per session."""
    g: dict[str, list[float]] = {}
    for r in rows:
        v = r.get(val)
        if v is not None:
            g.setdefault(str(r[key]), []).append(float(v))
    return [sum(v) / len(v) for _, v in sorted(g.items())]


def stat(xs):
    """mean, sd, t over whatever units are passed in."""
    n = len(xs)
    if n < 3:
        return 0.0, 0.0, 0.0, n
    m = sum(xs) / n
    sd = sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return m, sd, (m / (sd / sqrt(n)) if sd > 0 else 0.0), n


def paired(records, idx_a: int, idx_b: int, era: str | None = None):
    """Policy A minus policy B on the sessions where both traded.

    Sessions where either policy produced no trade are dropped rather
    than scored as zero, because "no trade" is a different action and
    scoring it here would silently blend the filter axis into the
    entry axis.
    """
    g: dict[str, list[float]] = {}
    for r in records:
        if era and r["era"] != era:
            continue
        a, b = r["axis"][idx_a], r["axis"][idx_b]
        if a is None or b is None:
            continue
        g.setdefault(r["day"], []).append(a - b)
    days = [sum(v) / len(v) for _, v in sorted(g.items())]
    m, _sd, t, n = stat(days)
    return {"mean": m, "t": t, "days": n,
            "trades": sum(len(v) for v in g.values())}


def level(records, idx: int, era: str | None = None):
    """The policy's own net R, day-clustered, not a difference."""
    g: dict[str, list[float]] = {}
    for r in records:
        if era and r["era"] != era:
            continue
        v = r["axis"][idx]
        if v is not None:
            g.setdefault(r["day"], []).append(v)
    days = [sum(v) / len(v) for _, v in sorted(g.items())]
    m, _sd, t, n = stat(days)
    return {"mean": m, "t": t, "days": n,
            "trades": sum(len(v) for v in g.values()),
            "series": days}


def bonferroni_t(family: int, alpha: float = 0.05) -> float:
    from math import erfc
    want = alpha / max(family, 1)
    lo, hi = 0.0, 12.0
    for _ in range(90):
        mid = (lo + hi) / 2.0
        if erfc(mid / sqrt(2.0)) > want:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0
