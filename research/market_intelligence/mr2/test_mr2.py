"""Synthetic tests for M-R2 (no market outcomes). Run: python -m pytest -q test_mr2.py (from this directory)."""
import math

import numpy as np
import pandas as pd
import pytest

import mr2 as M
import run_mr2 as RUN


@pytest.fixture(scope="module")
def world():
    bars = M.prepare_bars(RUN.synth_bars(seed=5, n_days=700))
    D = M.daily_table(bars)
    return bars, D, M.targets(D, bars), M.features(D)


def test_contract_expiry_and_outright_filter():
    assert M.contract_expiry("NQH3") == pd.Timestamp("2013-03-15") and M.contract_expiry("NQZ6") == pd.Timestamp("2016-12-16")
    df = pd.DataFrame(dict(ts=pd.to_datetime(["2013-01-02 20:00"] * 2, utc=True), symbol=["NQH3", "NQH3-NQM3"],
                           open=1.0, high=1.0, low=1.0, close=1.0, volume=1))
    assert list(M.prepare_bars(df).symbol) == ["NQH3"]          # calendar spreads are dropped


def test_trading_day_and_decision_hour_follow_new_york_time():
    df = pd.DataFrame(dict(ts=pd.to_datetime(["2013-03-08 21:00", "2013-03-11 20:00", "2013-03-10 22:00"], utc=True),
                           symbol="NQH3", open=1.0, high=1.0, low=1.0, close=1.0, volume=1))
    b = M.prepare_bars(df).set_index("ts")
    assert b.loc["2013-03-08 21:00", "hour_et"] == 16 and b.loc["2013-03-11 20:00", "hour_et"] == 16      # EST then EDT
    assert b.loc["2013-03-10 22:00", "day"] == pd.Timestamp("2013-03-11")                              # 18:00 ET -> next day


def test_front_contract_is_chosen_from_the_previous_day_only(world):
    bars, D, T, F = world
    vol = bars.groupby(["day", "symbol"]).volume.sum().unstack()
    days = list(vol.index)
    for d in D.index[::37]:
        prev = days[days.index(d) - 1]
        exp = bars.groupby("symbol").expiry.first()
        ok = [s for s in vol.columns if exp[s] > d + pd.Timedelta(days=3) and vol.loc[prev, s] == vol.loc[prev, s]]
        assert D.loc[d, "front"] == max(ok, key=lambda s: vol.loc[prev, s])
    assert D.front.nunique() >= 6                                # it rolls


def test_daily_return_never_spans_two_contracts(world):
    bars, D, T, F = world
    cl = bars[bars.hour_et == 15].set_index(["day", "symbol"]).close
    days = list(D.index)
    for i in range(1, len(days), 23):
        d, f = days[i], D.front.iloc[i]
        prev = sorted(bars.day.unique())[list(sorted(bars.day.unique())).index(d) - 1]
        assert abs(D.R.iloc[i] - math.log(cl[(d, f)] / cl[(prev, f)])) < 1e-12
    # around each roll, the return is still a same-contract return (no carry jump)
    rolls = np.flatnonzero(D.front.values[1:] != D.front.values[:-1]) + 1
    assert len(rolls) >= 5 and np.nanmax(np.abs(D.R.values[rolls])) < 0.08


def test_target_uses_the_same_contract_and_is_known_only_at_the_exit(world):
    bars, D, T, F = world
    op = bars[bars.hour_et == 16].set_index(["day", "symbol"]).open
    for d in T.index[5:600:41]:
        r = T.loc[d]
        if r.y != r.y:
            continue
        assert abs(r.exit_open16 - op[(r.next_day, D.loc[d, "front"])]) < 1e-12
        assert r.label_time > r.decision_time and r.label_time == r.next_day + pd.Timedelta(hours=17)


def test_features_are_causal(world):
    """Changing every price after day k leaves every feature up to day k unchanged."""
    bars, D, T, F = world
    k = D.index[400]
    b2 = bars.copy()
    later = b2.day > k
    for c in ("open", "high", "low", "close"):
        b2.loc[later, c] *= np.exp(np.random.default_rng(0).normal(0, 0.05, later.sum()))
    F2 = M.features(M.daily_table(b2))
    pd.testing.assert_frame_equal(F.loc[:k], F2.loc[:k])


def test_walk_forward_trains_only_on_known_labels(world):
    bars, D, T, F = world
    y = T.y.copy()
    W = M.walk_forward(F, y, T.label_time, T.decision_time)
    assert len(W) > 0 and (W.n_train >= M.MIN_TRAIN).all()
    first = W.index[0]
    y2 = y.copy()
    y2.loc[first:] = 1 - y2.loc[first:]                          # flip every label from the first forecast day on
    W2 = M.walk_forward(F, y2, T.label_time, T.decision_time)
    cols = [f"p_{m}" for m in M.MODELS]
    pd.testing.assert_frame_equal(W.iloc[:1][cols], W2.iloc[:1][cols])     # the first forecast cannot see them
    assert (pd.to_datetime(W.refit_at) <= pd.Series(T.decision_time.loc[W.index].values, index=W.index)).all()


def test_m0_is_the_beta_posterior_mean_and_models_are_frozen():
    y = np.array([1, 1, 0, 1.0])
    f = M.fit("M0", pd.DataFrame(index=range(4)), y)
    assert f.p0 == (1 + 3) / (2 + 4)
    assert M.design_cols("M1") == M.M1_FEATURES and len(M.design_cols("M3")) == len(M.M2_FEATURES) + 2 + 16
    assert "governed" not in open(M.__file__).read()             # no reuse of the intraday-gold regime thresholds


def test_decision_rule_abstains_when_the_edge_does_not_beat_costs():
    price, sigma = np.array([4000.0] * 3), np.array([0.01] * 3)
    d = M.decide(np.array([0.5005, 0.56, 0.44]), sigma, price)
    assert list(d) == [0, 1, -1]
    c = M.cost_points("base")
    assert abs(c - (2 * (0.125 + 0.25) + 0.225)) < 1e-12 and M.cost_points("stress") > c


def test_statistics_helpers():
    rng = np.random.default_rng(1)
    assert M.boot_mean(rng.normal(0, 1, 500), B=500)["p_gt0"] > 0.05
    assert M.boot_mean(rng.normal(0.3, 1, 500), B=500)["p_gt0"] < 0.01
    ar = np.zeros(2000)
    e = rng.normal(size=2000)
    for t in range(1, 2000):
        ar[t] = 0.8 * ar[t - 1] + e[t]
    assert M.n_eff(ar) < 0.3 * len(ar) and M.n_eff(e) > 0.8 * len(e)
    assert M.holm({"a": 0.01, "b": 0.04, "c": 0.5}) == {"a": 0.03, "b": 0.08, "c": 0.5}


def test_real_run_refuses_without_purchased_data(monkeypatch, tmp_path):
    monkeypatch.setattr(RUN, "SYNTH", False)
    monkeypatch.setattr(RUN, "DATA", tmp_path / "absent.dbn.zst")
    with pytest.raises(SystemExit):
        RUN.load_bars()


def test_pipeline_finds_a_planted_edge():
    """End to end on synthetic markets: a large planted momentum edge is detected (the null market run gives STOP: out_synth)."""
    bars = M.prepare_bars(RUN.synth_bars(seed=9, n_days=1100, momentum=0.35))
    D = M.daily_table(bars)
    T = M.targets(D, bars)
    F = M.features(D)
    W = M.walk_forward(F, T.y, T.label_time, T.decision_time).join(T[["y"]])
    W = W[W.y.notna()]
    y = W.y.values
    gain = (W.p_M0 - y) ** 2 - (W.p_M1 - y) ** 2
    assert len(W) > 200 and M.dm_test(gain.values)["p_one_sided"] < 0.01
    assert M.scores(W.p_M1.values, y)["accuracy"] > 0.55
