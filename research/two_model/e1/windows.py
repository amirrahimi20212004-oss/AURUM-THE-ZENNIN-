"""E1 event windows (UTC) for all DEV/VAL BV2-VA base signals, per E1_SPEC_v1_1.md. Uses held LSE bars only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run import load  # noqa: E402
from signals import model_b2_candidates  # noqa: E402

OUT = Path(__file__).resolve().parent
m, _ = load()
c = model_b2_candidates(m, "VA")
c = c[np.isin(m.split[c.s.values], ["DEV", "VAL"])].reset_index(drop=True)
val, vah = m.prior(m.vp["val"]), m.prior(m.vp["vah"])
rows = []
for s, k, d in zip(c.s, c.k, c.dir):
    lv = val[s] if d > 0 else vah[s]
    H, L = m.H[s], m.L[s]
    q0 = k - 5
    hit = [j for j in range(q0, k) if (L[j] <= lv - 0.25 if d > 0 else H[j] >= lv + 0.25)]
    a = hit[-1]
    while a - 1 >= max(k - 30, 0) and (L[a - 1] <= lv if d > 0 else H[a - 1] >= lv):
        a -= 1
    base = pd.Timestamp(m.days[s]).tz_localize("America/New_York") + pd.Timedelta(minutes=570)
    rows.append(dict(s=int(s), k=int(k), dir=int(d), split=m.split[s], level=float(lv),
                     start=(base + pd.Timedelta(minutes=int(a))).tz_convert("UTC"),
                     end=(base + pd.Timedelta(minutes=int(k))).tz_convert("UTC")))
w = pd.DataFrame(rows)
# merge overlapping windows per session, align outward to 10-minute boundaries (quote accuracy)
w["qs"], w["qe"] = w.start.dt.floor("10min"), w.end.dt.ceil("10min")
merged = []
for s, g in w.sort_values(["s", "qs"]).groupby("s"):
    cs, ce = None, None
    for a, b in zip(g.qs, g.qe):
        if cs is None or a > ce:
            if cs is not None:
                merged.append((s, cs, ce))
            cs, ce = a, b
        else:
            ce = max(ce, b)
    merged.append((s, cs, ce))
mg = pd.DataFrame(merged, columns=["s", "start", "end"])
mg["split"] = m.split[mg.s.values]
mg["minutes"] = (mg.end - mg.start).dt.total_seconds() / 60
w.to_csv(OUT / "e1_signal_windows.csv", index=False)
mg.to_csv(OUT / "e1_request_windows.csv", index=False)
summ = dict(signals=len(w), signals_by_split=w.split.value_counts().to_dict(), sessions=int(mg.s.nunique()),
            request_windows=len(mg), request_minutes=float(mg.minutes.sum()),
            median_signal_window_min=float(((w.end - w.start).dt.total_seconds() / 60).median()))
json.dump(summ, open(OUT / "e1_windows_summary.json", "w"), indent=1, default=str)
print(json.dumps(summ, indent=1, default=str))
