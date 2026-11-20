"""OIMSI-E0: descriptive calibration probe of implied-volatility walls (spec: OIMSI_E0_SPEC.md v1.0).

One run; write-once output. Inputs are already held: the frozen Stage 0 per-date implied quantities and the CME NQ
1-minute file used by MMF. Nothing is downloaded. EXPLORATORY / DESCRIPTIVE only.
Run from the repository root:  python3 -I research/oimsi/e0/oimsi_e0.py run
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "research/mbil"))
sys.path.insert(0, str(ROOT / "research/forecasting"))
from sui1 import guards as G  # noqa: E402  (frozen GMI-1 guard)
import mmf_data as MD  # noqa: E402  (frozen MMF data layer; imported unchanged)

STAGE0 = ROOT / "research/volatility_edge/stage0/stage0_results.json"
NQ_1016 = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")
OUT = HERE / "out"
FREEZE = HERE / "FREEZE_RECORD_OIMSI_E0.json"
KS = (1.0, 1.645, 1.96)
VARIANTS = {"V1_straddle": "v_bs", "V2_model_free": "v_mf", "V3_MMF_M4": "log_f_M4", "V4_MMF_M2": "log_f_M2"}
I0, I_FIRST, I_LAST = 30, 31, 389          # 10:00 bar (close = P0 at 10:01); window bars 10:01..15:59
MAX_IMPUTED = 30


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def gauss_terminal(k):
    return 2 * phi(k) - 1


def gauss_notouch(k, terms=200):
    return 4 / math.pi * sum((-1) ** n / (2 * n + 1) * math.exp(-((2 * n + 1) ** 2) * math.pi ** 2 / (8 * k * k))
                             for n in range(terms))


def wilson(x, n, z=1.96):
    if n == 0:
        return [None, None]
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def load_market():
    import databento as db
    df = db.DBNStore.from_file(str(G.refuse(NQ_1016))).to_df(map_symbols=True).reset_index()
    df = df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "open", "high", "low", "close", "volume"]]
    assert df.ts.max() < pd.Timestamp("2017-01-01", tz="UTC")
    G.assert_before_2022(df.ts.values.astype("int64"))
    m, _, _ = MD.build_market(df)
    return m


def per_date_paths(m, dates):
    days = pd.DatetimeIndex(m.days)
    pos = {d.date().isoformat(): i for i, d in enumerate(days)}
    rows, excluded = [], []
    for d in dates:
        i = pos.get(d)
        if i is None:
            excluded.append((d, "not in NQ grid"))
            continue
        imputed = int((m.V[i, I_FIRST:I_LAST + 1] == 0).sum())
        if imputed > MAX_IMPUTED:
            excluded.append((d, f"{imputed} flat-filled minutes"))
            continue
        p0 = float(m.C[i, I0])
        hi = float(np.max(m.H[i, I_FIRST:I_LAST + 1]))
        lo = float(np.min(m.L[i, I_FIRST:I_LAST + 1]))
        c = m.C[i, I0:I_LAST + 1].astype(float)
        rows.append(dict(date=d, p0=p0, r_T=math.log(float(m.C[i, I_LAST]) / p0), up=math.log(hi / p0), dn=math.log(lo / p0),
                         rv=float(np.sum(np.diff(np.log(c)) ** 2)), imputed=imputed,
                         hi_path=np.log(m.H[i, I_FIRST:I_LAST + 1].astype(float) / p0),
                         lo_path=np.log(m.L[i, I_FIRST:I_LAST + 1].astype(float) / p0)))
    return rows, excluded


def summarise(rows, s_of):
    out = {}
    s = np.array([s_of(r) for r in rows])
    rT = np.array([r["r_T"] for r in rows])
    up = np.array([r["up"] for r in rows])
    dn = np.array([r["dn"] for r in rows])
    n = len(rows)
    out["variance_ratio_RV_over_v"] = dict(median=round(float(np.median(np.array([r["rv"] for r in rows]) / s ** 2)), 4),
                                           mean=round(float(np.mean(np.array([r["rv"] for r in rows]) / s ** 2)), 4))
    for k in KS:
        term = np.abs(rT) < k * s
        tu, tl = up >= k * s, dn <= -k * s
        either, both = tu | tl, tu & tl
        notouch = ~either
        ov_u = ((up - k * s) / s)[tu]
        ov_l = ((-dn - k * s) / s)[tl]
        ov = np.r_[ov_u, ov_l]
        ft = []
        for r, si in zip(rows, s):
            hit = np.where((r["hi_path"] >= k * si) | (r["lo_path"] <= -k * si))[0]
            if hit.size:
                ft.append(int(hit[0]))
        x = dict(n=n,
                 terminal_containment=dict(p=round(float(term.mean()), 4), ci95=wilson(int(term.sum()), n), gaussian=round(gauss_terminal(k), 4)),
                 never_touch_containment=dict(p=round(float(notouch.mean()), 4), ci95=wilson(int(notouch.sum()), n), gaussian=round(gauss_notouch(k), 4)),
                 touch_upper=round(float(tu.mean()), 4), touch_lower=round(float(tl.mean()), 4),
                 touch_either=dict(p=round(float(either.mean()), 4), ci95=wilson(int(either.sum()), n)),
                 touch_both=round(float(both.mean()), 4),
                 terminal_inside_given_touch=dict(n=int(either.sum()), p=(round(float(term[either].mean()), 4) if either.any() else None)),
                 overshoot_s_units=dict(n=int(ov.size), median=(round(float(np.median(ov)), 4) if ov.size else None),
                                        p90=(round(float(np.quantile(ov, 0.9)), 4) if ov.size else None),
                                        max=(round(float(ov.max()), 4) if ov.size else None)),
                 first_touch_minutes_after_1001_median=(float(np.median(ft)) if ft else None))
        out[f"k={k}"] = x
    return out


def run():
    OUT.mkdir(exist_ok=True)
    target = OUT / "oimsi_e0_results.json"
    if target.exists():
        raise SystemExit("REFUSED: write-once output already exists")
    frz = json.loads(FREEZE.read_text())
    for rel, h in frz["files"].items():
        if sha(ROOT / rel) != h:
            raise SystemExit(f"REFUSED: {rel} differs from the freeze record")
    if sha(NQ_1016) != frz["inputs"]["NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst"]:
        raise SystemExit("REFUSED: NQ input hash differs")
    per = json.loads(STAGE0.read_text())["per_date"]
    assert len(per) == 107
    m = load_market()
    rows, excluded = per_date_paths(m, [p["date"] for p in per])
    byd = {p["date"]: p for p in per}

    def s_fn(key):
        if key.startswith("log_"):
            return lambda r: math.sqrt(math.exp(byd[r["date"]][key]))
        return lambda r: math.sqrt(byd[r["date"]][key])

    res = dict(spec="OIMSI_E0_SPEC.md v1.0", label="EXPLORATORY / DESCRIPTIVE", n_input=len(per), n_used=len(rows),
               excluded=excluded, imputed_minutes_total=int(sum(r["imputed"] for r in rows)),
               variants={v: summarise(rows, s_fn(key)) for v, key in VARIANTS.items()},
               notes=["QQQ-implied scale applied to NQ front-future log returns (disclosed approximation)",
                      "No predictive, NQ/ES-value or trading claim; no reversal profitability; k predeclared"])
    target.write_bytes(json.dumps(res, indent=1).encode())
    print(json.dumps({v: {k: (x[k]["terminal_containment"]["p"], x[k]["never_touch_containment"]["p"])
                          for k in x if k.startswith("k=")} for v, x in res["variants"].items()}, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    else:
        print(__doc__)
