"""P813 survival — what, at entry, predicts that a trade lasts the day?

P812 established that the time exit is the strategy's engine: it pays
+0.550 R per trade taken against the ten-times target's +0.257, and it
is the only channel that does not decay out of sample. So the operative
question is no longer "which trades win" but **"which trades survive"** -
because a trade that reaches 16:00 is a winner about ninety-five percent
of the time, and one that does not is a one-R loss.

That reframing makes the target variable binary and observable:
`_exit == "close"`. It can be predicted, scored and validated like any
other classification, and unlike expectancy it is not dominated by a
handful of ten-R outliers, so far less data is needed to see it.

Three things are measured here:

* **the survival rate by state**, feature by feature, which says what
  the world looked like on days trades lasted;
* **the value of survival by state**, because surviving is only worth
  having if the close pays - and a state that raises survival while
  lowering what survivors earn is worth nothing;
* **the separation between the two winning channels**, since the ten-R
  and time-exit winners were shown in P812 to live at opposite ends of
  stop width. If a pre-trade rule can choose between them, it is here.
"""

from __future__ import annotations

import math
from collections import defaultdict


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


def net(r, bps):
    return r["_r"] - bps * (r["_entry"] / r["_risk"]) / 1e4


def _jitter(row) -> float:
    return (hash((row["_symbol"], row["_day"], "p813")) & 0xFFFFFFFF) / 0xFFFFFFFF


def bands(rows, feature, k=5):
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        if _finite(r.get(feature)):
            groups[r["_symbol"]].append(r)
    out: dict[int, int] = {}
    for g in groups.values():
        if len(g) < k:
            continue
        g.sort(key=lambda r: (r[feature], _jitter(r)))
        n = len(g)
        for rank, r in enumerate(g):
            out[id(r)] = min(k - 1, rank * k // n)
    return out


def survival_ladder(rows, feature, *, k=5, cost_bps=3.0) -> dict:
    """Survival rate, survivor value, and their product, by band."""
    b = bands(rows, feature, k)
    slots: list[list] = [[] for _ in range(k)]
    for r in rows:
        if id(r) in b:
            slots[b[id(r)]].append(r)
    table = []
    for i, got in enumerate(slots):
        if len(got) < 100:
            continue
        closes = [r for r in got if r["_exit"] == "close"]
        targets = [r for r in got if r["_exit"] == "target"]
        rate = len(closes) / len(got)
        val = sum(r["_r"] for r in closes) / len(closes) if closes else float("nan")
        table.append({
            "band": i,
            "n": len(got),
            "survival_rate": round(rate, 4),
            "survivor_mean_r": round(val, 4) if closes else None,
            "survival_contribution": round(rate * val, 5) if closes else None,
            "target_rate": round(len(targets) / len(got), 5),
            "target_contribution": round(10.0 * len(targets) / len(got), 5),
            "stop_contribution": round(
                -sum(1 for r in got if r["_exit"] == "stop") / len(got), 5),
            "expectancy": round(sum(net(r, cost_bps) for r in got) / len(got), 5),
            "median_stop_pct": round(
                sorted(r["stop_pct"] for r in got)[len(got) // 2], 4),
        })
    if len(table) < 3:
        return {"feature": feature, "usable": False}
    lo, hi = table[0], table[-1]
    return {
        "feature": feature,
        "usable": True,
        "table": table,
        "survival_low": lo["survival_rate"],
        "survival_high": hi["survival_rate"],
        "survival_spread": round(hi["survival_rate"] - lo["survival_rate"], 4),
        "survivor_value_low": lo["survivor_mean_r"],
        "survivor_value_high": hi["survivor_mean_r"],
        "target_rate_low": lo["target_rate"],
        "target_rate_high": hi["target_rate"],
        # the channel trade: does raising survival cost target hits?
        "channel_trade": round(
            (hi["survival_rate"] - lo["survival_rate"])
            * (10.0 if hi["target_rate"] < lo["target_rate"] else 1.0), 5),
    }


def survey(rows, names, *, k=5, cost_bps=3.0) -> list[dict]:
    """Every feature ranked by how much it moves the survival rate."""
    out = []
    for f in names:
        s = survival_ladder(rows, f, k=k, cost_bps=cost_bps)
        if s.get("usable"):
            out.append(s)
    out.sort(key=lambda s: -abs(s["survival_spread"]))
    return out


def channel_separation(rows, feature, *, k=5) -> dict:
    """Can this feature choose between the two ways of winning?

    A feature separates the channels if its bands trade one against the
    other: more ten-R hits at one end, more surviving-to-close at the
    other. The statistic is the correlation across bands between the
    target rate and the survival rate - strongly negative means the
    feature is a dial between the two, near zero means it moves them
    together or not at all.
    """
    s = survival_ladder(rows, feature, k=k)
    if not s.get("usable"):
        return {"feature": feature, "usable": False}
    t = [b["target_rate"] for b in s["table"]]
    v = [b["survival_rate"] for b in s["table"]]
    n = len(t)
    mt, mv = sum(t) / n, sum(v) / n
    num = sum((a - mt) * (b - mv) for a, b in zip(t, v, strict=True))
    dt = math.sqrt(sum((a - mt) ** 2 for a in t))
    dv = math.sqrt(sum((b - mv) ** 2 for b in v))
    corr = num / (dt * dv) if dt and dv else float("nan")
    return {
        "feature": feature,
        "usable": True,
        "correlation_target_vs_survival": round(corr, 4) if math.isfinite(corr) else None,
        "target_rate_spread": round(t[-1] - t[0], 5),
        "survival_rate_spread": round(v[-1] - v[0], 5),
        "separates": bool(math.isfinite(corr) and corr < -0.6),
    }


def worst_states(rows, names, *, k=5, cost_bps=3.0, top=12) -> list[dict]:
    """Where the losses live: bands whose expectancy is worst, with size."""
    out = []
    for f in names:
        b = bands(rows, f, k)
        slots: list[list] = [[] for _ in range(k)]
        for r in rows:
            if id(r) in b:
                slots[b[id(r)]].append(r)
        for i, got in enumerate(slots):
            if len(got) < 300:
                continue
            vals = [net(r, cost_bps) for r in got]
            m = sum(vals) / len(vals)
            sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
            se = sd / math.sqrt(len(vals))
            out.append({
                "feature": f, "band": i, "n": len(got),
                "expectancy": round(m, 5),
                "t": round(m / se, 3) if se else None,
                "stop_rate": round(
                    sum(1 for r in got if r["_exit"] == "stop") / len(got), 4),
                "survival_rate": round(
                    sum(1 for r in got if r["_exit"] == "close") / len(got), 4),
            })
    out.sort(key=lambda d: d["expectancy"])
    return out[:top]


def streaks(rows) -> dict:
    """The loss-clustering question, answered on the real trade order.

    Trades are ordered by date and, within a date, by symbol, which is
    the order an account would actually have experienced them. A run is
    a maximal stretch of consecutive losses.
    """
    seq = sorted(rows, key=lambda r: (r["_day"], r["_symbol"]))
    runs, cur = [], 0
    wins, wcur = [], 0
    for r in seq:
        if r["_r"] <= 0:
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
    return {
        "trades": len(seq),
        "loss_runs": len(runs),
        "longest_loss_run": runs[-1] if runs else 0,
        "loss_run_p50": runs[len(runs) // 2] if runs else 0,
        "loss_run_p95": runs[int(0.95 * len(runs))] if runs else 0,
        "loss_run_p99": runs[int(0.99 * len(runs))] if runs else 0,
        "longest_win_run": wins[-1] if wins else 0,
        "win_run_p95": wins[int(0.95 * len(wins))] if wins else 0,
        "mean_loss_run": round(sum(runs) / len(runs), 3) if runs else 0,
    }
