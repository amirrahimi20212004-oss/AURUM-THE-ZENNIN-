"""Acceptance tests for the S1 tail investigation (S1_TAIL_AMENDMENT_1.md §A4). Real pre-entry features, SYNTHETIC
outcomes only: no real market move or S1 outcome is computed here. 'Winners' are always selected as the top 10 by the
synthetic P&L, reproducing the outcome-selection problem the design guards against."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s1_tail as T  # noqa: E402
from cee import environment as E, evaluate as EV, guard  # noqa: E402


@pytest.fixture(scope="module")
def feat():
    env = E.build()
    Y = guard.read_csv(T.TM / "regime/ex1_daily_outcomes.csv", date_col="date", usecols=["date"])
    P = env.loc[Y.date.astype(str), T.NN_FEATURES + ["vol_state"]].copy()
    P["year"] = [int(d[:4]) for d in P.index]
    Z = T.causal_z(P)
    return P, Z, T.neighbour_table(Z)


def synth(P, Z, seed, plant=0.0, vol_level=False):
    rng = np.random.default_rng(seed)
    n = len(P)
    noise = rng.standard_t(3, n) * 0.7
    if plant:
        noise = noise + plant * (Z.eff30.fillna(0).values > 1.0)
    Q = P.copy()
    Q["traded"] = True
    Q["snet"] = noise
    exp_move = 30.0 * (Q.rv20 / Q.rv20.median()).fillna(1).values
    Q["net"] = noise * (exp_move if vol_level else 30.0)
    return Q


def winners(Q):
    return list(Q.net.nlargest(10).index)


def test_features_known_by_1000_and_window_starts_at_1000():
    E.build()
    assert all(E.CATALOGUE[f].avail_min <= 30 for f in T.NN_FEATURES)
    assert T.K10 == 29 and T.K_EXIT == 385                    # close of 09:59 bar = 10:00; 15:55 open = S1 time exit


def test_random_anchor_null_controls_error(feat):
    P, Z, NB = feat
    hits = 0
    for sd in range(200):
        Q = synth(P, Z, sd)
        r = T.anchor_test(Q, NB, winners(Q), n_rand=200, seed=sd)
        hits += min(EV.holm({"m": r["p_mean"], "t": r["p_tail"]}).values()) < 0.05
    assert hits / 200 <= 0.08, hits


def test_planted_feature_tail_link_detected(feat):
    P, Z, NB = feat
    found = 0
    for sd in range(40):
        Q = synth(P, Z, 500 + sd, plant=1.5)
        r = T.anchor_test(Q, NB, winners(Q), n_rand=200, seed=sd)
        found += min(EV.holm({"m": r["p_mean"], "t": r["p_tail"]}).values()) < 0.05
    # Amendment 2: measured 17/40 = 0.43 at this plant; the neighbour test is sensitive but low-powered for a
    # single-feature mechanism. The test asserts sensitivity (>= 3x the 0.08 null ceiling), not a power level.
    assert found / 40 >= 0.25, found


def test_pure_volatility_level_effect_disappears_after_scaling(feat):
    P, Z, NB = feat
    false = 0
    for sd in range(100):
        Q = synth(P, Z, 900 + sd, vol_level=True)
        r = T.anchor_test(Q, NB, winners(Q), n_rand=200, seed=sd)          # scaled outcome (default)
        false += min(EV.holm({"m": r["p_mean"], "t": r["p_tail"]}).values()) < 0.05
    # Amendment 3: the unstratified null rejected 9/100 here (anti-conservative under clustered anchors); the
    # stratified null (year x vol_state) is primary. Bound allows Monte Carlo error at 100 runs (nominal 5%).
    assert false / 100 <= 0.10, false


def test_shift_spearman_null_uniform():
    rng = np.random.default_rng(3)
    idx = pd.Index(range(900))
    ps = [T.shift_spearman(pd.Series(rng.normal(size=900), index=idx), pd.Series(rng.normal(size=900), index=idx))["p_shift"]
          for _ in range(80)]
    assert 0.0 <= np.mean(np.array(ps) < 0.1) <= 0.2
