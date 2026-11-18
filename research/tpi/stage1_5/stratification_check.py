"""Stage I.5 feasibility diagnostic (outcome-blind; pre-breach covariates only): can stratification absorb the
real-vs-placebo imbalance found in placebo_report.json? NOT a frozen Stage II design.

Strata = segment x side x breach hour (ET) x tercile of pre-breach 30-bar range / u30 (tercile cut-points from the real
primary rows). Reports common support (share of real primary rows in strata with >= 10 clean placebo rows) and SMDs
after re-weighting clean placebo rows to the real stratum mix. Writes stratification_check.json (write-once)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "framework"))
import build_catalogue as B  # noqa: E402
import s15lib as S  # noqa: E402
from placebo import pre_range  # noqa: E402

OUT = HERE / "stratification_check.json"


def wsmd(x, y, w):
    x, y, w = np.asarray(x, float), np.asarray(y, float), np.asarray(w, float)
    ok = np.isfinite(y) & np.isfinite(w)
    y, w = y[ok], w[ok]
    x = x[np.isfinite(x)]
    my = np.sum(w * y) / np.sum(w)
    vy = np.sum(w * (y - my) ** 2) / np.sum(w)
    s = np.sqrt((x.var(ddof=1) + vy) / 2)
    return float((x.mean() - my) / s) if s > 0 else 0.0


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    E = pd.read_parquet(HERE.parent / "framework/tpi_catalogue.parquet")
    C = pd.read_parquet(HERE / "s15_classes.parquet")
    E = E.merge(C[["event_id", "research_class"]], on="event_id")
    R = E[(E.research_class == "PRIMARY") & E.is_primary].copy()
    P = pd.read_parquet(HERE / "placebo_events.parquet")
    P = P[P.event_type.isin(["FAILED_BREAKOUT", "FAILED_ACCEPTANCE"]) & ~P.contam_interval].copy()
    nq_a, nq_b = B.load_nq()
    pr = {}
    for seg, df in (("2010-2016", nq_a), ("2017-2021", nq_b)):
        Ss = B.build_sessions(df)
        for sess, g in R[R.segment == seg].groupby("session"):
            s = Ss[pd.Timestamp(sess)]
            for r in g.itertuples():
                pr[r.event_id] = pre_range(s["h"], s["l"], r.breach_idx, r.u30)
    R["pre_range30_u30"] = R.event_id.map(pr)
    cut = R.pre_range30_u30.quantile([1 / 3, 2 / 3]).values
    for X in (R, P):
        X["hour"] = (570 + X.breach_idx) // 60
        X["terc"] = np.searchsorted(cut, X.pre_range30_u30.values)
        X["stratum"] = X.segment + "|" + X.side.astype(str) + "|" + X.hour.astype(str) + "|" + X.terc.astype(str)
    pc = P.stratum.value_counts()
    rc = R.stratum.value_counts()
    sup = R.stratum.map(pc).fillna(0) >= 10
    w = (P.stratum.map(rc) / P.stratum.map(pc)).fillna(0).values
    keep = R[sup]
    covs = {"u30": "u30", "pre_range30_u30": "pre_range30_u30", "penetration_u30": "penetration_u30",
            "bars_breach_to_event": "bars_breach_to_event", "breach_minute": "breach_idx", "prior_touch_count": "prior_touch_count"}
    res = dict(real_primary_rows=int(len(R)), clean_placebo_primary_rows=int(len(P)), strata_real=int(R.stratum.nunique()),
               strata_placebo=int(P.stratum.nunique()), real_share_with_ge10_placebo=float(sup.mean()),
               real_rows_in_support=int(sup.sum()), tercile_cuts=[float(x) for x in cut],
               smd_raw={k: S.smd(R[c].astype(float), P[c].astype(float)) for k, c in covs.items()},
               smd_reweighted={k: wsmd(R[c].astype(float), P[c].astype(float), w) for k, c in covs.items()},
               smd_reweighted_support_only={})
    Ps = P[P.stratum.isin(set(keep.stratum))]
    ws = (Ps.stratum.map(keep.stratum.value_counts()) / Ps.stratum.map(pc)).values
    res["smd_reweighted_support_only"] = {k: wsmd(keep[c].astype(float), Ps[c].astype(float), ws) for k, c in covs.items()}
    res["log1p_tv_beyond"] = dict(raw=S.smd(np.log1p(R.tv_beyond), np.log1p(P.tv_beyond)),
                                  reweighted_support_only=wsmd(np.log1p(keep.tv_beyond), np.log1p(Ps.tv_beyond), ws))
    res["effective_placebo_weight_n"] = float(ws.sum() ** 2 / (ws ** 2).sum())
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
