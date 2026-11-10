"""Synthetic tests for the SDZ engine (no market outcomes). Run: python -m pytest -q test_sdz.py"""
import numpy as np

import sdz


def flat(S=2, p=100.0):
    O = np.full((S, 390), p); H = O + 0.25; L = O - 0.25; C = O.copy()
    return O, H, L, C


def test_atr_is_causal():
    rng = np.random.default_rng(0)
    O, H, L, C = flat(3)
    C += np.cumsum(rng.normal(0, 1, C.shape), 1); O[:] = C - 0.1; H[:] = C + 1; L[:] = C - 1
    a1, _ = sdz.atr15_by_minute(O, H, L, C)
    O2, H2, L2, C2 = (x.copy() for x in (O, H, L, C))
    H2[2, 200:] += 50                                     # change the future of session 2
    a2, _ = sdz.atr15_by_minute(O2, H2, L2, C2)
    assert np.allclose(a1[:2], a2[:2], equal_nan=True) and np.allclose(a1[2, :200], a2[2, :200], equal_nan=True)


def test_zone_created_only_after_displacement_close():
    o15 = np.full(26, 100.0); c15 = o15.copy(); h15 = o15 + 1; l15 = o15 - 1
    o15[4], c15[4], l15[4], h15[4] = 101, 99, 98.5, 101.5          # down (opposing) candle
    o15[5], c15[5], h15[5], l15[5] = 99.5, 112, 112.5, 99           # bullish displacement
    atr_prev = np.full(26, 5.0)
    z = sdz.zones_in_session(0, o15, h15, l15, c15, atr_prev)
    assert len(z) == 1 and z[0].kind == "demand" and z[0].lo == 98.5 and z[0].hi == 101.5
    assert z[0].created_min == 15 * 5 + 15                          # usable only once bar 5 has closed


def path_demand(break_after_revisit=True):
    """Demand zone [100, 101]; approach from 104, touch, rebound to 108, return, break below 100."""
    n = 390
    C = np.full(n, 104.0)
    C[100:105] = np.linspace(104, 100.5, 5)          # A at ~minute 103
    C[105:140] = np.linspace(100.5, 108, 35)         # rebound
    C[140:180] = np.linspace(108, 101, 40)           # return
    if break_after_revisit:
        C[180:200] = np.linspace(101, 96, 20)
        C[200:] = 96
    else:
        C[180:] = 103
    O = np.r_[C[0], C[:-1]]; H = np.maximum(O, C) + 0.1; L = np.minimum(O, C) - 0.1
    return O, H, L, C


def test_sequence_events_in_order_and_mirror_symmetric():
    O, H, L, C = path_demand()
    atr = np.full(390, 4.0)
    z = sdz.Zone("demand", 100.0, 101.0, 0, 0, 4.0, 0, 0)
    ev = sdz.run_sequence(z, O, H, L, C, atr, start=0, R=1.0)
    assert 0 < ev["A"] < ev["B"] < ev["Cv"] <= ev["D_1m"] <= ev["D_5m"] <= ev["D_15m"] and ev["D_wick"] >= ev["Cv"]  # wick (needs a full tick) may come after a close below
    assert ev["reb_class"] == "meaningful" and ev["D_5m"] % 5 == 4 and ev["D_15m"] % 15 == 14
    zs = sdz.Zone("supply", -101.0, -100.0, 0, 0, 4.0, 0, 0)
    ev2 = sdz.run_sequence(zs, -O, -L, -H, -C, atr, start=0, R=1.0)
    for k in ("A", "B", "Cv", "D_wick", "D_1m", "D_5m", "D_15m"):
        assert ev[k] == ev2[k]


def test_sequence_is_prefix_invariant():
    O, H, L, C = path_demand()
    atr = np.full(390, 4.0)
    z = sdz.Zone("demand", 100.0, 101.0, 0, 0, 4.0, 0, 0)
    ev = sdz.run_sequence(z, O, H, L, C, atr, 0, 1.0)
    O2, H2, L2, C2 = (x.copy() for x in (O, H, L, C))
    k = ev["D_5m"]
    H2[k + 1:] += 30; C2[k + 1:] += 30; O2[k + 1:] += 30; L2[k + 1:] += 30
    ev2 = sdz.run_sequence(z, O2, H2, L2, C2, atr, 0, 1.0)
    for key in ("A", "B", "Cv", "D_5m", "lower_high", "reb_max_atr"):
        assert ev[key] == ev2[key]


def test_zone_holds_when_no_break():
    O, H, L, C = path_demand(break_after_revisit=False)
    ev = sdz.run_sequence(sdz.Zone("demand", 100.0, 101.0, 0, 0, 4.0, 0, 0), O, H, L, C, np.full(390, 4.0), 0, 1.0)
    assert ev["Cv"] > 0 and ev["D_5m"] == -1


def test_trade_stop_first_and_entry_next_open():
    O, H, L, C = flat(1)
    O, H, L, C = O[0], H[0], L[0], C[0]
    z = sdz.Zone("demand", 100.0, 101.0, 0, 0, 4.0, 0, 0)
    H[51] = 101.5; L[51] = 90                           # bar hits both stop and target: stop first
    t = sdz.trade(z, O, H, L, C, 49, "T1")
    assert t["entry"] == O[50] - sdz.TICK and t["reason"] == "stop" and t["exit_min"] == 51
    t2 = sdz.trade(z, O, H, L, C, 49, "T2")
    assert t2["exit_min"] == 110 and t2["reason"] == "time"
