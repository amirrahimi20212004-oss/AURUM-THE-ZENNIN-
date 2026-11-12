"""Synthetic tests for the Stage 0 options screen (no market data)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import stage0 as S  # noqa: E402
import eligible_and_quote as EQ  # noqa: E402


def chain(F=100.0, v=0.0001, spread=0.0, step=0.5, n=40, date="2014-06-06"):
    ks = F + step * (np.arange(n) - n // 2)
    c = np.array([S.bs(F, k, v, "C") for k in ks])
    p = np.array([S.bs(F, k, v, "P") for k in ks])
    return S.Chain(pd.Timestamp(date), ks, np.maximum(c - spread / 2, 0), c + spread / 2 + 1e-9, np.maximum(p - spread / 2, 0), p + spread / 2 + 1e-9)


def test_total_variance_inversion_and_forward():
    ch = chain(F=101.3, v=0.00012)
    assert abs(S.forward(ch) - 101.3) < 1e-6
    K0 = ch.strikes[np.argmin(abs(ch.strikes - 101.3))]
    i = int(np.argmin(abs(ch.strikes - K0)))
    v = S.implied_total_var_straddle(101.3, K0, ch.cb[i] + ch.pb[i])
    assert abs(v / 0.00012 - 1) < 1e-4


def test_model_free_variance_close_to_input_on_a_dense_chain():
    F, v = 100.0, 0.0001
    ks = np.arange(90, 110.01, 0.05)
    q = [S.bs(F, k, v, "P") if k < F else S.bs(F, k, v, "C") for k in ks]
    assert abs(S.model_free_var(F, ks, q) / v - 1) < 0.03


def test_outcome_isolation_guard_refuses_late_records():
    df = pd.DataFrame(dict(ts_event=pd.to_datetime(["2014-06-06 14:01:00", "2014-06-06 14:03:00"], utc=True),
                           symbol=["QQQ   140606C00090000"] * 2, bid_px_00=[1.0, 1.0], ask_px_00=[1.1, 1.1],
                           bid_sz_00=[5, 5], ask_sz_00=[5, 5]))           # 10:03 ET (EDT) is a late record
    with pytest.raises(SystemExit):
        S.load_quotes(df, "2014-06-06")


def _believer(ch, f_mult, monkeypatch):
    monkeypatch.setitem(S.FEE_PER_LEG_SIDE, "base", 0.0)
    F = S.forward(ch)
    st = S.structures(ch, F)
    v_rem = st["v_bs"] * f_mult
    draws = np.full(40000, v_rem)
    return {k: S.believer_pnl(ch, st[k], F, draws, "base", np.random.default_rng(1)).mean() for k in ("IFLY", "LSTR")}


def test_no_edge_when_market_prices_the_believers_distribution(monkeypatch):
    m = _believer(chain(v=0.0001), 1.0, monkeypatch)
    assert abs(m["IFLY"]) < 0.6 and abs(m["LSTR"]) < 0.6               # $ per structure, Monte Carlo noise only


def test_rule_side_follows_implied_versus_forecast(monkeypatch):
    rich = _believer(chain(v=0.0001), 0.6, monkeypatch)                # forecast < implied -> short vol pays
    cheap = _believer(chain(v=0.0001), 1.6, monkeypatch)               # forecast > implied -> long vol pays
    assert rich["IFLY"] > 0 > rich["LSTR"] and cheap["LSTR"] > 0 > cheap["IFLY"]


def test_costs_reduce_believer_edge(monkeypatch):
    a = _believer(chain(v=0.0001, spread=0.0), 0.6, monkeypatch)["IFLY"]
    b = _believer(chain(v=0.0001, spread=0.04), 0.6, monkeypatch)["IFLY"]
    assert b < a


def test_iron_fly_is_defined_risk_and_naked_short_is_not():
    ch = chain(v=0.0001)
    F = S.forward(ch)
    st = S.structures(ch, F)
    assert np.isfinite(S.max_loss(ch, st["IFLY"], st["K0"])) and S.max_loss(ch, st["SSTR"], st["K0"]) == float("inf")


def test_decision_requires_every_gate():
    base = dict(usable_dates=150, eligible_dates=180,
                M4_base=dict(z_UB=3.0, z_incremental=3.0, UB_usd=100.0), M4_stress=dict(UB_usd=10.0), M2_base=dict(UB_usd=50.0))
    assert S.decide(base)["verdict"].startswith("GO_TO_STAGE1_DESIGN")
    for k, v in (("usable_dates", 90), ("M4_base", dict(z_UB=2.0, z_incremental=3.0, UB_usd=100.0)),
                 ("M4_stress", dict(UB_usd=-1.0)), ("M2_base", dict(UB_usd=200.0))):
        assert S.decide(dict(base, **{k: v}))["verdict"] == "NO-GO"


def test_saturday_monthly_last_trading_day_and_osi():
    assert EQ.last_trading_day(pd.Timestamp("2013-06-22")) == pd.Timestamp("2013-06-21")
    assert EQ.last_trading_day(pd.Timestamp("2016-06-17")) == pd.Timestamp("2016-06-17")
    assert EQ.osi(pd.Timestamp("2014-06-06"), "C", 90.5) == "QQQ   140606C00090500"


def _world(mult, n=40, seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2014-01-03", periods=n * 5, freq="B")[::5][:n]
    chains, f = {}, {}
    for d in dates:
        v = 1e-4 * math.exp(rng.normal(0, 0.3))
        chains[d] = chain(v=v * mult, date=str(d.date()), spread=0.0)
        f[d] = v * 360 / S.MIN_TOTAL_TO_1600
    fc = pd.Series(f)
    return chains, dict(M4=fc, M2=fc), dict(M4=np.ones(50), M2=np.ones(50))


def test_evaluate_end_to_end_fair_market_is_no_go(monkeypatch):
    monkeypatch.setitem(S.FEE_PER_LEG_SIDE, "base", 0.0)
    monkeypatch.setattr(S, "N_DRAWS", 4000)
    ch, fc, rat = _world(1.0)
    r = S.evaluate(ch, fc, rat, eligible_n=40)
    assert r["usable_dates"] == 40 and r["decision"]["verdict"] == "NO-GO"
    assert r["M4_base"]["z_UB"] < S.Z_REQ


def test_evaluate_rich_market_selects_short_vol(monkeypatch):
    monkeypatch.setattr(S, "N_DRAWS", 4000)
    ch, fc, rat = _world(1.8)
    r = S.evaluate(ch, fc, rat, eligible_n=40)
    assert r["M4_base"]["short_vol"] > 30 and r["M4_base"]["UB_usd"] > 0


def test_guard_also_checks_ts_recv():
    df = pd.DataFrame(dict(ts_event=pd.to_datetime(["2014-06-06 14:01:00"], utc=True),
                           ts_recv=pd.to_datetime(["2014-06-06 14:03:30"], utc=True),
                           symbol=["QQQ   140606C00090000"], bid_px_00=[1.0], ask_px_00=[1.1], bid_sz_00=[5], ask_sz_00=[5]))
    with pytest.raises(SystemExit):
        S.load_quotes(df, "2014-06-06")


def test_fat_tail_shock_keeps_martingale_and_variance():
    rng = np.random.default_rng(5)
    ch = chain(v=0.0004)
    F = S.forward(ch)
    legs = [("C", 1e-9 + 0.0, +1, 0)]                                     # placeholder not used
    v = np.full(200000, 0.0004)
    v1 = v * (S.MIN_TOTAL_TO_1600 - S.EXIT_MIN_LEFT) / S.MIN_TOTAL_TO_1600
    lo = math.sqrt((1 - S.MIX_P * S.MIX_SD_HI ** 2) / (1 - S.MIX_P))
    sd = np.where(rng.random(len(v)) < S.MIX_P, S.MIX_SD_HI, lo)
    mgf = (1 - S.MIX_P) * np.exp(v1 * lo ** 2 / 2) + S.MIX_P * np.exp(v1 * S.MIX_SD_HI ** 2 / 2)
    St = F * np.exp(np.sqrt(v1) * sd * rng.standard_normal(len(v))) / mgf
    assert abs(St.mean() / F - 1) < 2e-4 and abs(np.log(St / F).var() / v1[0] - 1) < 0.03
    _ = legs


def test_scenarios_and_wide_exit_costs_are_reported(monkeypatch):
    monkeypatch.setattr(S, "N_DRAWS", 2000)
    ch, fc, rat = _world(1.8, n=12)
    r = S.evaluate(ch, fc, rat, eligible_n=12)
    for k in ("M4_wide2", "M4_wide3", "M4_SB_rv_noise_removed_base", "M4_SC_fat_conditional_tails_stress", "M4_SD_half_information_base"):
        assert k in r
    assert r["M4_wide3"]["UB_usd"] < r["M4_base"]["UB_usd"]                # wider exits only reduce the estimate
    assert r["M4_SD_half_information_base"]["UB_usd"] < r["M4_base"]["UB_usd"]   # sharing information with IV shrinks it
