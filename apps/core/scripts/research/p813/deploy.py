"""P813 deployment — friction tolerance, and whether an account survives.

Two questions that P810 through P812 kept deferring, asked properly.

**Friction tolerance.** Net R at cost c is gross minus c times a burden
fixed by the trade's own stop, so a filter's breakeven friction is an
exact quantity rather than a simulation. Every filter is ranked by how
much it raises that number, because deployability is the binding
constraint and nothing else about a filter matters if it does not move
this.

**Account survival.** A prop evaluation is not a question about
expectancy; it is a question about the order trades arrive in. An edge
of +0.06 R per trade with a sixty-four-trade losing run fails a
three-percent trailing drawdown regardless of its mean. So the account
is replayed over the **real historical sequence** rather than over
independent draws: same days, same order, same clustering. P800's
simulator sampled i.i.d. trades, which is the right model for a question
about sizing rules and the wrong one for a question about streaks.

The firm rule sets are P800's, unchanged and with its own grading of how
well each was verified. Nothing here re-derives a rule or invents a
threshold.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
FIRMS = REPO / "docs" / "evidence" / "p800" / "firms.json"


def load_firms() -> list[dict]:
    d = json.loads(FIRMS.read_text())
    return d["firms"]


def net(r, bps):
    return r["_r"] - bps * (r["_entry"] / r["_risk"]) / 1e4


def breakeven_bps(rows) -> float | None:
    """Friction as a fraction of notional, which is what a CFD account pays."""
    if not rows:
        return None
    g = sum(r["_r"] for r in rows) / len(rows)
    b = sum((r["_entry"] / r["_risk"]) / 1e4 for r in rows) / len(rows)
    return round(g / b, 3) if b > 0 else None


def breakeven_cents(rows) -> float | None:
    """Friction as cents per share round trip, which is what an equity
    account pays - and the two are not interchangeable.

    A basis point is a fraction of the share price, so the same penny of
    spread is 0.25 bps on a four-hundred-dollar SPY share and 4.7 bps on
    a twenty-dollar SOXL share. Ranking filters in basis points therefore
    flatters cheap instruments by a factor of twenty, and the leveraged
    ETFs that top the basis-point table are the cheapest shares in the
    universe. Both units are carried everywhere for that reason, and
    where they disagree the per-share figure is the one an equity trader
    actually faces.
    """
    if not rows:
        return None
    g = sum(r["_r"] for r in rows) / len(rows)
    b = sum(1.0 / r["_risk"] for r in rows) / len(rows)
    return round(100.0 * g / b, 3) if b > 0 else None


def rank_filters(rows, filters, *, cost_bps=3.0) -> list[dict]:
    """Every filter, ranked by the friction it buys."""
    base_be = breakeven_bps(rows)
    base_bec = breakeven_cents(rows)
    base_net = sum(net(r, cost_bps) for r in rows) / len(rows)
    out = []
    for name, keep in filters.items():
        sel = [r for r in rows if keep(r)]
        if len(sel) < 200:
            out.append({"filter": name, "n": len(sel), "usable": False})
            continue
        be = breakeven_bps(sel)
        bec = breakeven_cents(sel)
        vals = [net(r, cost_bps) for r in sel]
        m = sum(vals) / len(vals)
        sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
        se = sd / math.sqrt(len(vals))
        out.append({
            "filter": name,
            "usable": True,
            "n": len(sel),
            "selectivity": round(len(sel) / len(rows), 4),
            "breakeven_bps": be,
            "breakeven_cents": bec,
            "breakeven_gain": round(be - base_be, 3) if be and base_be else None,
            "breakeven_cents_gain": (
                round(bec - base_bec, 3) if bec and base_bec else None),
            "breakeven_ratio": round(be / base_be, 3) if be and base_be else None,
            "median_price": round(
                sorted(r["_entry"] for r in sel)[len(sel) // 2], 2),
            "net_at_1_cent": round(
                sum(r["_r"] - 0.01 / r["_risk"] for r in sel) / len(sel), 5),
            "net_at_realistic_cost": round(
                sum(r["_r"] - 0.021 / r["_risk"] for r in sel) / len(sel), 5),
            "net_at_cost": round(m, 5),
            "t": round(m / se, 3) if se else None,
            "lift": round(m - base_net, 5),
            "deployable_at_3bps": bool(be is not None and be >= 3.0),
            # P804's own realistic rung: a penny of spread plus a penny
            # of stop slippage, which is 2.1 cents round trip.
            "deployable_at_realistic_cost": bool(bec is not None and bec >= 2.1),
        })
    out.sort(key=lambda d: -(d.get("breakeven_bps") or -99))
    return {"baseline_breakeven_bps": base_be,
            "baseline_breakeven_cents": base_bec,
            "baseline_net": round(base_net, 5),
            "cost_bps": cost_bps, "filters": out}


# ------------------------------------------------------------- accounts

def daily_sequence(rows, *, cost_bps=3.0, one_per_day=True):
    """The real order of trading days, with each day's R total.

    A prop account cannot hold fifteen simultaneous positions sized at
    one percent each, so by default one trade per day is taken - the
    first alphabetically among that day's symbols, which is a rule fixed
    in advance rather than a choice of the best one.
    """
    days: dict[str, list] = defaultdict(list)
    for r in rows:
        days[r["_day"]].append(r)
    seq = []
    for d in sorted(days):
        got = sorted(days[d], key=lambda r: r["_symbol"])
        picked = got[:1] if one_per_day else got
        seq.append((d, [net(r, cost_bps) for r in picked]))
    return seq


def replay(seq, firm, *, risk_fraction=0.005, max_days=None) -> dict:
    """One account, walked through the real sequence under one firm's rules.

    Sizing is a constant fraction of the *starting* balance, which is
    what P800 modelled and what a trader following the published rule
    would do. The account fails on the first breach of either limit and
    passes on reaching the target; running out of days is neither.
    """
    size = firm["account_size"]
    risk = size * risk_fraction
    target = size * firm["target_pct"]
    dd = size * firm["drawdown_pct"]
    daily_cap = (size * firm["daily_drawdown_pct"]
                 if firm.get("daily_drawdown_pct") else None)
    trailing = firm.get("trailing", False)
    balance = 0.0          # profit relative to the start
    peak = 0.0
    floor = -dd
    days_traded = 0
    worst_day = 0.0
    worst_dd = 0.0
    for i, (_day, rs) in enumerate(seq):
        if max_days and i >= max_days:
            break
        day_pnl = sum(x * risk for x in rs)
        if not rs:
            continue
        days_traded += 1
        worst_day = min(worst_day, day_pnl)
        if daily_cap is not None and day_pnl <= -daily_cap:
            return {"outcome": "daily_loss_breach", "day_index": i,
                    "days_traded": days_traded, "balance": round(balance, 2),
                    "worst_day": round(worst_day, 2),
                    "worst_drawdown": round(worst_dd, 2)}
        balance += day_pnl
        worst_dd = min(worst_dd, balance - peak)
        if balance <= floor:
            return {"outcome": "drawdown_breach", "day_index": i,
                    "days_traded": days_traded, "balance": round(balance, 2),
                    "worst_day": round(worst_day, 2),
                    "worst_drawdown": round(worst_dd, 2)}
        if balance > peak:
            peak = balance
            if trailing:
                floor = peak - dd
                if firm.get("trailing_locks_at_start") and floor > 0.0:
                    floor = 0.0
        if balance >= target and days_traded >= firm.get("min_trading_days", 0):
            return {"outcome": "passed", "day_index": i,
                    "days_traded": days_traded, "balance": round(balance, 2),
                    "worst_day": round(worst_day, 2),
                    "worst_drawdown": round(worst_dd, 2)}
    return {"outcome": "expired", "days_traded": days_traded,
            "balance": round(balance, 2), "worst_day": round(worst_day, 2),
            "worst_drawdown": round(worst_dd, 2)}


def rolling_starts(seq, firm, *, risk_fraction=0.005, window=130, step=5) -> dict:
    """Every possible start date, so the answer is not one lucky path.

    A prop evaluation does not begin on a date of the trader's choosing,
    so the honest measure is the share of start dates that survive, not
    the outcome of one. The window is roughly six months of sessions.
    """
    outcomes = defaultdict(int)
    worst_dds, worst_days = [], []
    starts = range(0, max(1, len(seq) - window), step)
    for s in starts:
        r = replay(seq[s:s + window], firm, risk_fraction=risk_fraction)
        outcomes[r["outcome"]] += 1
        worst_dds.append(r["worst_drawdown"])
        worst_days.append(r["worst_day"])
    n = sum(outcomes.values()) or 1
    worst_dds.sort()
    worst_days.sort()
    return {
        "firm": f"{firm['name']} {firm['product']}",
        "grade": firm.get("grade"),
        "risk_fraction": risk_fraction,
        "window_sessions": window,
        "starts": n,
        "passed": outcomes["passed"],
        "pass_rate": round(outcomes["passed"] / n, 4),
        "drawdown_breach": outcomes["drawdown_breach"],
        "daily_loss_breach": outcomes["daily_loss_breach"],
        "expired": outcomes["expired"],
        "failure_rate": round(
            (outcomes["drawdown_breach"] + outcomes["daily_loss_breach"]) / n, 4),
        "median_worst_drawdown": worst_dds[len(worst_dds) // 2],
        "p05_worst_drawdown": worst_dds[int(0.05 * len(worst_dds))],
        "median_worst_day": worst_days[len(worst_days) // 2],
    }


def streak_profile(seq) -> dict:
    """Consecutive losing and winning *days*, which is what a limit sees."""
    pnl = [sum(rs) for _d, rs in seq if rs]
    runs, cur = [], 0
    wins, wcur = [], 0
    for x in pnl:
        if x <= 0:
            cur += 1
            if wcur:
                wins.append(wcur)
                wcur = 0
        else:
            wcur += 1
            if cur:
                runs.append(cur)
                cur = 0
    if cur:
        runs.append(cur)
    if wcur:
        wins.append(wcur)
    runs.sort()
    wins.sort()
    # deepest peak-to-trough of the cumulative day series, in R
    run_sum = peak = worst = 0.0
    for x in pnl:
        run_sum += x
        peak = max(peak, run_sum)
        worst = min(worst, run_sum - peak)
    return {
        "days": len(pnl),
        "losing_days": sum(1 for x in pnl if x <= 0),
        "longest_losing_day_run": runs[-1] if runs else 0,
        "losing_run_p95": runs[int(0.95 * len(runs))] if runs else 0,
        "longest_winning_day_run": wins[-1] if wins else 0,
        "max_drawdown_r": round(worst, 3),
        "total_r": round(sum(pnl), 2),
        "mean_r_per_day": round(sum(pnl) / len(pnl), 5) if pnl else None,
    }
