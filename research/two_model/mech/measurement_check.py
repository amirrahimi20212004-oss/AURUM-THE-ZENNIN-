"""Measurement-agreement check (no outcomes): can cheaper schemas reproduce event-level order-flow imbalance?

On held DEV mbp-1 windows only:
  OFI_evt  = Cont-Kukanov-Stoikov OFI summed over every top-of-book event in an interval (needs mbp-1)
  OFI_1s   = the same formula on 1-second BBO snapshots (what bbo-1s provides)
  TSV      = aggressor-signed traded volume (what the `trades` schema provides)
Agreement is measured by correlation across 10-s and 60-s intervals. No price change / return is used.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MBP = Path("/home/user/aurum_data/databento/mbp-1")


def ofi(bp, bs, ap, as_):
    e = (np.where(bp[1:] >= bp[:-1], bs[1:], 0) - np.where(bp[1:] <= bp[:-1], bs[:-1], 0)
         - np.where(ap[1:] <= ap[:-1], as_[1:], 0) + np.where(ap[1:] >= ap[:-1], as_[:-1], 0))
    return e.astype(float)


def one(f):
    a = db.DBNStore.from_file(str(f)).to_ndarray()
    ts = a["ts_recv"].astype("int64")
    bp, ap = a["bid_px_00"].astype("int64"), a["ask_px_00"].astype("int64")
    bs, as_ = a["bid_sz_00"].astype("int64"), a["ask_sz_00"].astype("int64")
    g = (bp > 0) & (ap > bp) & (ap < 10 ** 16)
    ts, bp, ap, bs, as_ = ts[g], bp[g], ap[g], bs[g], as_[g]
    act, side, sz = a["action"].astype("U1")[g], a["side"].astype("U1")[g], a["size"].astype("int64")[g]
    if len(ts) < 100:
        return None
    t0 = ts[0]
    sec = (ts - t0) // 1_000_000_000
    e = ofi(bp, bs, ap, as_)
    snap = pd.DataFrame({"sec": sec, "bp": bp, "bs": bs, "ap": ap, "as": as_}).groupby("sec").last()
    snap = snap.reindex(np.arange(sec.max() + 1)).ffill()
    es = ofi(*(snap[c].values for c in ("bp", "bs", "ap", "as")))
    tsv = np.where(act == "T", np.where(side == "B", sz, np.where(side == "A", -sz, 0)), 0).astype(float)
    out = {}
    for w in (10, 60):
        n = int(sec.max() // w)
        if n < 4:
            continue
        b_evt = np.bincount(sec[1:] // w, weights=e, minlength=n + 1)[:n]
        b_snp = np.bincount(np.arange(1, len(es) + 1) // w, weights=es, minlength=n + 1)[:n]
        b_tsv = np.bincount(sec // w, weights=tsv, minlength=n + 1)[:n]
        out[w] = (b_evt, b_snp, b_tsv)
    return out


def main():
    files = sorted(p for p in MBP.glob("*.dbn.zst") if int(re.search(r"_(\d{4})\d{4}T", p.name).group(1)) <= 2021)
    acc = {10: [], 60: []}
    for f in files:
        r = one(f)
        if r:
            for w, v in r.items():
                acc[w].append(np.vstack(v))
    res = {}
    for w, L in acc.items():
        X = np.hstack(L)
        c = np.corrcoef(X)
        res[f"{w}s"] = dict(intervals=int(X.shape[1]), corr_evt_vs_1s_snapshot=round(float(c[0, 1]), 3),
                            corr_evt_vs_signed_trades=round(float(c[0, 2]), 3), corr_1s_vs_signed_trades=round(float(c[1, 2]), 3))
    res["files"] = len(files)
    json.dump(res, open(HERE / "measurement_check.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
