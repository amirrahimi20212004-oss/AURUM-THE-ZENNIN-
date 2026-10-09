"""P815 funded account — payout probability, which is the actual objective.

Phase 9 says to stop optimising expectancy, Sharpe and CAGR and to
optimise the probability of obtaining a payout. Those are different
objectives and this module exists because the difference is large
enough to reverse a ranking.

A payout is a **two-stage** event and both stages can kill it:

1. **The evaluation.** Reach the profit target before breaching either
   the total drawdown or the daily loss limit. A strategy with a fat
   right tail passes this more often than its expectancy suggests,
   because it only needs to get there once.
2. **The funded account.** Then trade on, without breaching, until
   enough profit has accumulated to withdraw — the firm's own gate,
   which typically means a minimum number of trading days *and* a
   minimum profit. A strategy that scrapes through the evaluation on
   one lucky week and then bleeds never reaches this.

Multiplying the two is not optional. P800 established that the
evaluation fee is only recovered at the payout, so a variant that
passes more evaluations and reaches fewer payouts is strictly worse
than one that does the opposite, and a single-stage model cannot see
that.

Every figure here is a distribution over start dates, not one path. A
trader does not choose when to begin, so a single replay is an anecdote.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


def load_firms(repo: Path) -> list[dict]:
    d = json.loads((repo / "docs" / "evidence" / "p800" / "firms.json").read_text())
    return d if isinstance(d, list) else d.get("firms", [])


def daily_sequence(rows, *, value=lambda r: r["_r"], one_per_day=True):
    """Trading days in order, each with the R totals taken that day.

    One trade per day by default, chosen alphabetically among that day's
    symbols. Alphabetical is not a good rule; it is a rule fixed before
    the data was seen, which is the only property that matters. Days on
    which the rule produced no trade at all are absent, which is itself
    part of the answer: this strategy does not trade every day.
    """
    days: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for r in rows:
        days[r["_day"]].append((r["_symbol"], value(r)))
    seq = []
    for d in sorted(days):
        got = sorted(days[d])
        seq.append((d, [v for _s, v in (got[:1] if one_per_day else got)]))
    return seq


def _phase(seq, start: int, firm: dict, risk: float, *, target_pct: float,
           dd_pct: float, daily_pct: float | None, min_days: int,
           max_days: int, trailing: bool, locks: bool):
    """Walk one barrier problem. Returns (outcome, index_reached, days)."""
    size = firm["account_size"]
    stake = size * risk
    target = size * target_pct
    dd = size * dd_pct
    cap = size * daily_pct if daily_pct else None
    balance = peak = 0.0
    floor = -dd
    traded = 0
    i = start
    while i < len(seq) and (i - start) < max_days:
        _day, rs = seq[i]
        i += 1
        if not rs:
            continue
        traded += 1
        pnl = sum(x * stake for x in rs)
        if cap is not None and pnl <= -cap:
            return "daily_loss_breach", i, traded
        balance += pnl
        if balance <= floor:
            return "drawdown_breach", i, traded
        if balance > peak:
            peak = balance
            if trailing:
                floor = peak - dd
                if locks and floor > 0.0:
                    floor = 0.0
        if balance >= target and traded >= min_days:
            return "passed", i, traded
    return "expired", i, traded


def payout_path(seq, start: int, firm: dict, risk: float,
                *, eval_days: int = 130, funded_days: int = 130) -> dict:
    """One account from evaluation through to a payout, or to failure."""
    gate = firm.get("gate") or {}
    out, idx, days1 = _phase(
        seq, start, firm, risk,
        target_pct=firm["target_pct"], dd_pct=firm["drawdown_pct"],
        daily_pct=firm.get("daily_drawdown_pct"),
        min_days=firm.get("min_trading_days", 0), max_days=eval_days,
        trailing=firm.get("trailing", False),
        locks=firm.get("trailing_locks_at_start", False))
    if out != "passed":
        return {"outcome": out, "stage": "evaluation", "paid_out": False,
                "eval_days": days1}
    # funded: the same drawdown rule, no daily target, until the payout gate
    thresh = gate.get("profit_threshold_pct", 0.01) or 0.01
    out2, _idx2, days2 = _phase(
        seq, idx, firm, risk,
        target_pct=thresh, dd_pct=firm["drawdown_pct"],
        daily_pct=firm.get("daily_drawdown_pct"),
        min_days=gate.get("min_trading_days", 10), max_days=funded_days,
        trailing=firm.get("trailing", False),
        locks=firm.get("trailing_locks_at_start", False))
    return {"outcome": out2, "stage": "funded", "paid_out": out2 == "passed",
            "eval_days": days1, "funded_days": days2}


def ladder(seq, firms, *, fractions=(0.0025, 0.005, 0.0075, 0.01),
           eval_days: int = 130, funded_days: int = 130, step: int = 10
           ) -> list[dict]:
    """Every start date, every risk fraction, every firm, both stages."""
    out = []
    span = eval_days + funded_days
    for firm in firms:
        for f in fractions:
            counts: dict[str, int] = defaultdict(int)
            paid = passed = starts = 0
            for s in range(0, max(1, len(seq) - span), step):
                r = payout_path(seq, s, firm, f, eval_days=eval_days,
                                funded_days=funded_days)
                starts += 1
                counts[f"{r['stage']}:{r['outcome']}"] += 1
                if r["stage"] == "funded":
                    passed += 1
                if r["paid_out"]:
                    paid += 1
            if not starts:
                continue
            out.append({
                "firm": firm["name"], "product": firm.get("product"),
                "risk_fraction": f, "starts": starts,
                "pass_probability": round(passed / starts, 4),
                "payout_probability": round(paid / starts, 4),
                "payout_given_pass": round(paid / passed, 4) if passed else None,
                "outcomes": dict(sorted(counts.items())),
            })
    return out


def compare(seq_a, seq_b, firms, *, risk: float = 0.005, **kw) -> list[dict]:
    """Two variants, side by side, on pass AND payout.

    The point of this function is to catch the case Phase 9 warns about:
    a change that raises expectancy and lowers payout probability. It is
    reported as a rejection rather than a trade-off.
    """
    la = {(r["firm"], r["risk_fraction"]): r
          for r in ladder(seq_a, firms, fractions=(risk,), **kw)}
    lb = {(r["firm"], r["risk_fraction"]): r
          for r in ladder(seq_b, firms, fractions=(risk,), **kw)}
    out = []
    for k in sorted(la.keys() & lb.keys()):
        a, b = la[k], lb[k]
        out.append({
            "firm": k[0], "risk_fraction": k[1],
            "pass_a": a["pass_probability"], "pass_b": b["pass_probability"],
            "payout_a": a["payout_probability"],
            "payout_b": b["payout_probability"],
            "payout_delta": round(b["payout_probability"]
                                  - a["payout_probability"], 4),
        })
    return out
