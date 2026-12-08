"""Unified trade-level research store.

One row per trade, same schema for every family. Adapters recover trades from stored files or regenerate them with
the family's FROZEN code; nothing is re-optimised. Each adapter has an integrity check that must reproduce the
family's already-published aggregates exactly; a mismatch is reported, never silently fixed.

Columns
  family, variant, trade_id, session_date, entry_min (minutes after 09:30 ET), exit_min, entry_ts, exit_ts,
  direction (+1/-1), entry_px, exit_px, gross_pts, cost_pts, net_pts, net_R, risk_pts, exit_reason,
  data_source, split, code_ref, cost_basis
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import guard

ROOT = guard.ROOT
TM = ROOT / "research/two_model"
TICK = 0.25
STRESS_EXTRA_PTS = 1.30 - 0.725          # stress minus base round-trip cost (programme cost model)
COLUMNS = ["family", "variant", "trade_id", "session_date", "entry_min", "exit_min", "entry_ts", "exit_ts", "direction",
           "entry_px", "exit_px", "gross_pts", "cost_pts", "net_pts", "net_R", "risk_pts", "exit_reason",
           "data_source", "split", "code_ref", "cost_basis"]


def _ts(date, minute):
    return pd.Timestamp(date) + pd.Timedelta(minutes=570 + int(minute))


def _finish(df: pd.DataFrame) -> pd.DataFrame:
    df["entry_ts"] = [_ts(d, k) for d, k in zip(df.session_date, df.entry_min)]
    df["exit_ts"] = [_ts(d, k) for d, k in zip(df.session_date, df.exit_min)]
    guard.assert_dev_dates(df.session_date, "trade store")
    return df[COLUMNS].reset_index(drop=True)


# ---------------------------------------------------------------- EX1 (CME): regenerate per trade with frozen code
def _ex1_module():
    for p in (TM / "src", TM / "regime"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import ex1  # noqa: E402  (frozen at 9961f71)
    return ex1


def ex1_trades():
    """Per-trade rows for S1-S4 (and nothing else) by calling EX1's frozen trade functions on the CME DEV grid.
    The frozen fill function is wrapped only to record each trade's entry bar and direction."""
    ex1 = _ex1_module()
    m = guard.cme_market_dev()
    sidx, f, _ = ex1.build_sample(m)
    rec = []
    orig = ex1.fill_trade

    def recording(O, H, L, SPK, k, d, exit_k, **kw):
        out = orig(O, H, L, SPK, k, d, exit_k, **kw)
        rec.append((k, d, O[k] + d * TICK))
        return out
    ex1.fill_trade = recording
    rows = []
    try:
        for s in sidx:
            O, H, L, C, SPK, VW = m.O[s], m.H[s], m.L[s], m.C[s], m.SPK[s].astype(int), m.VWAP[s]
            pclose, rng, rv = m.C[s - 1, -1], m.med20_range[s], f.at[s, "rv20"]
            date = str(m.days[s].date())
            for name, fn in (("S1", lambda: ex1.s1_trades(O, H, L, C, SPK)),
                             ("S2", lambda: ex1.s2_trades(O, H, L, C, SPK, pclose, rv)),
                             ("S3", lambda: ex1.s3_trades(O, H, L, C, SPK, VW, rng)),
                             ("S4", lambda: ex1.s4_trades(O, H, L, C, SPK, pclose, rng))):
                rec.clear()
                trs = fn()
                for i, (t, (k, d, e)) in enumerate(zip(trs, rec)):
                    net, cost, xk, why, R = t
                    rows.append(dict(family="EX1", variant=name, trade_id=f"EX1-{name}-{date}-{i}", session_date=date,
                                     entry_min=int(k), exit_min=int(xk), direction=int(d), entry_px=float(e),
                                     exit_px=float(e + d * (net + ex1.COMM)), gross_pts=float(net + cost),
                                     cost_pts=float(cost), net_pts=float(net), net_R=float(net / R), risk_pts=float(R),
                                     exit_reason=why, data_source="Databento GLBX.MDP3 NQ.c.0 ohlcv-1m (CME)", split="DEV",
                                     code_ref="research/two_model/regime/ex1.py@9961f71", cost_basis="EX1 frozen cost model"))
    finally:
        ex1.fill_trade = orig
    return _finish(pd.DataFrame(rows))


def ex1_integrity(t: pd.DataFrame) -> dict:
    """Per-session aggregates of the regenerated trades must equal ex1_daily_outcomes.csv exactly."""
    Y = guard.read_csv(TM / "regime/ex1_daily_outcomes.csv", date_col="date")
    out = {}
    for s in ("S1", "S2", "S3", "S4"):
        g = t[t.variant == s].groupby("session_date").agg(pts=("net_pts", "sum"), R=("net_R", "sum"), n=("net_pts", "size"),
                                                          cost=("cost_pts", "sum"), win=("net_pts", lambda x: int((x > 0).sum())))
        y = Y.set_index("date")[[f"{s}_pts", f"{s}_R", f"{s}_n", f"{s}_cost", f"{s}_win"]]
        y.columns = ["pts", "R", "n", "cost", "win"]
        y = y[y.n > 0]
        g = g.reindex(y.index)
        ok = bool(np.allclose(g.values.astype(float), y.values.astype(float), atol=1e-9))
        out[s] = dict(trades=int(len(t[t.variant == s])), sessions=int(len(y)), exact_match=ok)
    return out


# ---------------------------------------------------------------- Model A / B (LSE): stored DEV rows
AB_STOP = {"A": 25.0, "B": 12.5}         # frozen bracket sizes (engine.simulate_a / simulate_b defaults used by run.py)


def ab_trades():
    m = guard.lse_market_dev()
    T = guard.ab_trades_dev()
    rows = []
    for v, t in T.items():
        S = AB_STOP[v[0]]
        for i, r in enumerate(t.itertuples(index=False)):
            date = str(m.days[r.s].date())
            e = float(m.O[r.s, r.k] + r.dir * TICK)
            rows.append(dict(family="FA" if v[0] == "A" else "FB", variant=v, trade_id=f"{v}-{date}-{i}", session_date=date,
                             entry_min=int(r.k), exit_min=int(r.exit_k), direction=int(r.dir), entry_px=e, exit_px=np.nan,
                             gross_pts=np.nan, cost_pts=np.nan, net_pts=float(r.r * S), net_R=float(r.r), risk_pts=S,
                             exit_reason=r.reason, data_source="LSE vendor 1m tape", split="DEV",
                             code_ref="research/two_model/src/run.py (results/trades_dev_val.pkl)",
                             cost_basis="engine.BASE (net R stored; gross not stored)"))
    return _finish(pd.DataFrame(rows))


def ab_integrity(t: pd.DataFrame) -> dict:
    res = json.load(open(guard.check_path(TM / "results/main_results.json")))["DEV"]
    out = {}
    for v, g in t.groupby("variant"):
        out[v] = dict(trades=int(len(g)), n_match=int(len(g)) == int(res[v]["n"]),
                      mean_R_match=bool(abs(g.net_R.mean() - res[v]["mean_r"]) < 1e-9))
    return out


# ---------------------------------------------------------------- ONZ, SDZ, E-ECON-0: stored CSV rows
def onz_trades():
    rows = []
    for pol in ("P1_first_break", "P2_second_break", "P3_retest_confirmation"):
        t = guard.read_csv(TM / f"onz/out/trades_{pol}__target_1.5R.csv")
        for i, r in enumerate(t.itertuples(index=False)):
            rows.append(dict(family="ONZ", variant=pol, trade_id=f"ONZ-{pol}-{i}", year=int(r.year), entry_px=float(r.entry),
                             exit_px=float(r.exit), net_pts=float(r.net_pts), net_R=float(r.net_R), risk_pts=float(r.risk_pts),
                             direction=1 if r.direction in (1, "up", "bull", "long") else -1, hold_min=float(r.hold_min),
                             exit_reason=r.reason, n_entry=int(r.n_entry)))
    return pd.DataFrame(rows)


def onz_integrity(t):
    R = json.load(open(guard.check_path(TM / "onz/out/onz_results.json")))["policies"]
    out = {}
    for pol, g in t.groupby("variant"):
        ref = R[f"{pol}__target_1.5R"]
        n_ref = ref.get("n", ref.get("net_pts", {}).get("n"))
        out[pol] = dict(trades=int(len(g)), n_match=n_ref == len(g) if n_ref is not None else None)
    return out


def load_or_build(name: str, builder, cache_dir: Path):
    p = cache_dir / f"{name}.parquet"
    if p.exists():
        return pd.read_parquet(p)
    df = builder()
    cache_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p, index=False)
    return df


# ---------------------------------------------------------------- CME grid with the E1-verified session rules (C2)
def cme_market_e1_rules():
    """CME DEV grid with the two session rules E1 applied before building its signals (e1/cme_rebuild.py):
    (1) a session whose prior session is on a different contract gets no prior-day levels (prev_ok False);
    (2) Databento-flagged degraded sessions are not tradeable."""
    from .environment import contract_change_sessions
    m = guard.cme_market_dev()
    chg = contract_change_sessions(pd.DatetimeIndex(m.days))
    m.prev_ok = m.prev_ok & ~chg
    m.tradeable = m.tradeable & m.prev_ok
    bad = {x["date"] for x in json.load(open(guard.check_path(TM / "e1/dev_degraded_days.json")))}
    m.tradeable = m.tradeable & ~np.array([str(d.date()) in bad for d in m.days])
    return m
