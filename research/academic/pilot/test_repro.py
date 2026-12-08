"""Specification, leakage, no-edge and planted-edge tests for the academic pilot (synthetic data only).

Run: OMP_NUM_THREADS=1 python -m pytest -q test_repro.py
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import repro as R

NS = R.NS


def synth(G=700, seed=0, plant=None, seg_break=None, sd=0.0004):
    """Random-walk NQ-like grid: 1-minute log returns iid N(0, sd). plant(g, r) may add an edge in place."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0, sd, (G, NS))
    if plant:
        plant(r)
    lp = math.log(10000) + np.cumsum(r.ravel())
    C = np.exp(lp)
    O = np.r_[C[0], C[:-1]]
    days = pd.bdate_range("2017-01-02", periods=G)
    seg = np.zeros(G, int)
    if seg_break is not None:
        seg[seg_break:] = 1
    return SimpleNamespace(G=G, days=days.values, C=C, O=O, T=np.ones(G * NS, bool), seg=seg)


def cal_for(days, every=20, offset=5):
    d = pd.DatetimeIndex(days)
    return {"FOMC": list(d[offset::every * 2]), "NFP": list(d[offset + 3::every]), "CPI": list(d[offset + 9::every])}


# ---------------------------------------------------------------- specification
def test_slots():
    assert R.slot(18, 0) == 0 and R.slot(9, 30) == 930 and R.slot(16, 0) == 1320 and R.slot(2, 0) == 480
    g = synth(G=3)
    P = R.Prices(g)
    assert P.px_close(1, 16, 0) == P.C[1, 1319]            # last trade at 16:00 = close of the 15:59 bar
    assert P.px_open(1, 9, 30) == P.O[1, 930]


def test_h02a_signal_and_timing():
    P = R.Prices(synth(G=40, seed=1))
    D = R.daily_frame(P)
    t = R.h02a_rest_of_day(D)
    row = t.iloc[5]
    g = int(row.g)
    assert row.signal == pytest.approx(math.log(P.C[g, R.slot(15, 30) - 1] / P.C[g - 1, R.slot(16, 0) - 1]))
    assert row.entry_px == P.C[g, R.slot(15, 31) - 1]       # entry after the 15:30 signal is known
    assert row.gross_pts == pytest.approx(np.sign(row.signal) * (P.C[g, 1319] - row.entry_px))


def test_h08_window_and_h16_hour():
    P = R.Prices(synth(G=40, seed=2))
    D = R.daily_frame(P)
    d = R.h08_pre_announcement(D, [D.index[10]], 13, 45)
    r = d.loc[D.index[10]]
    g = int(r.g)
    assert r.start == P.C[g - 1, R.slot(13, 45) - 1] and r.event and d.event.sum() == 1
    h = R.h16_european_open(D).iloc[3]
    g = int(h.g)
    assert h.ret == pytest.approx(math.log(P.C[g, R.slot(3, 0) - 1] / P.C[g, R.slot(2, 0) - 1]))


def test_frac_weights():
    assert np.allclose(R.frac_weights(0.0, 4), [1, 0, 0, 0])
    assert np.allclose(R.frac_weights(1.0, 4), [1, -1, 0, 0])
    w = R.frac_weights(0.401, 5)
    assert w[1] == pytest.approx(-0.401) and w[2] == pytest.approx(-0.401 * 0.599 / 2)


def test_gph_recovers_white_noise_d():
    y = np.random.default_rng(3).normal(size=4000)
    assert abs(R.gph_d(y)) < 0.15


def test_garch_recovers_parameters():
    rng = np.random.default_rng(4)
    n, w, a, b = 4000, 1e-6, 0.08, 0.9
    h, r = np.empty(n), np.empty(n)
    h[0] = w / (1 - a - b)
    for t in range(n):
        if t:
            h[t] = w + a * r[t - 1] ** 2 + b * h[t - 1]
        r[t] = math.sqrt(h[t]) * rng.normal()
    _, par = R.garch_forecasts(r, n)
    assert abs(par[1] - a) < 0.04 and abs(par[2] - b) < 0.05


# ---------------------------------------------------------------- leakage
def test_no_return_spans_contract_change():
    P = R.Prices(synth(G=60, seed=5, seg_break=30))
    D = R.daily_frame(P)
    assert np.isnan(D.R.iloc[30]) and np.isnan(D.prev_c1600.iloc[30])
    assert D.index[30] not in R.h02a_rest_of_day(D).index


def test_prefix_invariance_daily_frame():
    """Perturbing prices after session k leaves every column of sessions < k unchanged (conditions included)."""
    base = synth(G=400, seed=6)
    pert = synth(G=400, seed=6)
    k = 300
    pert.C = pert.C.copy(); pert.O = pert.O.copy()
    pert.C[k * NS:] *= np.exp(np.random.default_rng(9).normal(0, 0.01, len(pert.C) - k * NS))
    pert.O[k * NS:] = pert.C[k * NS - 1:-1]
    a, b = R.daily_frame(R.Prices(base)), R.daily_frame(R.Prices(pert))
    pd.testing.assert_frame_equal(a.iloc[:k], b.iloc[:k])


def test_signal_unchanged_by_post_signal_prices():
    """H02a signal on day g does not change when prices after 15:30 on day g change."""
    base = synth(G=40, seed=7)
    pert = synth(G=40, seed=7)
    g = 20
    lo = g * NS + R.slot(15, 30)
    pert.C = pert.C.copy()
    pert.C[lo:(g + 1) * NS] *= 1.01
    a = R.h02a_rest_of_day(R.daily_frame(R.Prices(base)))
    b = R.h02a_rest_of_day(R.daily_frame(R.Prices(pert)))
    day = pd.Timestamp(pd.DatetimeIndex(base.days)[g])
    assert a.loc[day, "signal"] == b.loc[day, "signal"]


def test_volatility_forecasts_are_causal():
    rng = np.random.default_rng(8)
    y = np.cumsum(rng.normal(size=900)) * 0.01 + rng.normal(size=900)
    n_est, cut = 500, 650
    f1, _ = R.lm_forecasts(y, n_est, 0.4, k=300)
    y2 = y.copy(); y2[cut:] += 5
    f2, _ = R.lm_forecasts(y2, n_est, 0.4, k=300)
    assert np.allclose(f1[:cut + 1], f2[:cut + 1], equal_nan=True)     # forecast for t uses data up to t-1 only
    r = rng.normal(0, 0.01, 900)
    g1, _ = R.garch_forecasts(r, n_est)
    r2 = r.copy(); r2[cut:] *= 3
    g2, _ = R.garch_forecasts(r2, n_est)
    assert np.allclose(g1[:cut + 1], g2[:cut + 1], equal_nan=True)


def test_h20_and_trend_use_previous_month_only():
    P = R.Prices(synth(G=500, seed=10))
    D = R.daily_frame(P)
    m = R.h20_vol_managed(D)
    base = R.monthly(D)
    assert np.allclose(m.rv_prev.values, base.rv.shift(1).reindex(m.index).values)
    t = R.h04_h05_trend(D)
    assert np.allclose(t.pos_h04.dropna().values, np.sign(base.ret.rolling(12).sum()).shift(1).dropna().values)


# ---------------------------------------------------------------- no-edge and planted-edge (whole pipeline)
def run_pipeline(grid, cal, tmp_path):
    import run_pilot
    return run_pilot.main(grid=grid, out_path=tmp_path / "r.json", calendar=cal)


def test_no_edge_pipeline(tmp_path):
    g = synth(G=900, seed=11)
    out = run_pipeline(g, cal_for(g.days), tmp_path)
    for k in ("H02a", "H08a", "H09", "H15a", "H15b", "H16a", "H16b"):
        assert out["holm_pilot"][k] > 0.05, k
        assert out["verdict"][k] != "SUPPORTED_DEV", k
    r = out["results"]
    assert r["H16a"]["trades"]["net_base"]["est"] < 0                # costs make a no-edge hour unprofitable
    assert r["H02a"]["trades"]["gross_pts"]["lo"] < 0 < r["H02a"]["trades"]["gross_pts"]["hi"]


def test_planted_edges_are_found(tmp_path):
    days = pd.bdate_range("2017-01-02", periods=900)
    cal = cal_for(days.values)
    fomc = set(pd.DatetimeIndex(cal["FOMC"]))
    fidx = [i for i, d in enumerate(days) if d in fomc]

    def plant(r):
        r[:, R.slot(2, 0):R.slot(3, 0)] += 0.0004 / 60 * 4        # +4 bp per day in the 02:00-03:00 hour
        rest = r[:, :R.slot(15, 30)].sum(1)                         # same-session part of the rest-of-day signal
        r[:, R.slot(15, 31):R.slot(16, 0)] += np.sign(rest)[:, None] * 0.0015 / 29
        for i in fidx:                                              # +150 bp from 13:45 the day before to 13:45
            r[i - 1, R.slot(13, 45):] += 0.0075 / (NS - R.slot(13, 45))
            r[i, :R.slot(13, 45)] += 0.0075 / R.slot(13, 45)

    g = synth(G=900, seed=12, plant=plant)
    out = run_pipeline(g, cal, tmp_path)
    assert out["primary_p"]["H16a"] < 0.01 and out["verdict"]["H16a"] != "NEGATIVE"
    assert out["primary_p"]["H02a"] < 0.01
    assert out["primary_p"]["H08a"] < 0.01 and out["results"]["H08a"]["event_minus_other_bp"]["est"] > 80
