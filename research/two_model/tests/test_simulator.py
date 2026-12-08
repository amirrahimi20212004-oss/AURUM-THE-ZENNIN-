"""Ground-truth tests for the bracket simulator on hand-built paths."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from engine import NBAR, TE, ZERO, BASE, simulate_a, simulate_b, volume_profile, tpo_profile  # noqa: E402


def mk(path_hlc):
    """path_hlc: list of (open, high, low, close) from bar 0; remaining bars flat at last close."""
    O = np.zeros((1, NBAR)); H = O.copy(); L = O.copy(); C = O.copy()
    last = path_hlc[-1][3]
    for j in range(NBAR):
        o, h, l, c = path_hlc[j] if j < len(path_hlc) else (last, last, last, last)
        O[0, j], H[0, j], L[0, j], C[0, j] = o, h, l, c
    return SimpleNamespace(O=O, H=H, L=L, C=C, SPK=np.zeros((1, NBAR), bool), VWAP=C.copy())


def run_a(path, d=1, **kw):
    m = mk(path)
    return simulate_a(m, np.array([0]), np.array([1]), np.array([d]), **kw)


def test_stop_first():
    r = run_a([(100, 100, 100, 100), (100, 101, 74, 75)], c=ZERO)
    assert r["reason"][0] == "stop" and abs(r["r"][0] + 1) < 1e-9


def test_target_through_fill_required():
    exact = run_a([(100, 100, 100, 100), (100, 140, 99, 139)], c=ZERO)
    assert exact["reason"][0] != "target"           # touch only: no fill
    thru = run_a([(100, 100, 100, 100), (100, 140.25, 99, 139)], c=ZERO)
    assert thru["reason"][0] == "target" and abs(thru["r"][0] - 1.6) < 1e-9


def test_breakeven_next_bar():
    # bar1 reaches +1R, bar2 returns to entry -> break-even exit at 0R
    r = run_a([(100, 100, 100, 100), (100, 125, 100.5, 124), (124, 124, 99, 99.5)], c=ZERO)
    assert r["reason"][0] == "breakeven" and abs(r["r"][0]) < 1e-9


def test_same_bar_be_not_effective():
    # +1R and back to entry inside the same bar: BE not yet active -> trade continues
    r = run_a([(100, 100, 100, 100), (100, 126, 99, 101), (101, 101, 101, 101)], c=ZERO)
    assert r["reason"][0] == "time"


def test_ambiguous_bar_pessimistic_vs_optimistic():
    path = [(100, 100, 100, 100), (100, 141, 74, 100)]
    assert run_a(path, c=ZERO)["reason"][0] == "stop"
    assert run_a(path, c=ZERO, optimistic=True)["reason"][0] == "target"


def test_short_mirror():
    r = run_a([(100, 100, 100, 100), (100, 101, 59.75, 61)], d=-1, c=ZERO)
    assert r["reason"][0] == "target" and abs(r["r"][0] - 1.6) < 1e-9


def test_costs_applied():
    r = run_a([(100, 100, 100, 100), (100, 101, 74, 75)], c=BASE)
    # entry 100.25, stop 75.25 filled at 75.0, commission 0.225 pts
    assert abs(r["r"][0] - ((75.0 - 100.25 - 0.225) / 25)) < 1e-9


def test_gap_through_stop_fills_at_open():
    r = run_a([(100, 100, 100, 100), (100, 100, 99, 99), (60, 61, 59, 60)], c=ZERO)
    assert r["reason"][0] == "stop" and abs(r["r"][0] - (60 - 100) / 25) < 1e-9


def test_time_exit():
    r = run_a([(100, 100, 100, 100), (100, 110, 90, 105)], c=ZERO)
    assert r["reason"][0] == "time" and r["exit_k"][0] == TE and abs(r["r"][0] - 5 / 25) < 1e-9


def test_event_metric():
    up = run_a([(100, 100, 100, 100), (100, 125, 99, 120)], c=ZERO)
    dn = run_a([(100, 100, 100, 100), (100, 101, 75, 80)], c=ZERO)
    assert up["event"][0] == 1 and dn["event"][0] == 0


def test_model_b_partial_and_runner():
    m = mk([(100, 100, 100, 100), (100, 112.75, 99, 112), (112, 125.25, 111, 125)])
    m.VWAP[:] = 200.0  # far: runner falls back... VWAP >= e+S -> target = VWAP (not reached) -> time
    r = simulate_b(m, np.array([0]), np.array([1]), np.array([1]), c=ZERO)
    assert r["reason"][0] == "partial+time"
    m.VWAP[:] = 50.0   # VWAP below entry -> +2R runner target at 125, needs 125.25 -> filled
    r = simulate_b(m, np.array([0]), np.array([1]), np.array([1]), c=ZERO)
    assert r["reason"][0] == "partial+runner" and abs(r["r"][0] - 1.5) < 1e-9


def test_model_b_both_stopped():
    m = mk([(100, 100, 100, 100), (100, 101, 87.5, 88)])
    r = simulate_b(m, np.array([0]), np.array([1]), np.array([1]), c=ZERO)
    assert r["reason"][0] == "stop" and abs(r["r"][0] + 1) < 1e-9


def test_value_area_symmetric():
    h = np.array([10.0] * 10 + [12.0]); l = np.array([10.0] * 10 + [8.0]); v = np.ones(11)
    poc, vah, val = volume_profile(h, l, v)
    assert poc == 10.0 and val <= 10.0 <= vah


def test_tpo_poc():
    h = np.full(390, 101.0); l = np.full(390, 100.0)
    h[:30] = 105
    poc, vah, val = tpo_profile(h, l)
    assert 100.0 <= poc <= 101.0


# ---- v2 (interview) Model B exits
from engine import simulate_b2  # noqa: E402


def run_b2(path, **kw):
    m = mk(path)
    return simulate_b2(m, np.array([0]), np.array([1]), np.array([1]), c=ZERO, **kw)


def test_b2_full_stop():
    r = run_b2([(100, 100, 100, 100), (100, 101, 87.5, 88)])
    assert r["reason"][0] == "stop" and abs(r["r"][0] + 1) < 1e-9


def test_b2_breakeven_before_4r():
    r = run_b2([(100, 100, 100, 100), (100, 113, 100.5, 112), (112, 112, 99, 99)])
    assert r["reason"][0] == "breakeven" and abs(r["r"][0]) < 1e-9


def test_b2_main_target_then_runner_time():
    # +4R = 150; through-fill needs 150.25; runner held to time exit at last close 160
    r = run_b2([(100, 100, 100, 100), (100, 113, 100.5, 112), (112, 150.25, 111, 150), (150, 160, 150, 160)])
    assert r["reason"][0] == "main+runner_time" and r["hit4r"][0]
    assert abs(r["r"][0] - (0.8 * 50 + 0.2 * 60) / 12.5) < 1e-9


def test_b2_main_target_then_runner_be():
    r = run_b2([(100, 100, 100, 100), (100, 113, 100.5, 112), (112, 150.25, 111, 150), (150, 150, 99, 99)])
    assert r["reason"][0] == "main+runner_be" and abs(r["r"][0] - 0.8 * 50 / 12.5) < 1e-9


def test_b2_vwap_target():
    r = run_b2([(100, 100, 100, 100), (100, 113, 100.5, 112), (112, 120.5, 111, 120), (120, 120, 99, 99)],
               main_target=20.0)
    assert r["reason"][0] == "main+runner_be" and abs(r["r"][0] - 0.8 * 20 / 12.5) < 1e-9
