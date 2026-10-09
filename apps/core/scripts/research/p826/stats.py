"""P826 — the statistics the brief asks for, defined once.

Several of these are routinely computed in ways that quietly change
what they mean, so each definition is fixed here and used everywhere.

SHARPE AND SORTINO ARE PER TRADE, NOT ANNUALISED
------------------------------------------------
Annualising needs a trade frequency, and the whole point of this
milestone is that different universes trade at different frequencies.
Multiplying by sqrt(252) would therefore reward a universe for being
busy rather than for being good, which is exactly the confusion P825
found in the payout numbers. Both ratios are reported per trade and
the trade count is always printed beside them.

DRAWDOWN IS IN R, ON THE TRADE SEQUENCE
---------------------------------------
Not on an equity curve with position sizing, because sizing is a
separate decision and folding it in here would make the instrument
comparison depend on a risk setting nobody has chosen yet.

PERSISTENCE IS EARLY-TO-LATE, NOT AUTOCORRELATION
-------------------------------------------------
"Does this instrument keep working" is a question about two halves of
the sample, so persistence is the late-period mean given a positive
early-period mean, and stability is the share of years that are
positive. Neither is a serial correlation, which measures something
else entirely.
"""

from __future__ import annotations

from math import sqrt


def basic(v) -> dict:
    n = len(v)
    if n < 2:
        return {"n": n}
    m = sum(v) / n
    sd = sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    se = sd / sqrt(n)
    s = sorted(v)
    down = [x for x in v if x < 0]
    dsd = (sqrt(sum(x * x for x in down) / len(down)) if down else 0.0)
    wins = [x for x in v if x > 0]
    return {
        "n": n, "mean": m, "median": s[n // 2], "sd": sd, "se": se,
        "t": (m / se) if se > 0 else None,
        "total": m * n,
        "p_win": len(wins) / n,
        "p_loss": sum(1 for x in v if x < 0) / n,
        "sharpe_per_trade": (m / sd) if sd > 0 else None,
        "sortino_per_trade": (m / dsd) if dsd > 0 else None,
        "best": s[-1], "worst": s[0],
    }


def drawdown(v) -> dict:
    """Max drawdown in R over the sequence as given."""
    eq = peak = worst = 0.0
    dur = cur = 0
    for x in v:
        eq += x
        if eq > peak:
            peak = eq
            cur = 0
        else:
            cur += 1
            dur = max(dur, cur)
        worst = min(worst, eq - peak)
    return {"max_drawdown": worst, "final": eq,
            "longest_underwater_trades": dur}


def persistence(early, late) -> dict:
    """Does a positive early period predict a positive late one?"""
    e = sum(early) / len(early) if early else None
    ln = sum(late) / len(late) if late else None
    return {
        "early_mean": e, "late_mean": ln,
        "both_positive": bool(e is not None and ln is not None
                              and e > 0 and ln > 0),
        "sign_held": bool(e is not None and ln is not None
                          and (e > 0) == (ln > 0)),
        "shrinkage": (ln - e) if (e is not None and ln is not None)
        else None,
    }


def stability(by_year: dict) -> dict:
    """Share of years positive, and the worst one."""
    if not by_year:
        return {}
    vals = {k: (sum(v) / len(v)) for k, v in by_year.items() if v}
    if not vals:
        return {}
    pos = sum(1 for x in vals.values() if x > 0)
    worst = min(vals, key=lambda k: vals[k])
    return {"years": len(vals), "positive": pos,
            "share_positive": pos / len(vals),
            "worst_year": worst, "worst_mean": vals[worst],
            "by_year": vals}
