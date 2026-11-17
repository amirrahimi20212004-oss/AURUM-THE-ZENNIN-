"""R1 Stage 0 outcome-blind feasibility (R1_STAGE0_DESIGN.md). Computes NO post-completion return.

Uses: event detection (causal), event counts / types / clustering, stratum coverage, coincidence with prior-day RTH
high/low, event-price cost hurdle, and the UNCONDITIONAL s.d. of non-overlapping 30-minute RTH returns (not
event-conditioned) for power. Writes r1_stage0.json (write-once).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "research/joint"))
import jdata as J  # noqa: E402
import r1_events as R  # noqa: E402

ET = "America/New_York"
F1016 = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")
F1721 = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
OUT = HERE / "r1_stage0.json"
COST_PTS = {"base": 0.725 + 0.25, "stress": 1.30 + 0.25}
N_PLACEBO_GRIDS = 5


def load():
    import databento as db
    a = db.DBNStore.from_file(str(F1016)).to_df(map_symbols=True).reset_index().rename(columns={"ts_event": "ts"})
    a = a[["ts", "symbol", "open", "high", "low", "close", "volume"]]
    fm = J.front_minutes(a, J.calendar_front(a)).rename(columns={"time": "ts"})
    fm["contract"] = "calendar_front"
    b = db.DBNStore.from_file(str(F1721)).to_df().reset_index().rename(columns={"ts_event": "ts"})
    b = b[["ts", "open", "high", "low", "close", "volume", "instrument_id"]]
    assert b.ts.max() < pd.Timestamp("2022-01-01", tz="UTC")
    return fm, b


def sessions(df, has_iid):
    et = df.ts.dt.tz_convert(ET)
    m = et.dt.hour * 60 + et.dt.minute
    d = df[(m >= 570) & (m < 960)].assign(day=et.dt.tz_localize(None).dt.normalize(), k=(m - 570))
    out = {}
    excluded = dict(short=0, intra_session_roll=0)
    for day, g in d.groupby("day"):
        if has_iid and g.instrument_id.nunique() > 1:
            excluded["intra_session_roll"] += 1
            continue
        if len(g) < 380:
            excluded["short"] += 1
            continue
        arr = {c: np.full(390, np.nan) for c in ("open", "high", "low", "close")}
        for c in arr:
            arr[c][g.k.values] = g[c].values.astype(float)
        c = pd.Series(arr["close"]).ffill().bfill().values          # <= 10 missing minutes: flat bar at last price
        miss = np.isnan(arr["open"])
        for col in ("open", "high", "low"):
            arr[col][miss] = c[miss]
        arr["close"] = c
        out[day] = arr
    return out, excluded


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: r1_stage0.json exists (write-once)")
    a, b = load()
    S1, ex1 = sessions(a, False)
    S2, ex2 = sessions(b, True)
    S = {**S1, **S2}
    days = sorted(S)
    seg = {d: ("2010-2016" if d.year <= 2016 else "2017-2021") for d in days}
    rng30 = {d: [np.nanmax(S[d]["high"][i:i + 30]) - np.nanmin(S[d]["low"][i:i + 30]) for i in range(0, 390, 30)] for d in days}
    u = {}
    for i, d in enumerate(days):
        if i >= 20:
            u[d] = float(np.median(np.concatenate([rng30[x] for x in days[i - 20:i]])))
    U = pd.Series(u)
    u_ratio = U / U.rolling(250, min_periods=60).median().shift(1)
    terc = u_ratio.quantile([1 / 3, 2 / 3]).values
    closes = pd.Series({d: S[d]["close"][-1] for d in days})
    regime = np.sign(closes / closes.shift(20) - 1).shift(1)
    rows = []
    for i, d in enumerate(days):
        if d not in u:
            continue
        o, h, l, c = (S[d][k] for k in ("open", "high", "low", "close"))
        prev = days[i - 1] if i else None
        pdh, pdl = (np.nanmax(S[prev]["high"]), np.nanmin(S[prev]["low"])) if prev else (np.nan, np.nan)
        rs = np.random.default_rng(int(d.strftime("%Y%m%d")))
        offs = rs.choice(R.PLACEBO_OFFSETS, N_PLACEBO_GRIDS, replace=False)
        for kind, off in [("real", 0.0)] + [("placebo", float(x)) for x in offs]:
            for e in R.detect(o, h, l, c, u[d], off):
                e.update(day=d, segment=seg[d], kind=kind, u=u[d],
                         vol_tercile=(None if not np.isfinite(u_ratio.get(d, np.nan)) else int(np.searchsorted(terc, u_ratio[d]))),
                         regime=(None if not np.isfinite(regime.get(d, np.nan)) else int(regime[d])),
                         hour=(None if e["complete_idx"] is None else int((570 + e["complete_idx"]) // 60)),
                         coincides_pd_hl=bool(np.nanmin(np.abs(np.array([pdh, pdl]) - e["level"])) <= R.D_MULT * u[d]) if prev else False)
                rows.append(e)
    E = pd.DataFrame(rows)
    res = dict(sessions=dict(total=len(days), with_u=len(u), excluded_2010_2016=ex1, excluded_2017_2021=ex2,
                             by_segment={k: int(v) for k, v in pd.Series(seg).value_counts().items()}),
               u_points_by_year={int(y): float(g.median()) for y, g in U.groupby(U.index.year)})
    def summary(df):
        res_ = df[df.type != "UNRESOLVED"]
        return dict(events=int(len(df)), resolved=int(len(res_)), unresolved_share=float((df.type == "UNRESOLVED").mean()) if len(df) else None,
                    by_type={k: int(v) for k, v in df.type.value_counts().items()},
                    by_direction={int(k): int(v) for k, v in res_.direction.value_counts().items()},
                    by_year_resolved={int(k): int(v) for k, v in res_.groupby(res_.day.dt.year).size().items()},
                    event_days=int(res_.day.nunique()), mean_events_per_event_day=float(res_.groupby("day").size().mean()) if len(res_) else None,
                    share_repeat_same_level_day=float(res_.duplicated(["day", "level", "direction"]).mean()) if len(res_) else None,
                    coincides_prior_day_hl_share=float(res_.coincides_pd_hl.mean()) if len(res_) else None)
    real, plac = E[E.kind == "real"], E[E.kind == "placebo"]
    res["real"] = {"all": summary(real), **{s: summary(real[real.segment == s]) for s in ("2010-2016", "2017-2021")}}
    res["placebo"] = {"all": summary(plac), "per_grid_scaled_events": float(len(plac) / N_PLACEBO_GRIDS)}
    # stratum coverage: share of real resolved events whose stratum has >= 20 placebo events
    keys = ["direction", "hour", "vol_tercile", "regime", "type"]
    rr = real[real.type != "UNRESOLVED"].dropna(subset=["vol_tercile", "regime"])
    pp = plac[plac.type != "UNRESOLVED"].dropna(subset=["vol_tercile", "regime"])
    pc = pp.groupby(keys).size()
    cov = rr.apply(lambda r: pc.get(tuple(r[k] for k in keys), 0) >= 20, axis=1)
    res["stratum_coverage"] = dict(real_events_in_strata=int(len(rr)), share_with_ge20_placebo=float(cov.mean()),
                                   n_strata_real=int(rr.groupby(keys).ngroups))
    # cost hurdle in bp at event reference prices
    rp = real[real.type != "UNRESOLVED"].ref_price.astype(float)
    res["cost_bp"] = {k: dict(median=float((1e4 * v / rp).median()), p10=float((1e4 * v / rp).quantile(0.1)), p90=float((1e4 * v / rp).quantile(0.9)),
                              by_segment={s: float((1e4 * v / rp[real.loc[rp.index, "segment"] == s]).median()) for s in ("2010-2016", "2017-2021")})
                      for k, v in COST_PTS.items()}
    # UNCONDITIONAL s.d. of non-overlapping 30-minute RTH log returns (all sessions, all windows; not event-conditioned)
    r30 = []
    for d in days:
        cc = S[d]["close"]
        r30 += list(np.diff(np.log(cc[[0] + list(range(29, 390, 30))])))
    sd30 = float(1e4 * np.std(r30))
    res["unconditional_30min_sd_bp"] = sd30
    res["unconditional_30min_kurtosis"] = float(pd.Series(r30).kurt())
    # power for DiD and components (day-clustered via scenario design effects); placebo variance from 5 grids is small
    nC = int((real.type == "CROSS").sum())
    nR = int(real.type.isin(["REJECT_PENETRATED", "REJECT_PURE_TOUCH"]).sum())
    m = res["real"]["all"]["mean_events_per_event_day"] or 1.0
    za, zb = norm.ppf(0.95), norm.ppf(0.8)
    pw = {}
    for icc in (0.0, 0.05, 0.10, 0.20):
        deff = 1 + (m - 1) * icc
        se_c = sd30 * math.sqrt(deff / max(nC, 1) * (1 + 1 / N_PLACEBO_GRIDS))
        se_r = sd30 * math.sqrt(deff / max(nR, 1) * (1 + 1 / N_PLACEBO_GRIDS))
        se_did = math.sqrt(se_c ** 2 + se_r ** 2)
        pw[f"icc{icc}"] = dict(n_cross=nC, n_reject=nR, se_component_cross_bp=se_c, se_component_reject_bp=se_r, se_did_bp=se_did,
                               mde80_did_bp=(za + zb) * se_did, mde80_cross_bp=(za + zb) * se_c, mde80_reject_bp=(za + zb) * se_r,
                               power_did_at_cost=1 - norm.cdf(za - res["cost_bp"]["base"]["median"] / se_did))
    res["power"] = pw
    E.drop(columns=["day"]).assign(day=E.day.dt.strftime("%Y-%m-%d")).to_parquet(HERE / "r1_stage0_events.parquet")
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("sessions", "real", "cost_bp", "unconditional_30min_sd_bp", "stratum_coverage")}, indent=1, default=str)[:5000])


if __name__ == "__main__":
    main()
