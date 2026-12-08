"""C2 end-to-end integration test (added with the 2026-11-12 defect fix).

Uses the frozen BV2-VA sequencer on the guarded LSE DEV slice, whose outcomes are ALREADY PUBLISHED (V2 results), to
check (1) the R0 reproduction, (2) the new trade_id / exit_reason fields, (3) that every pre-existing field equals the
frozen construction. Then replaces all P&L with synthetic noise plus one planted effect and runs the complete C2
analysis path, including the winner/loser investigator. No CME (C2) outcome is computed here.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_pilots as RP  # noqa: E402
from cee import environment as E, guard, ledger as LG  # noqa: E402


@pytest.fixture(scope="module")
def lse():
    return RP.c2_trades(guard.lse_market_dev())


def frozen_rows(trades_by_variant):
    """The frozen fccb4f1 row construction, verbatim (frozen/run_pilots_fccb4f1.py, c2())."""
    rows = []
    for v, t in trades_by_variant.items():
        for i, r in enumerate(t.itertuples(index=False)):
            rows.append(dict(variant=v, session_date=r.session_date, entry_min=int(r.k), net_R=float(r.r), net_pts=float(r.r * 12.5),
                             direction=int(r.dir), entry_px=np.nan, exit_px=np.nan, entry_ts=pd.Timestamp(r.session_date) + pd.Timedelta(minutes=570 + int(r.k))))
    return pd.DataFrame(rows)


def test_r0_lse_reproduction_still_exact(lse):
    V = json.load(open(guard.ROOT / "research/two_model/results/v2_results.json"))["DEV"]
    for v, t in lse.items():
        assert len(t) == V[v]["n"] and abs(t.r.mean() - V[v]["mean_r"]) < 1e-9, v


def test_new_fields_unique_stable_and_faithful(lse):
    T = RP.c2_trade_rows(lse)
    assert not T.trade_id.duplicated().any()
    assert T.trade_id.tolist() == RP.c2_trade_rows(lse).trade_id.tolist()              # stable
    T2 = RP.c2_trade_rows(RP.c2_trades(guard.lse_market_dev()))
    assert T.trade_id.tolist() == T2.trade_id.tolist()                                 # stable across regeneration
    seq_reason = pd.concat([t.reason for t in lse.values()], ignore_index=True)
    assert (T.exit_reason.values == seq_reason.values).all()                          # copied from execution records
    F = frozen_rows(lse)
    for c in F.columns:                                                                 # nothing else changed
        pd.testing.assert_series_equal(T[c].reset_index(drop=True), F[c], check_names=False)
    assert set(T.exit_reason) <= {"stop", "partial+stop", "partial+runner", "partial+be", "partial+time", "time",
                                  "main", "be", "partial+main"} | set(seq_reason)


def test_full_c2_path_on_synthetic_pnl(lse, tmp_path):
    env = E.build()
    T = RP.c2_trade_rows(lse)
    T = T[T.session_date.isin(env.index)].reset_index(drop=True)
    rng = np.random.default_rng(1)
    T["net_R"] = rng.normal(0, 1.586, len(T))
    cond = RP.in_range(env, "open_vs_va", 0.0, 1.0)                                    # plant on C2-a
    on = T.session_date.map(cond).fillna(0).astype(bool)
    T.loc[on, "net_R"] += 0.9
    T["net_pts"] = T.net_R * 12.5
    m = guard.lse_market_dev()
    el = pd.Index(sorted(str(d.date()) for d, ok in zip(m.days, m.tradeable) if ok)).intersection(env.index)
    lg = LG.Ledger(tmp_path / "ledger.csv")
    res = RP.analyse("FB-SYNTH", T, RP.C2_CONDITIONS, lambda s: el, env, lg, {f"p{i}": 0.5 for i in range(14)}, "synthetic")
    A = res["A_prespecified"]
    assert len(A) == 5 and res["multiplicity"] == dict(m_pilot=5, m_family=19)
    assert A["C2-a"]["holm_family"] < 0.05
    assert all(A[k]["evidence_level"] != "SUPPORTED_MECHANISM_DEV" for k in ("C2-c", "C2-d"))
    inv = res["investigation"]["BV2-VA-4R"]
    assert {"trade_id", "exit_reason"} <= set(inv["extremes"]["winners"][0])
    assert inv["winners_vs_losers"] and "periods_60" in inv and inv["drift"] == {"available": False}
    roles = pd.Series([r["role"] for r in lg.rows]).value_counts().to_dict()
    assert roles["PRESPECIFIED"] == 5 and roles["EXPLORATORY"] > 10
