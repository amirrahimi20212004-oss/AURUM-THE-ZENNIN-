"""Stage 0 supplement (structural): exact LSE roll minute for NQ (vs CME NQ.c.0) and whether LSE ES jumps at the same
minute. Contemporaneous 1-minute returns only (no forward return)."""
import json
from pathlib import Path
import numpy as np, pandas as pd, databento as db
nq = pd.read_parquet("/home/user/aurum_data/raw/NQ_1m_2017_2021.parquet")[["time", "close"]]
es = pd.read_parquet("/home/user/aurum_data/raw/ES_SP500_1m_2017_2021.parquet")[["time", "close", "open"]]
for d in (nq, es):
    d["time"] = pd.to_datetime(d.time, utc=True)
c = db.DBNStore.from_file("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst").to_df().reset_index()[["ts_event", "close"]]
c.columns = ["time", "cme"]
m = nq.merge(c, on="time").sort_values("time")
m["off"] = (m.close - m.cme).abs() > 2.0
m["q"] = m.time.dt.to_period("Q")
es = es.sort_values("time").set_index("time")
es["r"] = np.log(es.close).diff()
es["gap_r"] = np.log(es.open / es.close.shift(1))            # open vs previous close (a roll jump shows here)
sd = es.r.std()
rows = []
for q, g in m.groupby("q"):
    on = g[g.off.rolling(30).mean() > 0.9]                  # first minute of a sustained 30-minute offset segment
    if on.empty:
        continue
    t_on = on.time.iloc[0] - pd.Timedelta(minutes=29)
    off_after = g[(g.time > t_on) & (g.off.rolling(30).mean() < 0.1)]
    t_off = off_after.time.iloc[0] - pd.Timedelta(minutes=29) if len(off_after) else None
    w = es.loc[t_on - pd.Timedelta(minutes=2): t_on + pd.Timedelta(minutes=2)]
    week = es.loc[t_on - pd.Timedelta(days=4): t_on + pd.Timedelta(days=4)]
    big = week.assign(z=week.gap_r.abs() / sd).nlargest(3, "z")
    rows.append(dict(quarter=str(q), nq_lse_switch=str(t_on), nq_offset_pts=round(float((g.close - g.cme)[g.time >= t_on].iloc[5]), 2),
                     cme_c0_roll=str(t_off), es_max_abs_open_gap_z_at_switch=round(float((w.gap_r.abs() / sd).max()), 1) if len(w) else None,
                     es_week_top_open_gaps=[(str(t), round(float(z), 1)) for t, z in zip(big.index, big.z)]))
Path("roll_minute_check.json").write_text(json.dumps(rows, indent=1))
for r in rows: print(r["quarter"], r["nq_lse_switch"], r["nq_offset_pts"], "| ES z at NQ switch:", r["es_max_abs_open_gap_z_at_switch"], "| ES week top:", r["es_week_top_open_gaps"][0])
