"""Synthetic tests for Stage II design code (no market data; no order-flow file is opened)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "framework"))
import footprint as F  # noqa: E402
import matching as M  # noqa: E402
import tpi_catalogue as T  # noqa: E402

NS = F.NS


def test_orderflow_loader_is_locked():
    assert not F.APPROVAL.exists()
    with pytest.raises(PermissionError):
        F.open_orderflow("/home/user/aurum_data/databento/f1f2_stageA/NQ_mbp-1_2017-06-06.dbn.zst")


def test_aggressive_volume_and_tcross():
    ts = np.array([0, 10, 20, 30, 40]) * NS
    px = np.array([100.5, 100.0, 99.75, 99.5, 99.5]); sz = np.array([5, 3, 4, 6, 2.0])
    side = np.array(["B", "A", "A", "A", "B"])
    assert F.aggressive_volume(ts, side, sz, 0, 35 * NS, -1) == 13.0
    assert F.t_cross(ts, px, 0, 60 * NS, 100.0, 1) == 20 * NS        # first trade <= 99.75
    assert F.t_cross(ts, px, 0, 15 * NS, 100.0, 1) is None


def test_delta1_and_omm_row():
    assert F.delta1(124.0, 99.0) == pytest.approx(np.log(1.25))
    row = F.omm_features(-6.0, "C_1400_1559", 1.5)
    assert row[0] == 1.0 and row.sum() == pytest.approx(1 + 6 + 1 + 1.5) and len(row) == 13


def test_spread_share_and_min_size():
    bts = np.array([0, 10, 30]) * NS
    bid = np.array([100.0, 100.0, 100.0]); ask = np.array([100.25, 100.75, 100.25])
    assert F.spread_share_gt1(bts, bid, ask, 0, 40 * NS) == pytest.approx(20 / 40)
    assert F.min_hit_side_size(bts, np.array([5, 2, 7.0]), np.array([1, 1, 1.0]), 0, 40 * NS, -1) == 2.0


def test_localisation_ratio_positive_when_volume_concentrates_in_zone():
    bts = np.array([0, 10, 20]) * NS
    bid = np.array([99.75, 98.75, 97.75]); ask = bid + 0.25
    ts = np.array([1, 2, 11, 21]) * NS; px = np.array([99.75, 99.75, 98.75, 97.75]); sz = np.array([10, 10, 1, 1.0])
    side = np.array(["A"] * 4)
    r = F.localisation_log_ratio(ts, px, side, sz, bts, bid, ask, 0, 30 * NS, [(99.5, 100.0)], -1)
    assert r > 0


def test_zones_frozen_geometry():
    z = F.zones_for(100.0, 1, 100.75, 10.0)
    assert z[0] == (99.5, 100.0) and z[2] == (94.5, 95.5)


def test_match_respects_calipers_exact_keys_and_no_forcing():
    base = dict(segment="s", side=1, event_type="FAILED_BREAKOUT", level_family="PD", time_band="A_0930_1059",
                X3_touches=1, X8_year=2015)
    cols = M.CONT
    real = pd.DataFrame([dict(base, **{c: 0.0 for c in cols}), dict(base, side=-1, **{c: 0.0 for c in cols}),
                         dict(base, X3_touches=2, **{c: 0.0 for c in cols})])
    ctrl = pd.DataFrame([dict(base, ctrl_id="c1", **{c: 0.05 for c in cols}), dict(base, ctrl_id="c2", **{c: 5.0 for c in cols}),
                         dict(base, ctrl_id="c3", X8_year=2018, **{c: 0.0 for c in cols})])
    out = M.match(real, ctrl, M.KEYS, cols)
    assert out.match_id.iloc[0] == "c1"                    # nearest within caliper (c3 fails year, c2 fails caliper)
    assert out.match_id.iloc[1] is None and out.match_id.iloc[2] is None   # other side / other touch history -> unmatched


def test_wstats_weighting():
    s = M.wstats([0, 1, 2, 3.0], [0, 10.0], [3, 1])
    assert s["ctrl_mean"] == pytest.approx(2.5) and s["n_ctrl_eff"] == pytest.approx(16 / 10)


def test_touches_post_avail_excludes_formation():
    # OR30-like: level set by bar 2 (formation touch), then one separated test after availability (bar 30)
    c = np.r_[[96, 99, 99.9, 97, 94], np.full(26, 94.0), [99.9, 97, 94, 98, 100.5]]
    o = np.r_[c[0], c[:-1]]; h = np.maximum(o, c); l = np.minimum(o, c)
    b = len(c) - 1
    n_all = M.touches_post_avail(h, l, c, 100.0, 1, 5.0, 0, b, T.touch_episodes)
    n_post = M.touches_post_avail(h, l, c, 100.0, 1, 5.0, 30, b, T.touch_episodes)
    assert n_all == 2 and n_post == 1


def test_time_band():
    assert M.time_band(0) == "A_0930_1059" and M.time_band(90) == "B_1100_1359" and M.time_band(270) == "C_1400_1559"


def test_amendment_a1_logit_orders_scores():
    import pscore_match as PM
    rng = np.random.default_rng(1)
    D = pd.DataFrame(dict(x=np.r_[rng.normal(1, 1, 300), rng.normal(0, 1, 300)]))
    y = np.r_[np.ones(300), np.zeros(300)]
    f = PM.fit_logit(D, y)
    s = f(D)
    assert s[:300].mean() > s[300:].mean()
