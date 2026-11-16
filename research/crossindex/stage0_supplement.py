"""Stage 0 supplement (structural): expiry-week exclusion rule (both instruments, every trading day of each third-Friday
week) because the LSE ES roll minute cannot be verified; recount events/clustering/power; scan expiry weeks for INTRADAY
ES 1-minute jumps. No forward return."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xi_events as X
import stage0_audit as A
nq, es = A.load_lse(A.NQ_LSE), A.load_lse(A.ES_LSE)
Hq, He = X.hourly(nq), X.hourly(es)
def third_friday(y, m):
    d = pd.Timestamp(y, m, 1); return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)
exp_days = set()
for y in range(2017, 2022):
    for mth in (3, 6, 9, 12):
        f = third_friday(y, mth)
        for k in range(-7, 1):                                  # prior Friday evening session through expiry Friday
            exp_days.add(pd.Timestamp((f + pd.Timedelta(days=k)).date()))
roll_steps = set(pd.to_datetime(json.loads(Path("stage0_audit.json").read_text())["roll_audit_nq_vs_cme"]["detected_step_days"]))
excl = exp_days | roll_steps
roll_hours = set(Hq.index[Hq.tday.isin(excl)]) | set(He.index[He.tday.isin(excl)])
P = X.pair(Hq, He, roll_hours=roll_hours); S = X.signals(P)
corr, scale, B = A.contemporaneous(P, S)
E, counts, clust = A.events(P, S, B)
pw = A.power(clust, scale)
# intraday ES jump scan inside expiry weeks (exclude the first 5 minutes after the 18:00 ET open)
e = es.set_index("time"); et = e.index.tz_convert(X.ET)
e = e.assign(r=np.log(e.close).diff(), tday=(et + pd.Timedelta(hours=6)).tz_localize(None).normalize(), mod=et.hour * 60 + et.minute)
sd = e.r.std()
intraday = e[e.tday.isin(exp_days) & ~((e["mod"] >= 18 * 60) & (e["mod"] < 18 * 60 + 5))]
jumps = intraday.assign(z=intraday.r.abs() / sd).query("z > 10")
res = dict(rule="exclude all trading days of each expiry week (prior Friday evening .. expiry Friday) plus NQ step days, both instruments",
           excluded_trading_days=len(excl), excluded_hours=len(roll_hours), counts=counts, clustering=clust, power=pw,
           scale_after=scale, corr_after=corr,
           es_intraday_jumps_in_expiry_weeks_z_gt10=[dict(time=str(t), z=round(float(z), 1)) for t, z in zip(jumps.index, jumps.z)][:30],
           n_es_intraday_jumps=int(len(jumps)))
out = Path("stage0_supplement.json"); assert not out.exists(); out.write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(dict(excluded_days=len(excl), primary=counts["primary_usable"], by_year=counts["primary_by_year"], clust=clust,
                      decision=pw["scenarios"]["icc0.1_rho0.1"], n_jumps=len(jumps), jumps=res["es_intraday_jumps_in_expiry_weeks_z_gt10"][:10]), indent=1, default=str))
