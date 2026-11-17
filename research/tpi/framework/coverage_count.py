"""TPI framework: outcome-blind COVERAGE count (not a frozen definition, not a test).

Counts illustrative failed-breach events at prior-day RTH high/low (PD), overnight high/low (ON) and the 30-minute
opening range (OR30) per session, and how many fall inside the held CME mbp-1 order-flow coverage with >= 5 minutes of
post-failure data (what a footprint measurement could use). Reads ONLY price bars (1m) and the coverage metadata
(file start times and durations, plus the 20 Stage-A session dates); opens no mbp-1 file and computes no return.

Illustrative convention (fixed here, NOT tuned, NOT for inference): breach = high >= L + 1 tick (low <= L - 1 tick);
failure = a 1m close back inside by >= 1 tick within 30 bars of the first breach, before 'acceptance' (5 consecutive
closes beyond L); first breach per level and side per session; RTH 09:30-15:59 (OR30 breaches only from 10:00).
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "research/tpi"))
sys.path.insert(0, str(ROOT / "research/joint"))
import r1_stage0 as S0  # noqa: E402  (loaders only)
import jdata as J  # noqa: E402

OUT = HERE / "coverage_count.json"
TICK, T_FAIL, K_ACC = 0.25, 30, 5
ET = "America/New_York"


def by_tday(df, has_iid):
    df = df.copy()
    df["tday"] = J.trading_day(df.ts)
    et = df.ts.dt.tz_convert(ET)
    df["m"] = et.dt.hour * 60 + et.dt.minute
    df["et"] = et
    out = {}
    for d, g in df.groupby("tday"):
        if has_iid and g.instrument_id.nunique() > 1:
            continue
        rth = g[(g.m >= 570) & (g.m < 960) & (g.et.dt.date == d.date())]
        on = g[g.et < pd.Timestamp(d.date(), tz=ET) + pd.Timedelta(minutes=570)]
        if len(rth) < 380:
            continue
        out[d] = (rth.sort_values("ts"), on)
    return out


def failures(rth, levels):
    h, l, c, m = rth.high.values, rth.low.values, rth.close.values, rth.m.values
    ev = []
    for name, L, side in levels:
        if not np.isfinite(L):
            continue
        start = 0 if not name.startswith("OR") else np.searchsorted(m, 600)
        for i in range(start, len(c)):
            br = h[i] >= L + TICK if side == 1 else l[i] <= L - TICK
            if not br:
                continue
            run = 0
            for j in range(i, min(i + T_FAIL + 1, len(c))):
                beyond = c[j] >= L + TICK if side == 1 else c[j] <= L - TICK
                inside = c[j] <= L - TICK if side == 1 else c[j] >= L + TICK
                run = run + 1 if beyond else 0
                if run >= K_ACC:
                    break
                if inside:
                    ev.append(dict(level=name, side=side, t_fail=rth.ts.values[j] + np.timedelta64(60, "s")))
                    break
            break
    return ev


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    a, b = S0.load()
    cov = pd.read_csv(ROOT / "research/two_model/mech/held_mbp1_dev_file_stats.csv")
    cs = pd.to_datetime(cov.start_et, utc=True)
    win = list(zip(cs.values, (cs + pd.to_timedelta(cov.minutes, unit="m")).values))
    full = set(pd.read_csv(ROOT / "research/two_model/mech/STAGE_A_MANIFEST.csv").session)
    res = {}
    for seg, df, iid in (("2010-2016", a, False), ("2017-2021", b, True)):
        S = by_tday(df, iid)
        days = sorted(S)
        rows = []
        for k, d in enumerate(days[1:], 1):
            rth, on = S[d]
            prth = S[days[k - 1]][0]
            or30 = rth[rth.m < 600]
            lv = [("PD_H", prth.high.max(), 1), ("PD_L", prth.low.min(), -1),
                  ("ON_H", on.high.max() if len(on) else np.nan, 1), ("ON_L", on.low.min() if len(on) else np.nan, -1),
                  ("OR30_H", or30.high.max(), 1), ("OR30_L", or30.low.min(), -1)]
            for e in failures(rth, lv):
                t0, t1 = e["t_fail"], e["t_fail"] + np.timedelta64(5, "m")
                e["covered"] = bool(str(d.date()) in full or any(s <= t0 and t1 <= f for s, f in win)) if seg == "2017-2021" else False
                e["day"] = str(d.date())
                rows.append(e)
        E = pd.DataFrame(rows)
        E["lvl"] = E.level.str.replace("_H", "").str.replace("_L", "")
        res[seg] = dict(sessions=len(days) - 1,
                        failed_breaches={k: int(v) for k, v in E.groupby("lvl").size().items()},
                        per_session={k: float(v / (len(days) - 1)) for k, v in E.groupby("lvl").size().items()},
                        with_mbp1_footprint_coverage={k: int(v) for k, v in E.groupby("lvl").covered.sum().items()},
                        covered_sessions=int(E[E.covered].day.nunique()))
    res["coverage_hours"] = dict(event_windows=float(cov.minutes.sum() / 60), event_window_sessions=int(cs.dt.date.nunique()),
                                 full_rth_sessions=len(full), full_rth_hours=6.5 * len(full))
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
