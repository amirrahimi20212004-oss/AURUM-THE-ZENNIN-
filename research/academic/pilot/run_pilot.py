"""Academic pilot — single frozen run of every implemented hypothesis (see PILOT_PREREG.md). Writes pilot_results.json.

Run once after the freeze commit:  OMP_NUM_THREADS=1 python run_pilot.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import repro as R

HERE = Path(__file__).resolve().parent
MR = R.MR


def one_sided(p_gt0):
    return float(min(1.0, max(p_gt0, 1 / R.B)))


def bp(x):
    return MR.boot_mean(np.asarray(x, float) * 1e4, R.B)


def monthly_costs(pos, price, roll_month):
    """Return-unit costs: half a round trip per unit change in position, one round trip per unit held over a roll."""
    half = R.COST_PTS["base"] / 2 / price
    return (pos.diff().abs().fillna(pos.abs()) * half + roll_month * pos.abs() * 2 * half).fillna(0)


def month_px(D):
    return D.c1600.groupby(D.index.to_period("M")).last()


def sharpe(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std(ddof=1) * math.sqrt(12)) if x.std(ddof=1) > 0 else float("nan")


def max_dd(x):
    eq = np.cumsum(x)
    return float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())


def es(x, q):
    x = np.sort(np.asarray(x, float))
    k = max(1, int(math.ceil(q * len(x))))
    return float(x[:k].mean())


def monthly_block(n, b=R.B, seed=7):
    return MR.stationary_bootstrap_idx(n, 3, np.random.default_rng(seed), b)


def main(grid=None, out_path=HERE / "pilot_results.json", calendar=None, h23_split=pd.Timestamp("2020-01-01")):
    P = R.Prices(grid if grid is not None else R.OD.build())
    D = R.daily_frame(P)
    cal = calendar or R.calendar()
    res, prim = {}, {}
    ann_all = sorted(set(cal["FOMC"]) | set(cal["NFP"]) | set(cal["CPI"]))

    # H02a ---------------------------------------------------------------- intraday momentum (Baltussen)
    t = R.h02a_rest_of_day(D)
    last30 = np.log(t.c1600 / t.c1531)
    st = R.trade_stats(t)
    beta = np.polyfit(t.signal, last30, 1)[0]
    res["H02a"] = dict(trades=st, slope_last30_on_signal=float(beta),
                       hit_rate_gross=float((t.gross_pts > 0).mean()),
                       by_condition=R.by_condition(np.sign(t.signal) * last30, D),
                       sensitivity_entry_1530=R.trade_stats(t.assign(gross_pts=np.sign(t.signal) * (t.c1600 - t.c1530), entry_px=t.c1530)))
    prim["H02a"] = one_sided(st["gross_pts"]["p_gt0"])

    # H04 / H05 ------------------------------------------------------------ time-series momentum (monthly)
    m = R.h04_h05_trend(D)
    px = month_px(D).reindex(m.index)
    roll = pd.Series([1.0 if p.month in (3, 6, 9, 12) else 0.0 for p in m.index], index=m.index)
    for h in ("h04", "h05"):
        pos = m[f"pos_{h}"]
        ok = pos.notna()
        gross = m[h][ok]
        net = gross - monthly_costs(pos[ok], px[ok], roll[ok])
        bh = m.ret[ok]
        res[h.upper()] = dict(months=int(ok.sum()), first=str(gross.index.min()), last=str(gross.index.max()),
                              gross_bp=bp(gross), net_bp=bp(net), sharpe_net=sharpe(net), sharpe_buy_hold=sharpe(bh),
                              hit_rate=float((net > 0).mean()), max_dd_ret=max_dd(net), corr_with_buy_hold=float(np.corrcoef(net, bh)[0, 1]),
                              share_long=float((pos[ok] > 0).mean()))
        prim[h.upper()] = one_sided(res[h.upper()]["net_bp"]["p_gt0"])

    # H08a / H08b ---------------------------------------------------------- pre-announcement drift (Lucca & Moench)
    for key, dates, (hh, mm), alt in (("H08a", cal["FOMC"], (13, 45), (13, 30)), ("H08b", cal["NFP"] + cal["CPI"], (8, 15), None)):
        d = R.h08_pre_announcement(D, dates, hh, mm)
        diff = R.boot_diff(d.ret.values * 1e4, d.event.values)
        ev = d[d.event]
        res[key] = dict(window=f"{hh:02d}:{mm:02d} previous session -> {hh:02d}:{mm:02d} release day",
                        event_minus_other_bp=diff, event_mean_bp=bp(ev.ret), other_mean_bp=bp(d.ret[~d.event]),
                        trades_event_only=R.trade_stats(ev), by_year_event_bp={int(y): round(float(v) * 1e4, 2) for y, v in ev.ret.groupby(ev.index.year).mean().items()},
                        by_condition_event=R.by_condition(ev.ret, D))
        if alt:
            dd = R.h08_pre_announcement(D, dates, *alt)
            res[key]["sensitivity_1330"] = R.boot_diff(dd.ret.values * 1e4, dd.event.values)
        if key == "H08a":
            res[key]["published_bp"] = 49.0
            prim[key] = one_sided(diff["p_gt0"])
        else:
            res[key]["two_sided_p"] = float(min(1, 2 * min(diff["p_gt0"], diff["p_lt0"])))

    # H09 ------------------------------------------------------------------ announcement-day premium (Savor & Wilson)
    d = R.h09_announcement_day(D, ann_all)
    diff = R.boot_diff(d.ret.values * 1e4, d.event.values)
    res["H09"] = dict(event_minus_other_bp=diff, trades_event_only=R.trade_stats(d[d.event]),
                      by_kind={k: R.boot_diff(d.ret.values * 1e4, d.index.isin(pd.DatetimeIndex(v))) for k, v in cal.items()},
                      by_condition_event=R.by_condition(d.ret[d.event], D))
    prim["H09"] = one_sided(diff["p_gt0"])

    # H15a / H15b ---------------------------------------------------------- night vs day (Cliff, Cooper & Gulen)
    d = R.h15_night_day(D)
    nd = (d.night - d.day_r).values
    res["H15a"] = dict(night_bp=bp(d.night), day_bp=bp(d.day_r), night_minus_day_bp=bp(nd),
                       trades_long_night=R.trade_stats(d), by_condition_night=R.by_condition(d.night, D),
                       by_year_night_minus_day_bp={int(y): round(float(v) * 1e4, 2) for y, v in (d.night - d.day_r).groupby(d.index.year).mean().items()})
    prim["H15a"] = one_sided(res["H15a"]["night_minus_day_bp"]["p_gt0"])
    fh = d.first_hour
    res["H15b"] = dict(first_hour_bp=bp(fh), short_first_hour=R.trade_stats(d.assign(gross_pts=-(d.c1030 - d.o0930), entry_px=d.o0930)),
                       by_condition=R.by_condition(fh, D))
    prim["H15b"] = one_sided(bp(-fh)["p_gt0"])

    # H16a / H16b ---------------------------------------------------------- European-open drift (Boyarchenko et al.)
    d = R.h16_european_open(D)
    st = R.trade_stats(d)
    res["H16a"] = dict(hour_bp=bp(d.ret), published_bp=1.48, trades=st, by_condition=R.by_condition(d.ret, D),
                       by_year_bp={int(y): round(float(v) * 1e4, 3) for y, v in d.ret.groupby(d.index.year).mean().items()},
                       overlap_with_paper_sample="2017-2020 inside the paper's 1998-2020 sample; 2021 after it")
    prim["H16a"] = one_sided(res["H16a"]["hour_bp"]["p_gt0"])
    diff = R.boot_diff(d.ret.values * 1e4, d.selloff.values)
    res["H16b"] = dict(selloff_minus_other_bp=diff, trades_after_selloff=R.trade_stats(d[d.selloff]))
    prim["H16b"] = one_sided(diff["p_gt0"])

    # H20 ------------------------------------------------------------------ volatility-managed exposure (Moreira & Muir)
    m = R.h20_vol_managed(D)
    px = month_px(D).reindex(m.index)
    roll = pd.Series([1.0 if p.month in (3, 6, 9, 12) else 0.0 for p in m.index], index=m.index)
    bh_net = m.ret - monthly_costs(pd.Series(1.0, index=m.index), px, roll)
    out = dict(months=len(m), first=str(m.index.min()), last=str(m.index.max()))
    for name in ("inv_var", "inv_vol"):
        w = m["w_" + name]
        net = m[name] - monthly_costs(w, px, roll)
        X = np.c_[np.ones(len(m)), bh_net.values]
        a, b1 = np.linalg.lstsq(X, net.values, rcond=None)[0]
        idx = monthly_block(len(m))
        sh_d, al = [], []
        for ix in idx:
            y, x = net.values[ix], bh_net.values[ix]
            sh_d.append(sharpe(y) - sharpe(x))
            al.append(np.linalg.lstsq(np.c_[np.ones(len(x)), x], y, rcond=None)[0][0])
        sh_d, al = np.array(sh_d), np.array(al)
        out[name] = dict(sharpe=sharpe(net), sharpe_buy_hold=sharpe(bh_net), sharpe_gain=sharpe(net) - sharpe(bh_net),
                         sharpe_gain_ci=[float(np.nanquantile(sh_d, .025)), float(np.nanquantile(sh_d, .975))],
                         p_sharpe_gain_gt0=one_sided(float(np.nanmean(sh_d <= 0))),
                         alpha_annual=float(a * 12), alpha_ci_annual=[float(np.quantile(al, .025) * 12), float(np.quantile(al, .975) * 12)],
                         beta=float(b1), max_dd=max_dd(net), max_dd_buy_hold=max_dd(bh_net),
                         es5=es(net, .05), es5_buy_hold=es(bh_net, .05), worst_month=float(net.min()), worst_month_buy_hold=float(bh_net.min()),
                         vol_annual=float(net.std() * math.sqrt(12)), vol_buy_hold=float(bh_net.std() * math.sqrt(12)))
    res["H20"] = out
    prim["H20"] = out["inv_var"]["p_sharpe_gain_gt0"]

    # H23 ------------------------------------------------------------------ realized-volatility forecasting (ABDL)
    F, meta = R.h23_volatility(P, split=h23_split)
    real = F.rv.values
    models = ["VAR_RV", "VAR_RV_d0401", "VAR_ABS", "GARCH", "RiskMetrics"]
    q = {k: R.qlike(real, F[k].values) for k in models}
    res["H23"] = dict(meta=meta, oos_first=str(F.index.min().date()), oos_last=str(F.index.max().date()),
                      qlike={k: float(np.mean(v)) for k, v in q.items()},
                      mz={k: R.mz(real, F[k].values) for k in models},
                      dm_vs_VAR_RV={k: MR.dm_test(q[k] - q["VAR_RV"]) for k in ("GARCH", "RiskMetrics", "VAR_ABS")},
                      dm_d0401_vs_GARCH=MR.dm_test(q["GARCH"] - q["VAR_RV_d0401"]),
                      paper_mz_r2_note="ABDL report out-of-sample R2 near 0.5 for the long-memory RV model (FX, 1996-1999)")
    prim["H23"] = float(res["H23"]["dm_vs_VAR_RV"]["GARCH"]["p_one_sided"])  # sign: positive = VAR_RV better

    holm = MR.holm(prim)
    fam = {"IM": ["H02a"], "TS": ["H04", "H05"], "FOMC": ["H08a"], "ANN": ["H09"], "ON": ["H15a", "H15b"],
           "OD": ["H16a", "H16b"], "VM": ["H20"], "VF": ["H23"]}
    holm_family = {f: MR.holm({k: prim[k] for k in ks}) for f, ks in fam.items()}
    verdict = {k: classify(k, res[k], prim[k], holm[k]) for k in prim}
    verdict["H08b"] = "CONTROL_NULL_AS_EXPECTED" if res["H08b"]["two_sided_p"] >= 0.05 else "CONTROL_NOT_NULL"
    out = dict(run="academic pilot frozen run", data="held CME NQ 1-min full session 2017-04-03..2021-12-31 (DEV, explored)",
               costs_pts=R.COST_PTS, bootstrap=dict(B=R.B, mean_block_days=10, mean_block_months=3),
               n_sessions_rth=int(len(D)), primary_p=prim, holm_pilot=holm, holm_within_family=holm_family,
               verdict=verdict, results=res)
    json.dump(out, open(out_path, "w"), indent=1, default=float)
    for k in prim:
        print(f"{k:5s} p={prim[k]:.4f} holm={holm[k]:.4f}  {verdict[k]}")
    print("H08b", verdict["H08b"], res["H08b"]["two_sided_p"])
    return out


TRADING = {"H02a": ("trades", None), "H08a": ("trades_event_only", None), "H09": ("trades_event_only", None),
           "H15a": ("trades_long_night", None), "H15b": ("short_first_hour", None), "H16a": ("trades", None),
           "H16b": ("trades_after_selloff", None)}


def classify(k, r, p, ph):
    """Preregistered verdict rules (PILOT_PREREG.md §6). All outcomes are DEVELOPMENT evidence."""
    if k == "H23":
        better = r["qlike"]["VAR_RV"] < r["qlike"]["GARCH"] and r["mz"]["VAR_RV"]["r2"] > r["mz"]["GARCH"]["r2"]
        if ph < 0.05 and better:
            return "SUPPORTED_DEV"
        return "NEGATIVE" if not better and r["qlike"]["VAR_RV"] > r["qlike"]["GARCH"] else "INCONCLUSIVE"
    if k == "H20":
        v = r["inv_var"]
        if ph < 0.05 and v["sharpe_gain"] > 0 and v["max_dd"] >= v["max_dd_buy_hold"]:
            return "SUPPORTED_DEV"
        return "NEGATIVE" if v["sharpe_gain"] <= 0 else "INCONCLUSIVE"
    if k in ("H04", "H05"):
        est = r["net_bp"]["est"]
        return "SUPPORTED_DEV" if ph < 0.05 else ("NEGATIVE" if est <= 0 else "INCONCLUSIVE")
    key = TRADING[k][0]
    tr = r[key]
    eff = {"H02a": lambda: tr["gross_pts"]["est"], "H08a": lambda: r["event_minus_other_bp"]["est"],
           "H09": lambda: r["event_minus_other_bp"]["est"], "H15a": lambda: r["night_minus_day_bp"]["est"],
           "H15b": lambda: -r["first_hour_bp"]["est"], "H16a": lambda: r["hour_bp"]["est"],
           "H16b": lambda: r["selloff_minus_other_bp"]["est"]}[k]()
    net_b, net_s = tr["net_base"]["est"], tr["net_stress"]["est"]
    if eff <= 0:
        return "NEGATIVE"
    if ph < 0.05:
        return "SUPPORTED_DEV" if (net_b > 0 and net_s > 0) else "EFFECT_PRESENT_NOT_ECONOMIC"
    return "INCONCLUSIVE"


if __name__ == "__main__":
    main()
