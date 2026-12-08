"""Diagnostic 3 (zero cost, no outcomes): left-censoring of defended-level episodes at window start, and
composite-condition prevalence under the episode ratio (feature distributions only)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from zero_cost_diag import load

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento/mbp-1")
pw = pd.read_csv(HERE / "e1_pilot_exact_windows.csv", parse_dates=["start", "end"])
sig = pd.read_csv(HERE / "e1_signal_windows.csv", parse_dates=["start", "end"])
E = pd.read_csv(HERE / "zero_cost_episodes.csv")
F = pd.read_csv(HERE / "pilot_features_v12fixed_v13candidate.csv")
cens = []
for r in pw.itertuples():
    d = load(RAW / f"NQ_mbp-1_{r.s}_{pd.Timestamp(r.start).strftime('%Y%m%dT%H%M')}.dbn.zst")
    for q in sig[(sig.s == r.s) & (sig.start >= r.start) & (sig.end <= r.end)].itertuples():
        e = E[(E.s == q.s) & (E.k == q.k)]
        if e.empty:
            continue
        P = e.P.iloc[0]
        W = d[(d.ts >= pd.Timestamp(q.start).value) & (d.ts < pd.Timestamp(q.end).value) & (d.act != "T")]
        col = "bpx" if q.dir > 0 else "apx"
        cens.append(dict(s=q.s, k=q.k, censored=bool(len(W) and W[col].iloc[0] == P)))
C = pd.DataFrame(cens)
X = F.merge(E[["s", "k", "ep_ratio", "executed", "start_display", "refills", "hidden_residual"]], on=["s", "k"], how="left").merge(C, on=["s", "k"], how="left")
base = (X.PEN <= 2) & (X.LASTMIN >= 0)
out = dict(signals=len(X), left_censored_share=float(C.censored.mean()),
           PEN_le2=float((X.PEN <= 2).mean()), LASTMIN_ge0=float((X.LASTMIN >= 0).mean()),
           composite_prevalence={f"RR>={t}": float((base & (X.ep_ratio >= t)).mean()) for t in (1.5, 2, 3, 5)},
           composite_prevalence_uncensored={f"RR>={t}": float((base & (X.ep_ratio >= t) & ~X.censored.fillna(True).astype(bool)).mean()) for t in (2, 5)},
           ep_ratio_ge={f">={t}": float((X.ep_ratio >= t).mean()) for t in (1.5, 2, 3, 5)})
json.dump(out, open(HERE / "zero_cost_diag3.json", "w"), indent=1)
print(json.dumps(out, indent=1))
