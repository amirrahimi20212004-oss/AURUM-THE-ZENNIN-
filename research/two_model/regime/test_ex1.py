"""Tests for ex1.py. Synthetic bars for execution rules; random synthetic outcomes for leakage tests
(no real EX1 outcome is computed here). Run: PYTHONPATH=../src python -m pytest -q test_ex1.py"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import ex1  # noqa: E402

T = 0.25
C = ex1.COMM
PKL = Path("/home/user/aurum_data/market_cme_dev.pkl")


def flat(n=390, p=100.0):
    O = np.full(n, p); H = O + 0.5; L = O - 0.5; Cl = O.copy(); S = np.zeros(n, int)
    return O, H, L, Cl, S


def test_entry_slippage_and_time_exit():
    O, H, L, Cl, S = flat()
    pnl, cost, x, why = ex1.fill_trade(O, H, L, S, 10, 1, 20)
    assert why == "time" and x == 20
    assert pnl == pytest.approx(-2 * T - C) and cost == pytest.approx(C + 2 * T)
    S[20] = 1
    pnl, *_ = ex1.fill_trade(O, H, L, S, 10, 1, 20)
    assert pnl == pytest.approx(-3 * T - C)


def test_stop_before_target_same_bar():
    O, H, L, Cl, S = flat()
    H[12], L[12] = 110, 90
    pnl, _, x, why = ex1.fill_trade(O, H, L, S, 10, 1, 50, stop=95, target=105)
    assert why == "stop" and x == 12
    assert pnl == pytest.approx((95 - T) - (100 + T) - C)


def test_gap_through_stop_fills_at_open_short():
    O, H, L, Cl, S = flat()
    O[15], H[15], L[15] = 120, 121, 119
    S[15] = 1
    pnl, _, x, why = ex1.fill_trade(O, H, L, S, 10, -1, 50, stop=105)
    assert why == "stop" and x == 15
    assert pnl == pytest.approx(-((120 + 2 * T) - (100 - T)) - C)


def test_limit_requires_one_tick_through():
    O, H, L, Cl, S = flat()
    H[13] = 102.0                     # touches 102 exactly: no fill
    H[14] = 102.25                    # trades through by one tick: fill at 102
    pnl, _, x, why = ex1.fill_trade(O, H, L, S, 10, 1, 50, target=102.0)
    assert why == "target" and x == 14
    assert pnl == pytest.approx(102 - (100 + T) - C)


def test_marketable_limit_fills_at_open():
    O, H, L, Cl, S = flat()
    pnl, _, x, why = ex1.fill_trade(O, H, L, S, 10, -1, 50, target=101.0)   # short, target above market
    assert why == "target" and x == 10
    assert pnl == pytest.approx(-T - C)


def test_dynamic_target_uses_prior_bar_value():
    O, H, L, Cl, S = flat()
    vw = np.full(390, 110.0)
    vw[19] = 100.5                    # resting during bar 20
    H[20] = 100.75
    pnl, _, x, why = ex1.fill_trade(O, H, L, S, 10, 1, 50, dyn_target=vw)
    assert why == "target" and x == 20 and pnl == pytest.approx(100.5 - 100.25 - C)


def test_s2_timing_and_sign():
    O, H, L, Cl, S = flat()
    Cl[29] = 101.0
    O[360], O[389] = 200.0, 210.0
    (pnl, _, x, why, R), = ex1.s2_trades(O, H, L, Cl, S, pclose=100.0, rv20=0.001)
    assert x == 389 and why == "time"
    assert pnl == pytest.approx((210 - T) - (200 + T) - C)
    assert R == pytest.approx((200 + T) * 0.001 * np.sqrt(30))
    Cl[29] = 100.0
    assert ex1.s2_trades(O, H, L, Cl, S, pclose=100.0, rv20=0.001) == []


def test_s4_fade_targets_prior_close():
    O, H, L, Cl, S = flat()
    O[:5] = 110.0; H[:5] = 110.5; L[:5] = 109.5
    O[5] = 101.0; H[5] = 101.5; L[5] = 99.5                       # fills target 100 (through by 2 ticks)
    (pnl, _, x, why, R), = ex1.s4_trades(O, H, L, Cl, S, pclose=100.0, rng=20.0)
    assert why == "target" and x == 5 and R == pytest.approx(5.0)
    assert pnl == pytest.approx((110 - T) - 100 - C)
    assert ex1.s4_trades(O, H, L, Cl, S, pclose=106.0, rng=20.0) == []      # |gap| 4 < 0.25*20


def test_s1_first_break_after_1000_and_post_start():
    O, H, L, Cl, S = flat()
    Cl[40] = 101.0                    # close above OR high 100.5 at bar 40
    Cl[200] = 101.0
    tr = ex1.s1_trades(O, H, L, Cl, S)
    assert len(tr) == 1
    tr2 = ex1.s1_trades(O, H, L, Cl, S, start=150)   # post-S4: first signal at/after bar 150
    assert len(tr2) == 1 and tr2[0][2] >= 201


def test_s3_one_position_at_a_time_max_two():
    O, H, L, Cl, S = flat()
    vw = np.full(390, 100.0)
    Cl[100:300] = 106.0               # persistently stretched above VWAP
    tr = ex1.s3_trades(O, H, L, Cl, S, vw, rng=20.0)
    assert 1 <= len(tr) <= 2
    if len(tr) == 2:
        assert tr[1][2] >= tr[0][2]


# ---------------------------------------------------------------- leakage / fold tests (synthetic outcomes)
def synthetic(n_years=(2017, 2018, 2019, 2020, 2021), per=120, seed=0):
    rng = np.random.default_rng(seed)
    years = np.repeat(n_years, per)
    N = len(years)
    F = pd.DataFrame(rng.normal(size=(N, len(ex1.ALL12))), columns=ex1.ALL12)
    F["dow"] = rng.integers(0, 5, N)
    Y = pd.DataFrame({"year": years, "date": [f"{y}-{i:04d}" for y, i in zip(years, np.tile(np.arange(per), len(n_years)))]})
    for S in ("S1", "S2", "S3", "S4", "S1p", "S3p"):
        n = rng.integers(0, 2, N)
        Y[S + "_n"] = n; Y[S + "_pts"] = n * rng.normal(0.5, 10, N); Y[S + "_R"] = n * rng.normal(0.02, 1, N)
        Y[S + "_cost"] = n * 0.725; Y[S + "_win"] = (Y[S + "_pts"] > 0).astype(int)
    Y["S2_elig"] = Y["S2_n"] > 0; Y["S4_elig"] = Y["S4_n"] > 0
    return Y, F, years


def test_folds_embargo_and_inner():
    Y, F, years = synthetic()
    tr, te = ex1.split_idx(years, 2019)
    assert years[tr].max() == 2018 and len(tr) == 239 and (years[te] == 2019).all()
    itr, iva = ex1.inner_idx(years, tr)
    assert (years[itr] == 2017).all() and len(itr) == 119 and (years[iva] == 2018).all()


@pytest.mark.parametrize("kind", ["cell", "ridge"])
def test_test_outcomes_do_not_affect_actions(kind):
    Y, F, years = synthetic()
    tr, te = ex1.split_idx(years, 2020)
    a = ex1.policy(kind, Y, F, tr, te, years)
    Y2 = Y.copy()
    for c in Y2.columns:
        if c.endswith(("_pts", "_R")):
            Y2.loc[te, c] = Y2.loc[te, c] * -7 + 3
    b = ex1.policy(kind, Y2, F, tr, te, years)
    assert (a[0] == b[0]).all() and (a[1] == b[1]).all() and a[2] == b[2]


@pytest.mark.parametrize("kind", ["cell", "ridge"])
def test_future_features_do_not_affect_earlier_actions(kind):
    Y, F, years = synthetic()
    tr, te = ex1.split_idx(years, 2021)
    a = ex1.policy(kind, Y, F, tr, te, years)
    F2 = F.copy()
    cut = te[len(te) // 2]
    F2.loc[cut + 1:, ex1.ALL12] = 99.0
    b = ex1.policy(kind, Y, F2, tr, te, years)
    first = te <= cut
    assert (a[0][first] == b[0][first]).all() and (a[1][first] == b[1][first]).all()


def test_pipeline_conditionals_use_training_thresholds():
    Y, F, years = synthetic()
    out, meta, _ = ex1.pipeline(Y, F, years, with_policies=False)
    tr, _ = ex1.split_idx(years, 2019)
    assert meta["folds"][0]["rv20_q"][1] == pytest.approx(np.nanquantile(F["rv20"].values[tr], 2 / 3))
    assert len(out["U1"]["pts"]) == int(np.isin(years, ex1.TEST_YEARS).sum())


def test_evaluate_post_s4_versions_used():
    Y, F, years = synthetic()
    idx = np.arange(10)
    Y.loc[idx, "S4_elig"] = True
    a4 = np.ones(10, bool); a10 = np.ones(10, int)
    e = ex1.evaluate(Y, idx, a4, a10)
    assert np.allclose(e["pts"], Y.S4_pts.values[idx] + Y.S1p_pts.values[idx])
    e = ex1.evaluate(Y, idx, ~a4, a10)
    assert np.allclose(e["pts"], Y.S1_pts.values[idx])


# ---------------------------------------------------------------- real-data timing (no outcomes)
@pytest.mark.skipif(not PKL.exists(), reason="CME DEV bars not present")
def test_dst_aware_rth_grid_and_dev_only():
    m = pickle.load(open(PKL, "rb"))
    ex1.assert_dev_only(m)
    a = ex1.timing_audit(m)
    assert a["2019-01-15"]["first_utc"].startswith("2019-01-15 14:30") and "09:30:00-05:00" in a["2019-01-15"]["first_et"]
    assert a["2019-07-15"]["first_utc"].startswith("2019-07-15 13:30") and "09:30:00-04:00" in a["2019-07-15"]["first_et"]
    sidx, f, cal = ex1.build_sample(m)
    assert cal["sample"] == len(sidx) and cal["early_close_or_short_excluded"] > 0
    i = list(m.days).index(pd.Timestamp("2019-12-26"))
    assert i not in set(sidx)           # prior session (Dec 24) was an early close
