"""End-to-end smoke test of the frozen pilot analysis on SYNTHETIC outcomes.

The real environment, real trade timestamps and real eligibility are used; every P&L value is replaced by synthetic
noise (plus one planted effect), so no real conditional outcome is computed. Checks that the frozen code runs, that
the ledger records every condition, that the planted effect is graded and that null conditions are not.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_pilots as RP  # noqa: E402
from cee import environment as E, ledger as LG, store as ST  # noqa: E402


def test_c1_analysis_runs_on_synthetic_outcomes(tmp_path, monkeypatch):
    env = E.build()
    t = ST.ex1_trades()
    rng = np.random.default_rng(0)
    t = t.assign(net_pts=rng.normal(0, 30, len(t)), exit_px=np.nan)          # real P&L discarded
    c = RP.causal_tercile(env, "or_drive", "high", "abs")                  # plant: S2 +25 pts when |or_drive| high
    on = t.session_date.map(c).fillna(0).astype(bool) & (t.variant == "S2")
    t.loc[on, "net_pts"] += 25.0
    lg = LG.Ledger(tmp_path / "ledger.csv")
    res = RP.analyse("EX1-SYNTH", t, RP.C1_CONDITIONS, RP.c1_eligible, env, lg, {}, "synthetic")
    A = res["A_prespecified"]
    assert len(A) == 16 and res["multiplicity"]["m_pilot"] == 16
    assert A["C1-S2-b"]["holm_family"] < 0.05 and A["C1-S2-b"]["evidence_level"] in ("PLAUSIBLE_MECHANISM", "SUPPORTED_MECHANISM_DEV")
    nulls = [k for k in A if k not in ("C1-S2-b", "C1-S2-d")]           # S2-d correlates with S2-b
    assert sum(A[k]["evidence_level"] == "SUPPORTED_MECHANISM_DEV" for k in nulls) == 0
    roles = pd.Series([r["role"] for r in lg.rows]).value_counts().to_dict()
    assert roles["PRESPECIFIED"] == 16 and roles["EXPLORATORY"] > 50
    for s in ("S1", "S2", "S3", "S4"):
        assert "winners_vs_losers" in res["investigation"][s]
        for v in res["B_exploratory"][s]["chrono_check_2020_2021"].values():
            assert v["evidence_level"] in ("NOT_SUPPORTED", "OBSERVED_CORRELATION")   # exploration is capped
