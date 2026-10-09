"""P912 Phase 5 — tail risk of H1 on repaired and unrepaired trades.

Every trade is kept (no winsorising). Per-trade and per-date (US500 and
US100 on the same day are one bet) statistics under base costs:
expected shortfall, worst losses, longest losing streaks, drawdown in R,
and the historical frequency of FTMO-style breaches at a given risk per
trade r (daily: same-day combined loss >= 3% of initial balance; maximum
loss: peak-to-trough >= 10%), computed on the realised sequence. These
are descriptive of the sample; they are not forecasts.
Also: sensitivity of stop exits to extra stop slippage.
Writes docs/evidence/p912/tail_risk.json.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p912" / "tail_risk.json"
RISKS = (0.25, 0.5, 1.0)        # % of initial balance per trade


def es(xs, q=0.05):
    xs = sorted(xs)
    k = max(1, int(q * len(xs)))
    return sum(xs[:k]) / k


def streak(xs):
    best = cur = 0
    for x in xs:
        cur = cur + 1 if x < 0 else 0
        best = max(best, cur)
    return best


def by_date(trades):
    d = {}
    for t in trades:
        d[t["date"]] = d.get(t["date"], 0.0) + t["r_base"]
    return [d[k] for k in sorted(d)]


def dd(xs):
    eq = peak = m = 0.0
    for x in xs:
        eq += x
        peak = max(peak, eq)
        m = max(m, peak - eq)
    return m


def breaches(daily, r):
    """Historical counts on the realised path, restarting after a breach."""
    day = sum(1 for x in daily if x * r <= -3.0)
    mx, eq, peak = 0, 0.0, 0.0
    for x in daily:
        eq += x * r
        peak = max(peak, eq)
        if peak - eq >= 10.0:
            mx += 1
            eq = peak = 0.0
    return {"daily_3pct_breach_days": day, "max_loss_10pct_breaches": mx,
            "worst_day_pct": min(daily) * r}


def summary(trades):
    rs = [t["r_base"] for t in trades]
    daily = by_date(trades)
    stops = [t["r_base"] for t in trades if t["reason"] == "stop"]
    return {
        "n_trades": len(rs), "n_dates": len(daily),
        "worst_trade_R": min(rs), "trades_below_-1.2R": sum(1 for x in rs if x < -1.2),
        "ES5_trade_R": es(rs), "ES1_trade_R": es(rs, 0.01),
        "worst_day_R": min(daily), "ES5_day_R": es(daily),
        "longest_losing_streak_trades": streak(rs), "longest_losing_streak_days": streak(daily),
        "max_drawdown_R_daily_path": dd(daily),
        "stop_exit_share": len(stops) / len(rs),
        "stop_exit_R_min_median": [min(stops), sorted(stops)[len(stops) // 2]] if stops else None,
        "fx_breaches_by_risk_pct": {str(r): breaches(daily, r) for r in RISKS},
    }


def main():
    rep = json.loads((ROOT / "docs/evidence/p912/repair_results.json").read_text())["hypotheses"]["H1_OPEN_DRIFT"]
    pre = json.loads((ROOT / "docs/evidence/p911/results_prehold.json").read_text())["hypotheses"]["H1_OPEN_DRIFT"]
    hold = json.loads((ROOT / "docs/evidence/p911/results_holdout.json").read_text())["hypotheses"]["H1_OPEN_DRIFT"]
    out = {
        "repaired_disc_val": summary(rep["trades_dv"]),
        "repaired_holdout": summary(rep["trades_holdout"]),
        "repaired_all": summary(rep["trades_dv"] + rep["trades_holdout"]),
        "p911_unrepaired_all": summary(pre["trades_dv"] + hold["trades"]),
    }
    # stop-slippage sensitivity: each stop exit pays an extra k x its own R? No: k bp of
    # price, converted with the trade's own bp->R factor (~0.017 R per bp, breakeven_repaired.json)
    be = json.loads((ROOT / "docs/evidence/p912/breakeven_repaired.json").read_text())
    f = be["all"]["R_per_bp_mean"]
    tr = rep["trades_dv"] + rep["trades_holdout"]
    out["extra_stop_slippage_sensitivity"] = {
        f"{k}bp": sum(t["r_base"] - (k * f if t["reason"] == "stop" else 0.0) for t in tr) / len(tr)
        for k in (0, 1, 2, 5, 10, 20)}
    OUT.write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v)[:600])


if __name__ == "__main__":
    main()
