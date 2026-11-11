"""M-R2 runner — the single frozen run (MR2_PREREG.md). Real data only after an approved purchase.

  python run_mr2.py              # real run: needs the purchased file at DATA; refuses anything from 2017 onward
  MR2_SYNTH=1 python run_mr2.py  # identical code on a synthetic market with no edge (writes out_synth/)
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import mr2 as M

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mr1"))
from ledger import ChainLog  # noqa: E402  (M-R1 hash-chained, append-only logs)

SYNTH = bool(os.environ.get("MR2_SYNTH"))
OUT = HERE / ("out_synth" if SYNTH else "out")
DATA = Path("/home/user/aurum_data/databento/ohlcv-1h/NQ_FUT_ohlcv1h_20100606_20170101.dbn.zst")
END = pd.Timestamp("2017-01-01", tz="UTC")
B = 5000
MIN_USEFUL_BRIER_GAIN = 0.00125          # BSS 0.5% vs a 0.25 baseline: roughly the cost break-even edge (prereg §7)


# ------------------------------------------------------------------ data
def synth_bars(seed=3, n_days=1700, drift=0.0, momentum=0.0) -> pd.DataFrame:
    """Hourly bars of quarterly NQ contracts on a random walk (no edge unless `signal` adds one). Volume migrates to
    the next contract about 8 days before expiry; contracts differ by a carry spread. `momentum` > 0 plants an edge:
    the next day's drift is momentum * vol * sign(previous day's move) (tests only)."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2010-06-07", periods=n_days)
    hours = [h for h in list(range(18, 24)) + list(range(0, 17))]
    rows, logp, prev = [], math.log(2000.0), 0.0
    syms = [f"NQ{m}{y}" for y in range(0, 8) for m in "HMUZ"]
    for d in days:
        vol_d = 0.012 * (1.6 if rng.random() < 0.15 else 1.0)
        live = [s for s in syms if M.contract_expiry(s) > d - pd.Timedelta(days=1)][:2]
        mu = drift + momentum * vol_d * float(np.sign(prev))
        start = logp
        for h in hours:
            cal = d - pd.Timedelta(days=1) if h >= 18 else d
            ts = pd.Timestamp(cal.year, cal.month, cal.day, h, tz="America/New_York").tz_convert("UTC")
            r = rng.normal(mu / 23, vol_d / math.sqrt(23))
            o = logp
            logp += r
            for k, s in enumerate(live):
                days_left = (M.contract_expiry(s) - d).days
                share = 1.0 if days_left > 8 else 0.1
                v = int(1000 * (share if k == 0 else 1 - share + 0.05))
                off = 0.002 * k
                px = lambda x: round(math.exp(x + off) * 4) / 4
                hi, lo = max(o, logp) + abs(rng.normal(0, vol_d / 20)), min(o, logp) - abs(rng.normal(0, vol_d / 20))
                rows.append((ts, s, px(o), px(hi), px(lo), px(logp), max(v, 1)))
        prev = logp - start
    return pd.DataFrame(rows, columns=["ts", "symbol", "open", "high", "low", "close", "volume"])


def load_bars() -> pd.DataFrame:
    if SYNTH:
        return synth_bars()
    if not DATA.exists():
        raise SystemExit(f"{DATA} is not present: the purchase has not been made (needs separate owner approval)")
    import databento as db
    df = db.DBNStore.from_file(str(DATA)).to_df(map_symbols=True).reset_index()
    df = df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "open", "high", "low", "close", "volume"]]
    assert df.ts.max() < END, "nothing from 2017 onward may be loaded"
    return df


def load_events(days: pd.DatetimeIndex) -> pd.Series:
    """1 if a scheduled release (FOMC 14:00, NFP or CPI 08:30 ET) falls after the decision on d and before the exit."""
    p = HERE / "calendar_2010_2016.json"
    if SYNTH or not p.exists():
        return pd.Series(0.0, index=days)
    cal = sorted({pd.Timestamp(c["date"]) for c in json.load(open(p))["catalysts"]})
    nxt = list(days[1:]) + [days[-1]]
    return pd.Series([float(any(d < c <= n for c in cal)) for d, n in zip(days, nxt)], index=days)


# ------------------------------------------------------------------ run
def fmt(x):
    return {k: (round(v, 6) if isinstance(v, float) else v) for k, v in x.items()}


def main():
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.jsonl"):
        f.unlink()
    bars = M.prepare_bars(load_bars())
    D = M.daily_table(bars)
    T = M.targets(D, bars)
    F = M.features(D, load_events(D.index))
    C = M.condition_labels(F)
    W = M.walk_forward(F, T.y, T.label_time, T.decision_time)
    W = W.join(T[["y", "r_next", "exit_open16", "label_time", "decision_time"]]).join(D[["entry_open16"]]).join(F[["sigma20"]]).join(C)
    W = W[W.y.notna()]
    # ---- immutable records: predictions first (stamped at the decision time), then evaluations
    plog, elog = ChainLog(OUT / "predictions.jsonl"), ChainLog(OUT / "evaluations.jsonl")
    for d, r in W.iterrows():
        plog.append(dict(kind="PREDICTION", t=int(pd.Timestamp(r.decision_time, tz="America/New_York").value), day=str(d.date()),
                         refit_at=str(r.refit_at), n_train=int(r.n_train), **{f"p_{m}": r[f"p_{m}"] for m in M.MODELS}))
    for d, r in W.sort_values("label_time").iterrows():
        elog.append(dict(kind="EVALUATION", t=int(pd.Timestamp(r.label_time, tz="America/New_York").value), day=str(d.date()),
                         y=r.y, r_next=r.r_next))
    y = W.y.values
    res = dict(prereg="MR2_PREREG.md", synthetic=SYNTH, data=dict(trading_days=len(D), labelled=int(T.y.notna().sum()),
               forecast_days=len(W), first=str(W.index.min().date()), last=str(W.index.max().date()),
               fronts=int(D.front.nunique())))
    # ---- forecast scores
    res["scores"] = {m: dict(**M.scores(W[f"p_{m}"].values, y), calibration=M.calibration(W[f"p_{m}"].values, y)) for m in M.MODELS}
    loss = {m: (W[f"p_{m}"].values - y) ** 2 for m in M.MODELS}
    ll = {m: -(y * np.log(np.clip(W[f"p_{m}"], 1e-6, 1)) + (1 - y) * np.log(np.clip(1 - W[f"p_{m}"], 1e-6, 1))).values for m in M.MODELS}
    prim = {"H1_M1_vs_M0": ("M0", "M1"), "H2_M2_vs_M1": ("M1", "M2"), "H3_M3_vs_M2": ("M2", "M3")}
    res["primary"] = {}
    for h, (a, b) in prim.items():
        dl = loss[a] - loss[b]                                   # positive = the richer model has lower Brier
        res["primary"][h] = dict(brier_gain=M.boot_mean(dl, B), dm=M.dm_test(dl), log_loss_gain=M.boot_mean(ll[a] - ll[b], B),
                                 years_better=int(sum(pd.Series(dl, index=W.index).groupby(W.index.year).mean() > 0)),
                                 years=int(W.index.year.nunique()))
    hp = M.holm({h: v["brier_gain"]["p_gt0"] for h, v in res["primary"].items()})
    for h in res["primary"]:
        res["primary"][h]["holm_p"] = hp.get(h)
    res["vs_M0"] = {m: dict(brier_gain=M.boot_mean(loss["M0"] - loss[m], B), bss=float(1 - loss[m].mean() / loss["M0"].mean()))
                    for m in M.MODELS[1:]}
    # ---- decisions
    px = W.entry_open16.values
    gross_long = W.exit_open16.values - W.entry_open16.values
    res["decisions"], daily = {}, {}
    for m in M.MODELS:
        for kind in ("base", "stress"):
            dirn = M.decide(W[f"p_{m}"].values, W.sigma20.values, px, kind)
            pnl = np.where(dirn != 0, dirn * gross_long - M.cost_points(kind), 0.0)
            daily[(m, kind)] = pnl
            tr = dirn != 0
            res["decisions"][f"{m}_{kind}"] = dict(
                trades=int(tr.sum()), longs=int((dirn > 0).sum()), shorts=int((dirn < 0).sum()), abstain=int((~tr).sum()),
                net_pts_per_day=M.boot_mean(pnl, B), net_pts_per_trade=float(pnl[tr].mean()) if tr.any() else None,
                hit=float((pnl[tr] > 0).mean()) if tr.any() else None,
                max_dd_pts=float((np.cumsum(pnl) - np.maximum.accumulate(np.cumsum(pnl))).min()),
                by_year={int(k): round(float(v), 3) for k, v in pd.Series(pnl, index=W.index).groupby(W.index.year).mean().items()})
    res["decision_vs_M0"] = {f"{m}_{k}": M.boot_mean(daily[(m, k)] - daily[("M0", k)], B) for m in M.MODELS[1:] for k in ("base", "stress")}
    # ---- by year and by condition (descriptive), including unclassified
    res["by_year"] = {int(yr): {m: round(float(loss[m][W.index.year == yr].mean()), 5) for m in M.MODELS} | dict(n=int((W.index.year == yr).sum()))
                      for yr in sorted(W.index.year.unique())}
    res["by_condition"] = {}
    for col in ("vol_state", "trend_state", "drawdown_state", "event_next"):
        res["by_condition"][col] = {str(k): dict(n=int(g.sum()), **{m: round(float(loss[m][g].mean()), 5) for m in M.MODELS},
                                               M2_minus_M0_brier=round(float((loss["M2"] - loss["M0"])[g].mean()), 5))
                                    for k in W[col].unique() for g in [(W[col] == k).values]}
    # ---- secondary descriptive targets: magnitude, volatility, downside
    r = W.r_next.values
    sd0 = pd.Series(D.R).expanding(20).std().shift(0).reindex(W.index).values
    q = lambda s: float(np.mean(r ** 2 / s ** 2 - np.log(r ** 2 / s ** 2) - 1))
    res["secondary"] = dict(
        magnitude_corr_sigma20_abs_r=float(np.corrcoef(W.sigma20.values, np.abs(r))[0, 1]),
        volatility_qlike=dict(sigma20=q(W.sigma20.values), expanding_sd=q(sd0)),
        downside_q05_coverage=dict(sigma20=float(np.mean(r < -1.645 * W.sigma20.values)), expanding_sd=float(np.mean(r < -1.645 * sd0))),
        note="descriptive only; not part of GO/STOP")
    res["classification"] = classify(res)
    json.dump(res, open(OUT / "mr2_results.json", "w"), indent=1, default=str)
    W.to_csv(OUT / "forecasts.csv")
    print(json.dumps(dict(data=res["data"], primary={h: dict(gain=round(v["brier_gain"]["est"], 6), p=v["brier_gain"]["p_gt0"], holm=v["holm_p"])
                                                     for h, v in res["primary"].items()}, classification=res["classification"]), indent=1, default=str))


def classify(res: dict) -> dict:
    """Frozen GO / STOP rule (MR2_PREREG.md §8)."""
    P, V = res["primary"], res["vs_M0"]
    passed = {h: bool(v["holm_p"] is not None and v["holm_p"] < 0.05) for h, v in P.items()}
    candidates = []
    for m, h in (("M1", "H1_M1_vs_M0"), ("M2", "H2_M2_vs_M1"), ("M3", "H3_M3_vs_M2")):
        if not passed[h]:
            continue
        if m == "M2" and not V["M2"]["brier_gain"]["est"] > 0:
            continue
        if m == "M3" and not (passed["H3_M3_vs_M2"] and P["H3_M3_vs_M2"]["years_better"] >= 3):
            continue
        econ = res["decision_vs_M0"][f"{m}_stress"]
        useful = V[m]["brier_gain"]["est"] >= MIN_USEFUL_BRIER_GAIN
        cal = res["scores"][m]["calibration"]
        calibrated = cal["slope"] == cal["slope"] and 0.5 <= cal["slope"] <= 1.5
        yrs = sum(v > 0 for v in res["decisions"][f"{m}_stress"]["by_year"].values())
        candidates.append(dict(model=m, statistically_better=True, minimum_useful=useful, calibrated=calibrated,
                               stress_net_vs_M0_per_day=econ["est"], stress_net_vs_M0_ci=[econ["lo"], econ["hi"]],
                               years_positive_stress=yrs,
                               GO=bool(useful and calibrated and econ["est"] > 0 and yrs >= 3)))
    go = [c for c in candidates if c["GO"]]
    if go:
        verdict = "GO_TO_CONFIRMATION"
    elif candidates:
        verdict = "INCONCLUSIVE_NO_CONFIRMATION_SPEND"
    else:
        verdict = "STOP"
    return dict(verdict=verdict, primary_passed=passed, candidates=candidates,
                dynamic_relevance_useful=bool(passed["H3_M3_vs_M2"] and any(c["model"] == "M3" for c in candidates)))


if __name__ == "__main__":
    main()
