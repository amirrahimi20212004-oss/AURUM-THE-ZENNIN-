"""Conditional-edge programme, Phase 1 audit: structural inventory of every Aurum experiment's recoverable records.

STRUCTURAL ONLY. This script reads row counts, columns, date coverage and hashes. It computes no P&L, no mean, no
conditional statistic. Protected periods (VAL 2022-2023, holdout 2024-2026) are never opened: files that hold them are
listed by name and size only.

Run: python audit_inventory.py  ->  audit_inventory.json
"""
from __future__ import annotations

import csv
import hashlib
import json
import pickle
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = Path("/home/user/aurum_data")
TM = ROOT / "research/two_model"

# Recoverability classes
T = "TRADE_LEVEL_STORED"          # per-trade (or per-signal / per-day) outcome rows are on disk
R = "REGENERABLE"                 # frozen code + held data reproduce trade rows deterministically; not stored as rows
F = "FORECAST_LEVEL_STORED"       # per-decision forecast records on disk
A = "AGGREGATE_ONLY"              # only summary statistics survive
N = "NOT_RUN"                     # designed, blocked, or not executed: no outcomes exist

FAMILIES = [
    # family, experiments, class, artifacts, data source, splits whose outcomes were computed, notes
    dict(family="FA (Model A: sweep-and-reclaim)", experiments=["A1", "A2", "A3", "A4"], cls=T,
         artifacts=["research/two_model/results/trades_dev_val.pkl"], source="LSE vendor 1m tape (NASDAQ100 futures)",
         outcomes_seen=["DEV", "VAL (aggregate)"],
         notes="rows: session index s, bar index k, dir, R, exit bar, reason; timestamps via the LSE market grid; "
               "LSE tape differs from CME (E1-D0: 69% of CME prints; >1 tick on 9.5% of minutes)"),
    dict(family="FA blocked", experiments=["A5"], cls=N, artifacts=[], source="options OI (not held)", outcomes_seen=[], notes=""),
    dict(family="FB (Model B: value area / levels)", experiments=["B-A", "B-B", "B-Bt", "B-E", "B-F"], cls=T,
         artifacts=["research/two_model/results/trades_dev_val.pkl", "research/two_model/e1/cme_dev_bv2va_signals.csv"],
         source="LSE vendor 1m tape; BV2-VA signals rebuilt on CME DEV bars (no CME outcomes computed)",
         outcomes_seen=["DEV", "VAL (aggregate)"], notes="largest trade sets in the programme"),
    dict(family="Interview reconstruction", experiments=["A-INT", "B-INT"], cls=N, artifacts=[], source="interview transcript (absent)", outcomes_seen=[], notes="blocked: data + specification"),
    dict(family="FB blocked", experiments=["B-C", "B-D"], cls=N, artifacts=[], source="OI / L3 (not held)", outcomes_seen=[], notes=""),
    dict(family="N1 (A/B re-runs, revised execution)", experiments=["N1-A1", "N1-A2", "N1-A3", "N1-A4", "N1-B-A", "N1-B-B", "N1-B-Bt", "N1-B-E", "N1-B-F"],
         cls=R, artifacts=["research/two_model/results/n1_results.json", "research/two_model/src/n1.py"], source="LSE 1m",
         outcomes_seen=["DEV", "VAL (aggregate)"], notes="aggregates stored; rows regenerable from src/n1.py"),
    dict(family="V2 (A/B skeleton variants)", experiments=["AV2-S", "AV2-SD", "BV2-VA-4R", "BV2-VA-VW", "BV2-PD-4R", "BV2-PD-VW"],
         cls=R, artifacts=["research/two_model/results/v2_results.json", "research/two_model/src/v2.py"], source="LSE 1m",
         outcomes_seen=["DEV", "VAL (aggregate)"], notes="aggregates stored; rows regenerable from src/v2.py"),
    dict(family="L1 / P2 / P1 / X1 / P8 (premise, prop, execution checks)", experiments=["L1", "P2", "P1", "X1", "P8-F1", "P8-F2"],
         cls=A, artifacts=["research/two_model/results/p2_results.json", "research/two_model/results/prop_lifecycle.json",
                           "research/two_model/results/execution_sensitivity.json"], source="LSE 1m",
         outcomes_seen=["DEV", "VAL"], notes="not strategies with a conditional question; excluded"),
    dict(family="EX1 (intraday S1-S4 + regime selector)", experiments=["EX1"], cls=T,
         artifacts=["research/two_model/regime/ex1_daily_outcomes.csv", "research/two_model/regime/features_dev.csv"],
         source="Databento GLBX.MDP3 NQ.c.0 ohlcv-1m DEV (CME)", outcomes_seen=["DEV (walk-forward OOS 2019-2021)"],
         notes="per-session net pts / R / trade count / cost per strategy; 13 ex-ante features with decision times; "
               "VAL 2022-2023 reserved and unused for this family"),
    dict(family="SDZ (RTH supply/demand zones)", experiments=["SDZ-PRIMARY", "SDZ-LOOSE-POSTHOC"], cls=T,
         artifacts=["research/two_model/sdz/out/trades_T1.csv", "research/two_model/sdz/out_loose_posthoc/trades_T1.csv",
                    "research/two_model/sdz/out_loose_posthoc/primary_breaks.csv"], source="CME DEV 1m RTH",
         outcomes_seen=["DEV"], notes="primary n = 7-10 trades: too small for conditional work"),
    dict(family="ONZ (overnight zones)", experiments=["ONZ-SEQ", "ONZ-P1", "ONZ-P2", "ONZ-P3"], cls=T,
         artifacts=["research/two_model/onz/out/signals.csv", "research/two_model/onz/out/events.csv",
                    "research/two_model/onz/out/trades_P1_first_break__target_1.5R.csv", "research/two_model/onz/out/matched_controls.csv"],
         source="CME DEV 1m full session", outcomes_seen=["DEV"],
         notes="CLOSED by owner 2026-11-11: no further variants or validation spend without a new economic hypothesis"),
    dict(family="MECH-OF / E1 (order-flow absorption)", experiments=["OF-F0", "OF-F1", "E1-P0", "E1-D0", "E1-R1", "E1-IE", "E1-S1", "F1-v1.3"],
         cls=T, artifacts=["research/two_model/e1/stage1_features.csv", "research/two_model/e1/pilot_features.csv",
                           "research/two_model/e1/stage1_results.json"], source="Databento mbp-1 pieces + CME 1m",
         outcomes_seen=["DEV stage 1 (119 sessions)"],
         notes="681 signals with absorption features; stage 1 interim only; held mbp-1 pieces include 2022-2023 files (protected)"),
    dict(family="MECH-OF designed", experiments=["OF-F2", "OF-F3"], cls=N, artifacts=[], source="tbbo/trades (not bought)", outcomes_seen=[], notes=""),
    dict(family="MECH-INFO (OFI)", experiments=["MD-F1", "MD-F2", "E-ECON-0"], cls=T,
         artifacts=["research/two_model/mech/econ0_trades_base_kappa0.0.csv"], source="20 held mbp-1 DEV sessions",
         outcomes_seen=["DEV (20 sessions)"], notes="159 trades in 20 sessions; closed: economically non-viable"),
    dict(family="MECH-INFO / MECH-OPT designed", experiments=["MD-F3", "O1", "O2", "O3"], cls=N, artifacts=[], source="-", outcomes_seen=[], notes=""),
    dict(family="M-R1 replay", experiments=["MR1-DEMO"], cls=F,
         artifacts=["research/market_intelligence/mr1_output/run4_frozen_v0.3/decisions.jsonl"], source="CME DEV",
         outcomes_seen=["DEV (21 demo decisions)"], notes="mechanics demonstration; no predictive claim"),
    dict(family="M-R2", experiments=["MR2-H1", "MR2-H2", "MR2-H3"], cls=N,
         artifacts=["research/market_intelligence/mr2/out_synth/predictions.jsonl"], source="2010-2016 hourly (not bought)",
         outcomes_seen=[], notes="synthetic pipeline output only"),
    dict(family="Academic pilot (AP)", experiments=["AP-H02a", "AP-H04", "AP-H05", "AP-H08a", "AP-H08b", "AP-H09", "AP-H15a",
                                                    "AP-H15b", "AP-H16a", "AP-H16b", "AP-H20", "AP-H23"],
         cls=R, artifacts=["research/academic/pilot/repro.py", "research/academic/pilot/pilot_results.json"],
         source="CME DEV 1m full session (onz grid)", outcomes_seen=["DEV"],
         notes="per-day rows regenerable from frozen repro.py (frozen 474da11); by-condition summaries already printed"),
]

PROTECTED_FILES = [  # held locally, never opened by this programme without an owner unlock
    DATA / "raw/NQ_1m_2022_2026.parquet",
    TM / "e1/e1_val_exact_windows.csv",
]


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def describe(path: str) -> dict:
    p = ROOT / path
    out = dict(path=path, exists=p.exists())
    if not p.exists():
        return out
    out.update(bytes=p.stat().st_size, sha256=sha(p))
    if p.suffix == ".csv":
        df = pd.read_csv(p, nrows=0)
        out["columns"] = list(df.columns)
        cols = [c for c in ("date", "year", "day") if c in df.columns]
        n = sum(1 for _ in open(p)) - 1
        out["rows"] = n
        if cols:
            s = pd.read_csv(p, usecols=[cols[0]])[cols[0]].astype(str)
            out["coverage"] = [s.min(), s.max()]
    elif p.suffix == ".pkl":
        d = pickle.load(open(p, "rb"))
        out["tables"] = {f"{k[0]}/{k[1]}": int(len(v)) for k, v in d.items()}   # VAL tables: row counts only; no value is inspected
        out["columns"] = list(next(iter(d.values())).columns)
    return out


def main():
    reg = {r["experiment_id"]: r for r in csv.DictReader(open(TM / "EXPERIMENT_REGISTRY.csv"))}
    listed = {e for f in FAMILIES for e in f["experiments"]}
    missing = sorted(set(reg) - listed)
    fams = []
    for f in FAMILIES:
        fams.append(dict(f, artifacts=[describe(a) for a in f["artifacts"]],
                         registry_status={e: reg[e]["status"] for e in f["experiments"] if e in reg}))
    mbp = sorted((DATA / "databento/mbp-1").glob("*.dbn.zst"))
    prot_mbp = [p.name for p in mbp if p.name.split("_")[3][:4] >= "2022"]
    counts = {}
    for f in FAMILIES:
        counts[f["cls"]] = counts.get(f["cls"], 0) + len(f["experiments"])
    out = dict(
        generated="2026-11-12", structural_only=True, registry_rows=len(reg), registry_rows_unclassified=missing,
        experiments_by_class=counts, families=fams,
        protected_data_present_locally=dict(
            files=[dict(path=str(p), exists=p.exists(), bytes=p.stat().st_size if p.exists() else None) for p in PROTECTED_FILES],
            mbp1_pieces_2022_or_later=prot_mbp,
            trades_pkl_VAL_tables="research/two_model/results/trades_dev_val.pkl keys ('VAL', *): row counts only, no values inspected",
            rule="the conditional engine must refuse any row dated 2022-01-01 or later and any file in this list"),
    )
    json.dump(out, open(HERE / "audit_inventory.json", "w"), indent=1)
    print(json.dumps(counts), "unclassified:", missing, "protected mbp-1 pieces:", len(prot_mbp))


if __name__ == "__main__":
    main()
