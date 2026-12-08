"""Original Turtle Trading rules backtest (see PREREGISTRATION.md).

Usage:
  python turtle_bt.py DATA_DIR dev        -> results_dev.json
  python turtle_bt.py DATA_DIR holdout    -> results_holdout.json (run once)
  python turtle_bt.py DATA_DIR sensitivity -> results_sensitivity.json (after holdout)
"""
import json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

CLOSE = {"EQ": ["SP500.F", "NASDAQ100.F", "DOW.F", "RUSSELL2000.F"],
         "RATES": ["US2Y.F", "US5Y.F", "US10Y.F", "US30Y.F"],
         "PRECIOUS": ["GOLD.F", "SILVER.F", "PLATINUM.F", "PALLADIUM.F"],
         "COPPER": ["COPPER.F"],
         "ENERGY": ["CRUDEOIL.F", "HEATINGOIL.F", "GASOLINE.F", "NATGAS.F"],
         "FX_EUROPE": ["EURUSD.F", "GBPUSD.F", "CHFUSD.F"],
         "FX_COMMOD": ["AUDUSD.F", "NZDUSD.F", "CADUSD.F", "MXNUSD.F"],
         "FX_JPY": ["JPYUSD.F"]}
AGS = ["SOYBEANS.F", "CORN.F", "WHEAT.F", "LIVECATTLE.F", "LEANHOGS.F"]
LOOSE_OF = {"EQ": "EQ", "RATES": "RATES", "PRECIOUS": "METALS", "COPPER": "METALS",
            "ENERGY": "ENERGY", "FX_EUROPE": "FX", "FX_COMMOD": "FX", "FX_JPY": "FX",
            "AGS": "AGS"}
PRIMARY = [m for g in CLOSE.values() for m in g]
SECONDARY = PRIMARY + AGS
GROUP = {m: g for g, ms in CLOSE.items() for m in ms} | {m: "AGS" for m in AGS}
LIM_MKT, LIM_CLOSE, LIM_LOOSE, LIM_TOTAL = 4, 6, 10, 12
SYSTEMS = {1: dict(entry=20, exit=10, failsafe=55), 2: dict(entry=55, exit=20, failsafe=None)}
COSTS = {"C1": 0.03, "C2": 0.10}
WARMUP = 60
DEV_END = pd.Timestamp("2021-12-31")
HOLD_START, HOLD_END = pd.Timestamp("2022-01-03"), pd.Timestamp("2026-12-07")


def load_raw(path):
    d = pd.read_csv(path, parse_dates=["date"])
    dow = d.date.dt.dayofweek
    d["tday"] = d.date + pd.to_timedelta(np.where(dow == 5, 2, np.where(dow == 6, 1, 0)), unit="D")
    g = d.groupby("tday").agg(open=("open", "first"), high=("high", "max"),
                              low=("low", "min"), close=("close", "last"))
    g.index.name = "date"
    return g


def true_range(g):
    pc = g.close.shift()
    tr = pd.concat([g.high - g.low, (g.high - pc).abs(), (g.low - pc).abs()], axis=1).max(axis=1)
    tr.iloc[0] = g.high.iloc[0] - g.low.iloc[0]
    return tr


def adjust(g, thr):
    """Additive back-adjustment of gaps > thr*ATR20 (thr=None: no adjustment)."""
    g = g.copy()
    gap = g.open - g.close.shift()
    atr = true_range(g).rolling(20).mean().shift()
    roll = (gap.abs() > thr * atr) if thr is not None else pd.Series(False, index=g.index)
    roll = roll.fillna(False)
    rg = gap.where(roll, 0.0)
    # offset for day t = sum of roll gaps on days strictly after t
    off = rg[::-1].cumsum()[::-1].shift(-1).fillna(0.0)
    for c in ["open", "high", "low", "close"]:
        g[c] = g[c] + off
    g["roll"] = roll
    return g


def wilder_n(tr, n=20):
    v = tr.to_numpy(float)
    out = np.full(len(v), np.nan)
    if len(v) >= n:
        out[n - 1] = v[:n].mean()
        for i in range(n, len(v)):
            out[i] = (19 * out[i - 1] + v[i]) / 20
    return pd.Series(out, index=tr.index)


def indicators(g, sysp):
    ind = pd.DataFrame(index=g.index)
    ind["N"] = wilder_n(true_range(g)).shift()           # N_{t-1}
    for k in {sysp["entry"], sysp["exit"], 55, 20, 10}:
        ind[f"hi{k}"] = g.high.rolling(k).max().shift()
        ind[f"lo{k}"] = g.low.rolling(k).min().shift()
    return ind


def after_entry_extreme(o, h, l, c, d):
    """Worst price after an entry/add filled today (Amendment A1 path rule).
    Open nearer the high -> path O,H,L,C; otherwise O,L,H,C."""
    oh_first = (h - o) < (o - l)
    if d > 0:
        return l if oh_first else c
    return c if oh_first else h


class Book:
    def __init__(self, markets, data, system, cost, start, end):
        self.mk, self.data, self.sp, self.c = markets, data, SYSTEMS[system], cost
        self.system, self.start, self.end = system, start, end

    def run(self):
        sp = self.sp
        cal = sorted(set().union(*[self.data[m].index for m in self.mk]))
        cal = pd.DatetimeIndex(cal)
        trade_from = max(self.start, cal[WARMUP])
        ind = {m: indicators(self.data[m], sp) for m in self.mk}
        pos = {m: None for m in self.mk}
        hyp = {m: None for m in self.mk}          # S1 hypothetical breakout tracker
        last_win = {m: False for m in self.mk}
        eq, curve, trades = 1.0, [], []
        pnl_mkt = {m: 0.0 for m in self.mk}

        def units(direction, pred):
            return sum(len(p["u"]) for mm, p in pos.items() if p and p["d"] == direction and pred(mm))

        def can_add(m, d):
            return (units(d, lambda x: x == m) < LIM_MKT
                    and units(d, lambda x: GROUP[x] == GROUP[m]) < LIM_CLOSE
                    and units(d, lambda x: LOOSE_OF[GROUP[x]] == LOOSE_OF[GROUP[m]]) < LIM_LOOSE
                    and units(d, lambda x: True) < LIM_TOTAL)

        for t in cal:
            if t > self.end:
                break
            active = trade_from <= t
            eq_prev, day_pnl = eq, 0.0
            for m in self.mk:
                g = self.data[m]
                if t not in g.index:
                    continue
                b, x = g.loc[t], ind[m].loc[t]
                N = x["N"]
                if np.isnan(N) or np.isnan(x[f"hi{55}"]):
                    continue
                o, h, l, cl = b.open, b.high, b.low, b.close
                up = h > x[f"hi{sp['entry']}"]
                dn = l < x[f"lo{sp['entry']}"]
                outside = up and dn

                # ---- S1 hypothetical tracker (always runs; drives skip rule) ----
                if self.system == 1:
                    hp = hyp[m]
                    if hp:
                        d = hp["d"]
                        ex = x["lo10"] if d > 0 else x["hi10"]
                        stopped = (l <= hp["stop"]) if d > 0 else (h >= hp["stop"])
                        exited = (l <= ex) if d > 0 else (h >= ex)
                        if stopped or exited:
                            last_win[m] = not stopped
                            hyp[m] = None
                    if hyp[m] is None and (up or dn) and not outside:
                        d = 1 if up else -1
                        lvl = x["hi20"] if d > 0 else x["lo20"]
                        f = max(o, lvl) if d > 0 else min(o, lvl)
                        skip_state = last_win[m]
                        hyp[m] = dict(d=d, stop=f - 2 * N * d)
                        ext = after_entry_extreme(o, h, l, cl, d)
                        if (ext <= hyp[m]["stop"]) if d > 0 else (ext >= hyp[m]["stop"]):
                            last_win[m] = False
                            hyp[m] = None
                    else:
                        skip_state = last_win[m]
                if not active:
                    continue

                p = pos[m]
                # ---- 1. existing position: roll cost, MTM to fills, stop / exit ----
                if p:
                    d = p["d"]
                    if b.roll:
                        cst = sum(2 * self.c * N * u["s"] for u in p["u"])
                        day_pnl -= cst; p["pnl"] -= cst
                    ex = x[f"lo{sp['exit']}"] if d > 0 else x[f"hi{sp['exit']}"]
                    hits = [lv for lv, hit in ((p["stop"], (l <= p["stop"]) if d > 0 else (h >= p["stop"])),
                                               (ex, (l <= ex) if d > 0 else (h >= ex))) if hit]
                    if hits:
                        # Amendment A2: the level nearer the open is reached first
                        lv = max(hits) if d > 0 else min(hits)
                        f = min(o, lv) if d > 0 else max(o, lv)
                        day_pnl += self._close(p, f, N, m, pnl_mkt, trades, t)
                        pos[m] = p = None
                # ---- 2. entry ----
                new_today = False
                if p is None and (up or dn) and not outside:
                    d = 1 if up else -1
                    if self.system == 1 and skip_state:
                        lvl = x["hi55"] if d > 0 else x["lo55"]
                        trig = (h > lvl) if d > 0 else (l < lvl)
                    else:
                        lvl = x[f"hi{sp['entry']}"] if d > 0 else x[f"lo{sp['entry']}"]
                        trig = True
                    if trig and N > 0 and can_add(m, d):
                        f = max(o, lvl) if d > 0 else min(o, lvl)
                        size = 0.01 * eq_prev / N
                        cst = self.c * N * size
                        p = pos[m] = dict(d=d, N0=N, u=[dict(f=f, s=size, mark=f)], stop=f - 2 * N * d,
                                          last=f, pnl=-cst, opened=t)
                        day_pnl -= cst
                        new_today = True
                # ---- 3. pyramiding ----
                added = False
                if p:
                    d = p["d"]
                    while len(p["u"]) < 4 and can_add(m, d):
                        lvl = p["last"] + 0.5 * p["N0"] * d
                        if not ((h >= lvl) if d > 0 else (l <= lvl)):
                            break
                        f = lvl if (new_today or added) else (max(o, lvl) if d > 0 else min(o, lvl))
                        size = 0.01 * eq_prev / N
                        cst = self.c * N * size
                        p["u"].append(dict(f=f, s=size, mark=f)); p["last"] = f
                        p["stop"] = f - 2 * N * d; p["pnl"] -= cst; day_pnl -= cst
                        added = True
                    # ---- 3b. same-day stop for new / added units ----
                    ext = after_entry_extreme(o, h, l, cl, d)
                    if (new_today or added) and ((ext <= p["stop"]) if d > 0 else (ext >= p["stop"])):
                        day_pnl += self._close(p, p["stop"], N, m, pnl_mkt, trades, t)
                        pos[m] = p = None
                # ---- MTM at close ----
                if p:
                    for u in p["u"]:
                        v = p["d"] * u["s"] * (cl - u["mark"]); u["mark"] = cl
                        day_pnl += v; p["pnl"] += v
                        pnl_mkt[m] += v
            if active:
                # entry/roll costs go to market P&L via trade records; keep equity exact
                eq = eq_prev + day_pnl
                curve.append((t, eq))
        # close open positions at the last mark (no cost) for trade statistics only
        for m, p in pos.items():
            if p:
                trades.append(dict(m=m, d=p["d"], pnl=p["pnl"], open=True, units=len(p["u"]), opened=str(p["opened"].date())))
        return pd.Series(dict(curve)), trades

    def _close(self, p, f, N, m, pnl_mkt, trades, t):
        v = 0.0
        for u in p["u"]:
            v += p["d"] * u["s"] * (f - u["mark"]) - self.c * N * u["s"]
        pnl_mkt[m] += sum(p["d"] * u["s"] * (f - u["mark"]) for u in p["u"])
        p["pnl"] += v
        trades.append(dict(m=m, d=p["d"], pnl=p["pnl"], units=len(p["u"]),
                           opened=str(p["opened"].date()), closed=str(t.date())))
        return v


def stats(curve, trades):
    r = curve.pct_change().fillna(curve.iloc[0] - 1.0)
    yrs = (curve.index[-1] - curve.index[0]).days / 365.25
    mo = (1 + r).groupby(curve.index.to_period("M")).prod() - 1
    tt = mo.mean() / (mo.std(ddof=1) / math.sqrt(len(mo))) if mo.std() > 0 else 0.0
    from scipy import stats as ss
    p1 = float(1 - ss.t.cdf(tt, len(mo) - 1))
    dd = (curve / curve.cummax() - 1).min()
    closed = [x for x in trades if not x.get("open")]
    yr = (1 + r).groupby(curve.index.year).prod() - 1
    return dict(final=float(curve.iloc[-1]), cagr=float(curve.iloc[-1] ** (1 / yrs) - 1),
                vol=float(r.std() * math.sqrt(252)),
                sharpe=float(r.mean() / r.std() * math.sqrt(252)) if r.std() > 0 else 0.0,
                maxdd=float(dd), months=int(len(mo)), t_month=float(tt), p_one_sided=p1,
                trades=len(closed), win_rate=float(np.mean([x["pnl"] > 0 for x in closed])) if closed else None,
                per_year={int(k): float(v) for k, v in yr.items()})


def build(data_dir, markets, thr=0.25):
    return {m: adjust(load_raw(Path(data_dir) / f"{m}.csv"), thr) for m in markets}


def run(data, markets, system, cost, start, end):
    curve, trades = Book(markets, data, system, cost, start, end).run()
    s = stats(curve, trades)
    sec = {}
    for x in trades:
        sec[GROUP[x["m"]]] = sec.get(GROUP[x["m"]], 0.0) + x["pnl"]
    s["pnl_by_group_eq_units"] = sec
    return s, curve


def stage(data_dir, which):
    out = {}
    first = pd.Timestamp("1900-01-01")
    if which in ("dev", "holdout"):
        data = build(data_dir, PRIMARY)
        start, end = (first, DEV_END) if which == "dev" else (HOLD_START, HOLD_END)
        curves = {}
        for sy in (1, 2):
            for cn, c in COSTS.items():
                s, cv = run(data, PRIMARY, sy, c, start, end)
                out[f"S{sy}_{cn}"] = s; curves[(sy, cn)] = cv
        for cn in COSTS:
            r = pd.concat([curves[(1, cn)].pct_change(), curves[(2, cn)].pct_change()], axis=1).mean(axis=1).fillna(0)
            out[f"COMBINED_{cn}"] = stats((1 + r).cumprod(), [])
        pd.DataFrame({f"S{k[0]}_{k[1]}": v for k, v in curves.items()}).to_csv(f"curve_{which}.csv")
    elif which == "sensitivity":
        for label, mk, thr in (("secondary_thr0.25", SECONDARY, 0.25), ("primary_thr0.5", PRIMARY, 0.5),
                               ("primary_noadj", PRIMARY, None)):
            data = build(data_dir, mk, thr)
            for per, (a, b) in (("dev", (first, DEV_END)), ("holdout", (HOLD_START, HOLD_END)),
                                ("full", (first, HOLD_END))):
                for sy in (1, 2):
                    out[f"{label}_{per}_S{sy}_C1"] = run(data, mk, sy, COSTS["C1"], a, b)[0]
        data = build(data_dir, PRIMARY)
        for sy in (1, 2):
            for cn, c in COSTS.items():
                s, cv = run(data, PRIMARY, sy, c, first, HOLD_END)
                out[f"primary_full_S{sy}_{cn}"] = s
                cv.to_csv(f"curve_full_S{sy}_{cn}.csv")
    Path(f"results_{which}.json").write_text(json.dumps(out, indent=1, default=str))
    return out


if __name__ == "__main__":
    res = stage(sys.argv[1], sys.argv[2])
    for k, v in res.items():
        print(f"{k:32s} CAGR {v['cagr']:+.3f} Sh {v['sharpe']:+.2f} DD {v['maxdd']:+.3f} "
              f"t {v['t_month']:+.2f} p {v['p_one_sided']:.3f} trades {v['trades']}")
