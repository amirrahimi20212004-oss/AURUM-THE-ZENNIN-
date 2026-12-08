"""Synthetic tests for M-R2 v1.1 (no market outcomes). Run: python -m pytest -q test_mr2.py (from this directory)."""
import copy
import json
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


# ------------------------------------------------------------------ contracts, time zones, schedule
def test_contract_expiry_and_outright_filter():
    assert M.contract_expiry("NQH3") == pd.Timestamp("2013-03-15") and M.contract_expiry("NQZ6") == pd.Timestamp("2016-12-16")
    df = pd.DataFrame(dict(ts=pd.to_datetime(["2013-01-02 20:00"] * 2, utc=True), symbol=["NQH3", "NQH3-NQM3"],
                           open=1.0, high=1.0, low=1.0, close=1.0, volume=1))
    assert list(M.prepare_bars(df).symbol) == ["NQH3"]          # calendar spreads are dropped


def test_bar_start_stamps_map_to_new_york_hours_across_dst():
    df = pd.DataFrame(dict(ts=pd.to_datetime(["2013-03-08 20:00", "2013-03-11 19:00", "2013-03-10 22:00"], utc=True),
                           symbol="NQH3", open=1.0, high=1.0, low=1.0, close=1.0, volume=1))
    b = M.prepare_bars(df).set_index("ts")
    assert b.loc["2013-03-08 20:00", "hour_et"] == 15 and b.loc["2013-03-11 19:00", "hour_et"] == 15   # EST then EDT
    assert b.loc["2013-03-10 22:00", "day"] == pd.Timestamp("2013-03-11")                             # 18:00 ET -> next day


def test_market_holidays_match_the_published_rules():
    hol = set().union(*[M.us_market_holidays(y) for y in range(2010, 2017)])
    for d in ("2014-01-20", "2015-02-16", "2015-04-03", "2015-07-03", "2010-12-24", "2012-01-02", "2013-11-28", "2016-05-30"):
        assert pd.Timestamp(d) in hol, d
    assert pd.Timestamp("2010-12-31") not in hol                  # NYSE does not observe a Saturday New Year on Friday
    assert pd.Timestamp("2012-10-29") not in hol                  # Hurricane Sandy closure was NOT scheduled
    assert M.next_scheduled_session(pd.Timestamp("2015-04-02")) == pd.Timestamp("2015-04-06")


# ------------------------------------------------------------------ timing: information cutoff, fills, labels
def test_decision_uses_only_bars_complete_by_15_00_and_fills_after_it(world):
    bars, D, T, F = world
    cl = bars.set_index(["day", "hour_et", "symbol"]).close
    for d in D.index[30::53]:
        f = D.loc[d, "front"]
        assert D.loc[d, "info_close14"] == cl[(d, M.INFO_BAR, f)]           # bar [14:00, 15:00): complete at 15:00
        assert D.loc[d, "entry_close15"] == cl[(d, M.FILL_BAR, f)]          # bar [15:00, 16:00): after the decision
        assert T.loc[d, "decision_time"] == d + pd.Timedelta(hours=15, seconds=1)
    assert M.INFO_BAR + 1 == M.FILL_BAR                               # the fill bar starts when the info bar ends


def test_features_ignore_the_fill_bar_and_everything_later(world):
    bars, D, T, F = world
    k = D.index[400]
    b2 = bars.copy()
    later = (b2.day > k) | ((b2.day == k) & (b2.hour_et >= M.FILL_BAR) & (b2.hour_et < 18))
    rng = np.random.default_rng(0)
    for c in ("open", "high", "low", "close"):
        b2.loc[later, c] *= np.exp(rng.normal(0, 0.05, later.sum()))
    D2 = M.daily_table(b2)
    F2 = M.features(D2)
    pd.testing.assert_frame_equal(F.loc[:k], F2.loc[:k])
    assert (D.loc[:k, "front"] == D2.loc[:k, "front"]).all()


def test_target_is_same_contract_exit_at_the_next_decision_day(world):
    bars, D, T, F = world
    cl = bars[bars.hour_et == M.FILL_BAR].set_index(["day", "symbol"]).close
    for d in T.index[5:600:41]:
        r = T.loc[d]
        if r.y != r.y:
            continue
        assert abs(r.exit_close15 - cl[(r.next_day, D.loc[d, "front"])]) < 1e-12
        assert r.label_time == r.next_day + pd.Timedelta(hours=16, seconds=1) > r.decision_time


def test_closed_days_are_not_decision_days_and_positions_are_held_through_them(world):
    bars, D, T, F = world
    d0 = D.index[200]
    nxt = D.index[201]
    b2 = bars[~((bars.day == nxt) & (bars.hour_et.isin([13, 14, 15])))]   # an early close on `nxt`
    D2 = M.daily_table(b2)
    T2 = M.targets(D2, b2)
    assert nxt not in D2.index and T2.loc[d0, "next_day"] == D.index[202] and T2.loc[d0, "gap_days"] >= 2


# ------------------------------------------------------------------ contract selection and rolls
def test_front_contract_uses_only_the_previous_day_and_never_its_final_10_days(world):
    bars, D, T, F = world
    b2 = bars.copy()
    k = D.index[300]
    b2.loc[b2.day >= k, "volume"] = np.random.default_rng(1).integers(1, 5000, (b2.day >= k).sum())
    D2 = M.daily_table(b2)
    assert (D.loc[:k, "front"] == D2.loc[:k, "front"]).all()               # day-k volumes cannot change front(k)
    exp = D.front.map(M.contract_expiry)
    assert ((exp - D.index.to_series()).dt.days > M.EXPIRY_BUFFER_DAYS).all()
    sc = T[T.y.notna()]
    assert (sc.next_day.values < D.loc[sc.index, "front"].map(M.contract_expiry).values).all()   # never held into expiry
    assert (T.gap_days.dropna() <= 5).all()                       # weekends and holidays only


def test_returns_never_span_two_contracts(world):
    bars, D, T, F = world
    cl = bars[bars.hour_et == M.INFO_BAR].set_index(["day", "symbol"]).close
    days = list(D.index)
    for i in range(1, len(days), 23):
        d, f = days[i], D.front.iloc[i]
        assert abs(D.R.iloc[i] - math.log(cl[(d, f)] / cl[(days[i - 1], f)])) < 1e-12
    rolls = np.flatnonzero(D.front.values[1:] != D.front.values[:-1]) + 1
    assert len(rolls) >= 5 and np.nanmax(np.abs(D.R.values[rolls])) < 0.08          # no carry jump at rolls


# ------------------------------------------------------------------ scheduled-release feature
def test_event_flag_uses_the_published_schedule_and_flags_the_2013_shutdown():
    days = pd.DatetimeIndex(["2012-10-26", "2013-10-03", "2014-07-02", "2015-04-02", "2014-03-06"])
    cal = [pd.Timestamp(x) for x in ("2012-10-29", "2013-10-04", "2014-07-03", "2015-04-03", "2014-03-10")]
    e = M.events_next(days, cal)
    assert e["2012-10-26"] == 1.0          # Sandy closure unknown on Oct 26: the scheduled next session was Oct 29
    assert e["2013-10-03"] == 0.5          # shutdown: schedule uncertain
    assert e["2014-07-02"] == 1.0          # July 3 (Thursday) release before the July 4 holiday
    assert e["2015-04-02"] == 1.0          # NFP on Good Friday 2015-04-03 (market closed) falls before the next session
    assert e["2014-03-06"] == 0.0          # a release after the next session is not in the window


def test_real_run_refuses_without_purchased_data_or_calendar(monkeypatch, tmp_path):
    monkeypatch.setattr(RUN, "SYNTH", False)
    monkeypatch.setattr(RUN, "DATA", tmp_path / "absent.dbn.zst")
    with pytest.raises(SystemExit):
        RUN.load_bars()
    monkeypatch.setattr(RUN, "HERE", tmp_path)
    with pytest.raises(SystemExit):
        RUN.load_events(pd.DatetimeIndex(["2014-01-02"]))


# ------------------------------------------------------------------ models, walk-forward, decisions
def test_walk_forward_trains_only_on_known_labels(world):
    bars, D, T, F = world
    W = M.walk_forward(F, T.y, T.label_time, T.decision_time)
    assert len(W) > 0 and (W.n_train >= M.MIN_TRAIN).all()
    first = W.index[0]
    y2 = T.y.copy()
    y2.loc[first:] = 1 - y2.loc[first:]
    W2 = M.walk_forward(F, y2, T.label_time, T.decision_time)
    cols = [f"p_{m}" for m in M.MODELS]
    pd.testing.assert_frame_equal(W.iloc[:1][cols], W2.iloc[:1][cols])
    assert (pd.to_datetime(W.refit_at) <= pd.Series(T.decision_time.loc[W.index].values, index=W.index)).all()


def test_frozen_models_and_no_gold_thresholds():
    f = M.fit("M0", pd.DataFrame(index=range(4)), np.array([1, 1, 0, 1.0]))
    assert f.p0 == (1 + 3) / (2 + 4)
    assert M.design_cols("M1") == M.M1_FEATURES and len(M.design_cols("M3")) == len(M.M2_FEATURES) + 2 + 16
    assert "aurum_core.intelligence" not in open(M.__file__).read()


def test_costs_and_abstention():
    assert abs(M.cost_points("base") - (2 * 0.25 + 4.50 / 20)) < 1e-12
    assert abs(M.cost_points("stress") - (2 * 0.50 + 6.00 / 20)) < 1e-12
    d = M.decide(np.array([0.5005, 0.56, 0.44]), np.array([0.01] * 3), np.array([4000.0] * 3))
    assert list(d) == [0, 1, -1]


def test_block_bootstrap_and_dependence():
    rng = np.random.default_rng(1)
    idx = M.stationary_bootstrap_idx(2000, 10, rng, 4)
    assert idx.shape == (4, 2000) and 0.87 < np.mean(np.diff(idx, axis=1) == 1) < 0.93
    assert M.boot_mean(rng.normal(0, 1, 500), B=1000)["p_gt0"] > 0.05
    assert M.boot_mean(rng.normal(0.3, 1, 500), B=1000)["p_gt0"] < 0.01
    ar = np.zeros(2000)
    e = rng.normal(size=2000)
    for t in range(1, 2000):
        ar[t] = 0.8 * ar[t - 1] + e[t]
    assert M.n_eff(ar) < 0.3 * len(ar) and M.n_eff(e) > 0.8 * len(e)
    assert M.holm({"a": 0.01, "b": 0.04, "c": 0.5}) == {"a": 0.03, "b": 0.08, "c": 0.5}


# ------------------------------------------------------------------ GO rule: internal consistency
def result(holm=(1, 1, 1), brier_vs_m0=(0, 0, 0), econ=(0, 0, 0), years=(0, 0, 0), slope=1.0, net=1.0, m3_years=3):
    hs = ("H1_M1_vs_M0", "H2_M2_vs_M1", "H3_M3_vs_M2")
    ms = ("M1", "M2", "M3")
    return dict(
        primary={h: dict(holm_p=p, years_better=m3_years) for h, p in zip(hs, holm)},
        vs_M0={m: dict(brier_gain=dict(est=g)) for m, g in zip(ms, brier_vs_m0)},
        decision_vs_M0={f"{m}_stress": dict(est=e, lo=e - 1, hi=e + 1) for m, e in zip(ms, econ)},
        decision_vs_M0_by_year={f"{m}_stress": {2013 + k: (1.0 if k < y else -1.0) for k in range(4)} for m, y in zip(ms, years)},
        scores={m: dict(calibration=dict(slope=slope)) for m in ("M0",) + ms},
        decisions={f"{m}_stress": dict(net_pts_per_day=dict(est=net)) for m in ms})


def test_go_rule_is_internally_consistent():
    assert RUN.classify(result())["verdict"] == "STOP"
    good = dict(holm=(0.01, 1, 1), brier_vs_m0=(0.002, 0, 0), econ=(0.8, 0, 0), years=(3, 0, 0))
    r = RUN.classify(result(**good))
    assert r["verdict"] == "GO_TO_CONFIRMATION" and r["go_model"] == "M1"
    for bad in (dict(brier_vs_m0=(0.001, 0, 0)), dict(econ=(0.3, 0, 0)), dict(years=(2, 0, 0)), dict(slope=0.3), dict(net=-0.1)):
        assert RUN.classify(result(**{**good, **bad}))["verdict"] == "INCONCLUSIVE_NO_CONFIRMATION_SPEND", bad
    # M3 must also beat M2 in >= 3 years; a statistically better M3 that fails economics is not 'useful relevance'
    m3 = dict(holm=(1, 1, 0.01), brier_vs_m0=(0, 0, 0.002), econ=(0, 0, 0.8), years=(0, 0, 4))
    assert RUN.classify(result(**m3))["dynamic_relevance_useful"] is True
    assert RUN.classify(result(**m3, m3_years=2))["dynamic_relevance_useful"] is False
    # economic success without statistical forecast evidence is never GO
    assert RUN.classify(result(econ=(5, 5, 5), years=(4, 4, 4), brier_vs_m0=(0.01, 0.01, 0.01)))["verdict"] == "STOP"


# ------------------------------------------------------------------ end to end
def test_pipeline_finds_a_planted_edge():
    bars = M.prepare_bars(RUN.synth_bars(seed=9, n_days=1100, momentum=0.35))
    D = M.daily_table(bars)
    T = M.targets(D, bars)
    F = M.features(D)
    W = M.walk_forward(F, T.y, T.label_time, T.decision_time).join(T[["y"]])
    W = W[W.y.notna()]
    y = W.y.values
    gain = (W.p_M0 - y) ** 2 - (W.p_M1 - y) ** 2
    assert len(W) > 200 and M.boot_mean(gain.values, B=1000)["p_gt0"] < 0.01
    assert M.scores(W.p_M1.values, y)["accuracy"] > 0.55
