"""Gated, BILLABLE Databento download for E1. Will not run without an owner approval file.

Gate (all must pass, else nothing is requested):
1. e1/APPROVAL.json exists, written only after the owner's explicit approval of a quoted request, with
   {"request": "pilot"|"dev"|"val"|"dev_missing"|"stage1", "schema": ..., "max_usd": ..., "windows_sha256": ..., "approved_utc": ..., "statement": ...}
2. The SHA-256 of the window file equals the approved one (the exact quoted windows, nothing else).
3. No window falls in the HOLDOUT split (2024-01-01..2026-11-06).
4. A fresh free re-quote of the windows still to be fetched is <= max_usd.
Windows already on disk are skipped (no re-billing); the full request excludes pilot windows already fetched.
Auth is proxy-injected; the key below is a placeholder that the proxy overwrites.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from dbquote import call

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento")
FILES = {"pilot": HERE / "e1_pilot_exact_windows.csv", "dev": HERE / "e1_dev_exact_windows.csv",
         "val": HERE / "e1_val_exact_windows.csv",  # staged design, E1_SPEC v1.2
         "dev_missing": HERE / "final_missing_pieces.csv",
         "stage1": HERE / "e1_stage1_pieces.csv"}  # sequential plan stage 1 (E1_SEQUENTIAL_PLAN.md)  # E1 v1.3.1: CME-signal DEV windows minus held pilot data


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def out_path(schema, s, start):
    return RAW / schema / f"NQ_{schema}_{s}_{pd.Timestamp(start).strftime('%Y%m%dT%H%M')}.dbn.zst"


def main():
    ap = HERE / "APPROVAL.json"
    if not ap.exists():
        sys.exit("REFUSED: no APPROVAL.json (owner has not approved a quoted request)")
    a = json.loads(ap.read_text())
    wf = FILES[a["request"]]
    if sha(wf) != a["windows_sha256"]:
        sys.exit("REFUSED: window file differs from the approved quote")
    w = pd.read_csv(wf)
    if (w.split == "HOLDOUT").any() or not w.split.isin(["DEV", "VAL"]).all():
        sys.exit("REFUSED: holdout or unknown split in request")
    todo = [r for r in w.itertuples() if not out_path(a["schema"], r.s, r.start).exists()]
    p = lambda r: dict(dataset="GLBX.MDP3", start=pd.Timestamp(r.start).isoformat(), end=pd.Timestamp(r.end).isoformat(),
                       symbols="NQ.c.0", schema=a["schema"], stype_in="continuous", stype_out="instrument_id")
    requote = sum(float(call("get_cost", **p(r))) for r in todo)
    print(f"re-quote for {len(todo)} windows: ${requote:.4f} (cap ${a['max_usd']:.2f})", flush=True)
    if requote > a["max_usd"]:
        sys.exit("REFUSED: re-quote exceeds the approved cap")
    import databento as db
    client = db.Historical("proxy-injected")
    spent = 0.0
    for r in todo:
        o = out_path(a["schema"], r.s, r.start)
        o.parent.mkdir(parents=True, exist_ok=True)
        client.timeseries.get_range(path=str(o), **{k: v for k, v in p(r).items() if k != "stype_out"})
        spent += float(call("get_cost", **p(r)))
        print(f"fetched {o.name}  cumulative quoted ${spent:.4f}", flush=True)
    print("FETCH DONE", flush=True)


if __name__ == "__main__":
    main()
