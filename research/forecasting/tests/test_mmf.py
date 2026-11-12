"""MMF synthetic tests: models, evaluation, decision rule, point-in-time refits, and the minute -> panel data layer.
No real market data is read."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / "joint"))
import mmf_eval as EV  # noqa: E402
import mmf_models as MM  # noqa: E402


def synth_panel(seed=0, n=1150, beta=0.0, feature_noise=0.6):
    """Persistent latent log-vol h; the opening feature log(or_width) carries beta of the day's extra volatility."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2010-06-07", periods=n)
    h = np.zeros(n)
    for i in range(1, n):
        h[i] = 0.98 * h[i - 1] + 0.12 * rng.normal()
    sd = 0.0006 * np.exp(h)                                        # per-minute vol
    x = rng.normal(size=n)                                         # predictable intraday component
    u = rng.normal(0, 0.35, n)
    lor = 0.0 + 0.5 * x + feature_noise * rng.normal(size=n) if beta else rng.normal(size=n)
    win = sd * math.sqrt(360) * np.exp(beta * x + u - (beta ** 2 + 0.35 ** 2) / 2)
    rv_t2 = win ** 2 * np.exp(rng.normal(-0.06, 0.35, n))
    r1 = sd * math.sqrt(1380) * rng.standard_t(5, n) / math.sqrt(5 / 3)
    rvA = (sd * math.sqrt(1320)) ** 2 * np.exp(rng.normal(-0.06, 0.35, n))
    lr = np.log(1 + 2.5 * win * np.exp(rng.normal(0, 0.15, n)))
    move4 = win * rng.standard_t(5, n) / math.sqrt(5 / 3)
    rv20 = pd.Series(sd).rolling(20, min_periods=10).mean().shift(1).values
    sigma_base = rv20 * math.sqrt(356)
    P = pd.DataFrame(dict(prev_day=np.r_[pd.NaT, days[:-1]], prev_ok=True, eligible=rng.random(n) > 0.12,
                          rv20=rv20, sigma_base=sigma_base, vol_exp=np.exp(rng.normal(0, 0.2, n)),
                          gap=rng.normal(0, 0.2, n), or_width=np.exp(lor * 0.3 - 0.7), relvol30=np.exp(rng.normal(0, 0.2, n)),
                          rv_t2=rv_t2, rv_t2_1m=rv_t2 * 1.1, lr_t3=lr, r1=r1, r2=r1 ** 2, r2_floor=np.maximum(r1 ** 2, 1e-10),
                          rvA=rvA, move4=move4), index=days)
    P.index.name = "day"
    for thr in (1.5, 2.0, 2.5):
        P[f"event_{thr}"] = (np.abs(move4) >= thr * sigma_base).astype(float)
    return P


@pytest.fixture(scope="module")
def planted():
    P = synth_panel(seed=1, beta=0.5)
    return P, MM.run(P)


@pytest.fixture(scope="module")
def null():
    P = synth_panel(seed=2, beta=0.0)
    return P, MM.run(P)


def test_every_model_forecasts_every_target(planted):
    _, fc = planted
    for t in ("T1", "T2", "T3", "T4"):
        df = fc[t]
        assert len(df) > 300
        for m in EV.MODELS:
            assert np.isfinite(df[m]).mean() > 0.95, (t, m)
    assert (fc["T4"][EV.MODELS].stack().between(0, 1)).all()


def test_planted_opening_feature_is_detected(planted):
    _, fc = planted
    res = EV.evaluate(fc)
    c = res["primary"]["MMF-P-T2-M4vsM3"]
    assert c["holm"] < 0.05 and c["rel_improvement"] > 0.05
    assert res["primary"]["MMF-P-T2-M5vsM2"]["holm"] < 0.05


def test_null_gives_no_go(null):
    _, fc = null
    res = EV.evaluate(fc)
    assert res["decision"]["verdict"] == "STOP"
    assert sum(c["holm"] < 0.05 for c in res["primary"].values()) <= 1


def test_refit_forecasts_do_not_depend_on_future(planted):
    P, fc = planted
    cut = P.index[800]
    Q = P.copy()
    later = Q.index > cut
    for c in ("rv_t2", "rv_t2_1m", "lr_t3", "r1", "r2", "r2_floor", "rvA", "move4", "or_width", "vol_exp"):
        Q.loc[later, c] = Q.loc[later, c] * np.exp(np.random.default_rng(9).normal(0, 0.5, later.sum()))
    for thr in (1.5, 2.0, 2.5):
        Q[f"event_{thr}"] = (np.abs(Q.move4) >= thr * Q.sigma_base).astype(float)
    fc2 = MM.run(Q)
    for t in ("T1", "T2", "T3", "T4"):
        a, b = fc[t].loc[:cut, EV.MODELS], fc2[t].loc[:cut, EV.MODELS]
        pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=1e-9)


def test_training_rows_end_before_each_refit(planted):
    P, fc = planted
    for t in ("T2", "T1"):
        for refit, g in fc[t].groupby("refit_day"):
            assert g.index.min() >= refit                           # forecasts only on or after their refit session
            assert g.n_train.iloc[0] >= MM.MIN_TRAIN


def test_decision_rule_requires_every_condition(planted):
    _, fc = planted
    res = EV.evaluate(fc)
    for tid, ch in res["decision"]["checks"].items():
        assert ch["all"] == all(v for k, v in ch.items() if k != "all")
    assert "do not control" in res["decision"]["note"]


def test_h23_recovers_long_memory_and_har_runs():
    rng = np.random.default_rng(4)
    n = 1500
    w = MM.frac_weights(-0.4, 1500)                                    # (1-L)^-0.4 filter: long memory, d = 0.4
    e = rng.normal(size=n)
    y = np.convolve(e, w)[:n]
    assert 0.2 < MM.gph_d(y[:1000]) < 0.6
    p, s2, d = MM.h23_fit_predict(y, 1000)
    assert np.isfinite(p[10:]).all() and s2 > 0
    ph, sh = MM.har_fit_predict(y, 1000)
    assert np.isfinite(ph[30:]).all()


# ---------------------------------------------------------------- data layer on synthetic minutes
def test_panel_targets_match_definitions():
    sys.path.insert(0, str(HERE.parents[0] / "joint" / "tests"))
    from test_joint import synth_trades, bars
    import mmf_data as MD
    m1 = bars(synth_trades(seed=7), "1min")
    P = MD.panel(m1)
    m, _, _ = MD.build_market(m1)
    s = 30
    C, H, L, O = m.C[s], m.H[s], m.L[s], m.O[s]
    row = P.iloc[s]
    p5 = C[29::5][:73]
    assert row.rv_t2 == pytest.approx(np.sum(np.diff(np.log(p5)) ** 2))
    assert row.lr_t3 == pytest.approx(math.log(H[30:].max() / L[30:].min()))
    assert row.move4 == pytest.approx(math.log(O[385] / C[29]))
    assert row["event_2.0"] == float(abs(row.move4) >= 2 * row.sigma_base)
    chg = P.index.get_loc(pd.Timestamp("2013-03-18"))
    assert np.isnan(P.r1.iloc[chg]) and not P.eligible.iloc[chg]          # no return across the contract change
    assert P.rvA.notna().mean() > 0.9
