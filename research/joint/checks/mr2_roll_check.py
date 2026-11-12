import sys, json
R="/home/user/AURUM-THE-ZENNIN-/research"
for p in ("joint","market_intelligence/mr2","two_model/src","two_model/regime","market_intelligence/mr1"): sys.path.insert(0,f"{R}/{p}")
import pandas as pd, numpy as np, jdata as J, run_mr2 as RR, run_mr2_2010_2016 as A
D = RR.M.daily_table(RR.M.prepare_bars(J.aggregate_hourly(A.minutes_from_dbn())))
M = pd.read_csv(f"{R}/joint/buffer_forced_manifest.csv", parse_dates=["day"]).set_index("day")
common = M.index.intersection(D.index)
agree = int((D.loc[common,"front"].values == M.loc[common,"mr2_front"].values).sum())
# sessions where M-R2 front != previous-day overall volume leader, from M-R2's own table
F = pd.read_csv(f"{R}/market_intelligence/mr2/out_2010_2016/forecasts.csv", parse_dates=["day"]).set_index("day")
F["buffer_forced"] = F.index.isin(M.index)
out = dict(manifest_days=len(M), in_mr2_table=len(common), front_agrees=agree,
           forecast_days=len(F), buffer_forced_forecast_days=int(F.buffer_forced.sum()))
for g, G in F.groupby("buffer_forced"):
    out[f"brier_buffer_forced_{g}"] = {m: round(float(((G[f"p_{m}"]-G.y)**2).mean()),5) for m in ("M0","M1","M2","M3")} | {"n": len(G)}
json.dump(out, open(f"{R}/joint/mr2_buffer_forced_descriptive.json","w"), indent=1); print(json.dumps(out, indent=1))
