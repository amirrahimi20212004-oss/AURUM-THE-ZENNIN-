"""Synthetic tests for the TPI Stage I catalogue (no market data)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "research/two_model/src"))
import tpi_catalogue as T  # noqa: E402

U30, U1 = 10.0, 1.0          # A = 5 points


def bars(path, wick=0.0, vol=10.0):
    c = np.asarray(path, float)
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + wick, np.minimum(o, c) - wick
    return o, h, l, c, np.full(len(c), vol), np.zeros(len(c), bool)


def scan(path, L=100.0, side=1, avail=0, arm_from=0, typ="PD", name="PD_H", **kw):
    o, h, l, c, v, imp = bars(path, **kw)
    return T.scan_level(o, h, l, c, v, imp, (typ, L, side, avail, arm_from, name), U30, U1)


def types(rows):
    return [r["event_type"] for r in rows]


def test_failed_breakout_and_wick_failure():
    r = scan([94, 96, 99, 100.5, 101, 99.5, 98])                    # armed at 94 (<= 95); breach; close back <= 99.75
    assert types(r) == ["FAILED_BREAKOUT"] and r[0]["event_idx"] == 5 and r[0]["breach_idx"] == 3
    o, h, l, c, v, imp = bars([94, 96, 99, 99.5, 97])
    h[3] = 100.5                                                     # wick breach, close back inside on the same bar
    r2 = T.scan_level(o, h, l, c, v, imp, ("PD", 100.0, 1, 0, 0, "PD_H"), U30, U1)
    assert types(r2) == ["FAILED_BREAKOUT"] and r2[0]["event_idx"] == 3 and r2[0]["bars_breach_to_event"] == 0


def test_not_armed_without_distance_and_rearm():
    assert scan([97, 98, 99, 100.5, 99.5]) == []                    # never closed <= 95
    r = scan([94, 96, 100.5, 99.5, 98, 100.5, 99.5, 94, 99, 100.5, 99.5])
    assert types(r) == ["FAILED_BREAKOUT", "FAILED_BREAKOUT"]        # second breach at idx 5 ignored (not re-armed)
    assert r[1]["breach_idx"] == 9 and r[1]["episode"] == 2


def test_acceptance_held_failed_acceptance_and_reclaim():
    acc = [94, 98, 100.5, 101, 101, 101, 101]
    held = scan(acc + [102] * 61)
    assert types(held) == ["ACCEPTANCE", "ACCEPTANCE_HELD"] and held[0]["event_idx"] == 6 and held[1]["event_idx"] == 66
    fa = scan(acc + [102] * 10 + [99.5] + [99] * 5 + [101] * 5)
    assert types(fa) == ["ACCEPTANCE", "FAILED_ACCEPTANCE", "RECLAIM"]
    assert fa[1]["event_idx"] == 17 and fa[2]["event_idx"] == 27
    assert "reclaim" not in " ".join(k for k in fa[1] if fa[1][k] is not None).lower() or fa[1].get("fail_idx") is None


def test_unresolved_and_censored():
    r = scan([94, 98, 100.5] + [100.0] * 40)                         # hovers at L: neither 5 closes beyond nor inside
    assert types(r) == ["BREACH_UNRESOLVED"] and r[0]["event_idx"] == 2 + T.FAIL_WIN
    r2 = scan([94, 98, 100.5, 100.0, 100.0])
    assert types(r2) == ["BREACH_CENSORED"]
    r3 = scan([94, 98, 100.5, 101, 101, 101, 101, 102])
    assert types(r3) == ["ACCEPTANCE", "ACCEPTANCE_CENSORED"]


def test_downside_mirror():
    r = scan([106, 104, 101, 99.5, 99, 100.5], side=-1, name="PD_L")
    assert types(r) == ["FAILED_BREAKOUT"] and r[0]["side"] == -1 and r[0]["dist_event_u30"] < 0


def test_availability_respected():
    path = [94, 98, 100.5, 99.5] + [94] + [98] * 30 + [100.5, 99.5]
    r = scan(path, avail=30, typ="OR30", name="OR30_H")
    assert all(x["breach_idx"] >= 30 for x in r) and len(r) == 1


def test_session_level_dynamic():
    o, h, l, c, v, imp = bars([100, 105, 110, 104, 106, 110.5, 109, 103])
    r = T.scan_level(o, h, l, c, v, imp, ("SESSION", None, 1, 1, 0, "SESSION_H"), U30, U1)
    assert len(r) == 1 and r[0]["level"] == 110.0 and r[0]["event_type"] == "FAILED_BREAKOUT"


def test_swing_pivot_confirmation():
    h = np.r_[np.full(15, 100.0), np.full(15, 101.0), np.full(15, 105.0), np.full(15, 102.0), np.full(15, 101.5), np.full(15, 100.0)]
    l = h - 1
    sw = T.swing_levels(h, l)
    hi = [x for x in sw if x[2] == 1]
    assert len(hi) == 1 and hi[0][1] == 105.0 and hi[0][3] == 15 * 5 and hi[0][4] == 30


def test_touch_count_sweep_and_weakening():
    # three separated touches with shrinking reactions (to 90, 93, 94 -> 1.0, 0.7, 0.6 u30), then a sweep that fails
    path = [94, 99.9, 97, 90, 97, 99.9, 96, 93, 97, 99.9, 97, 94, 98, 100.5, 99.5]
    o, h, l, c, v, imp = bars(path)
    lev = ("PD", 100.0, 1, 0, 0, "PD_H")
    r = T.scan_level(o, h, l, c, v, imp, lev, U30, U1)
    fb = [x for x in r if x["event_type"] == "FAILED_BREAKOUT"][0]
    assert fb["prior_touch_count"] == 3 and T.subtype(fb) == "LIQUIDITY_SWEEP" and fb["weakening"]
    rt = T.repeated_tests(o, h, l, c, lev, U30)
    assert [x["test_number"] for x in rt] == [2, 3, 4]
    assert rt[1]["weakening"] and rt[2]["weakening"]


def test_fatigue_break_subtype():
    path = [94, 99.9, 97, 90, 97, 99.9, 96, 93, 97, 99.9, 97, 94, 98, 100.5, 101, 101, 101, 101] + [102] * 61
    o, h, l, c, v, imp = bars(path)
    rows = T.detect_session(o, h, l, c, v, imp, dict(PD_H=100.0), U30, U1)
    acc = [x for x in rows if x["level_name"] == "PD_H" and x["event_type"] == "ACCEPTANCE"][0]
    assert acc["subtype"] == "FATIGUE_BREAK" and acc["trap_role"] == "TRAP" and "defenders" in acc["cohort"]


def test_displacement_rejection_and_held():
    o, h, l, c, v, imp = bars([100, 100, 104, 103, 101.5, 101])     # +4 in one bar (>= 3 u1), close at its high
    r = T.displacements(o, h, l, c, v, imp, U1)
    assert [x["event_type"] for x in r][:2] == ["DISPLACEMENT", "RAPID_REJECTION"] and r[1]["event_idx"] == 4
    assert r[0]["event_idx"] == 2 and r[1]["rejection_price"] == 102.0
    o, h, l, c, v, imp = bars([100, 100, 104] + [104.5] * 11)
    r2 = T.displacements(o, h, l, c, v, imp, U1)
    assert [x["event_type"] for x in r2] == ["DISPLACEMENT", "DISPLACEMENT_HELD"]


def test_trapped_volume_proxy_by_hand():
    o = np.array([94, 94, 99, 99, 101.0]); c = np.array([94, 99, 99, 101, 99.5])
    h = np.array([94, 99, 99, 102, 101.0]); l = np.array([94, 94, 99, 99, 99.5]); v = np.array([5, 5, 5, 30, 20.0])
    r = T.scan_level(o, h, l, c, v, np.zeros(5, bool), ("PD", 100.0, 1, 0, 0, "PD_H"), U30, U1)[0]
    # bar 2: range 99..102, beyond 100 = 2/3 -> 20; bar 3: range 99.5..101, beyond = 1/1.5 -> 13.333
    assert r["event_type"] == "FAILED_BREAKOUT" and r["tv_beyond"] == pytest.approx(20 + 13.3333333, rel=1e-6)
    assert r["vwap_beyond"] == pytest.approx((20 * 101 + 13.3333333 * 100.5) / 33.3333333, rel=1e-6)


def test_value_area_identical_to_engine():
    import engine
    rng = np.random.default_rng(3)
    for _ in range(20):
        counts = rng.integers(0, 50, rng.integers(5, 60)).astype(float)
        counts[rng.integers(len(counts))] += 1
        assert T._value_area(counts, 1000.0) == engine._value_area(counts, 1000.0)


def test_causal_truncation_property():
    """Every row with event bar <= cut is identical when the session is truncated after the cut."""
    rng = np.random.default_rng(11)
    for trial in range(25):
        c = 100 + np.cumsum(rng.normal(0, 0.8, T.N_RTH)).round(2) // 0.25 * 0.25
        o = np.r_[c[0], c[:-1]]
        h, l = np.maximum(o, c) + rng.uniform(0, 1, T.N_RTH) // 0.25 * 0.25, np.minimum(o, c) - rng.uniform(0, 1, T.N_RTH) // 0.25 * 0.25
        v = rng.integers(1, 100, T.N_RTH).astype(float)
        imp = np.zeros(T.N_RTH, bool)
        fx = dict(PD_H=float(c[0] + 6), PD_L=float(c[0] - 6), ON_H=float(c[0] + 3), ON_L=float(c[0] - 3), VAH=float(c[0] + 2), VAL=float(c[0] - 2))
        full = T.detect_session(o, h, l, c, v, imp, fx, 4.0, 0.8)
        key = lambda r: (r["level_name"], r["side"], r["event_type"], r["event_idx"], r["breach_idx"])
        for cut in rng.integers(40, T.N_RTH, 6):
            part = T.detect_session(o[:cut + 1], h[:cut + 1], l[:cut + 1], c[:cut + 1], v[:cut + 1], imp[:cut + 1], fx, 4.0, 0.8)
            pm = {key(r): r for r in part}
            for r in full:
                if r["event_idx"] <= cut and not r["event_type"].endswith("CENSORED"):
                    q = pm.get(key(r))
                    assert q is not None, (trial, cut, key(r))
                    for f, x in r.items():
                        y = q.get(f)
                        assert (x == y) or (isinstance(x, float) and isinstance(y, float) and np.isnan(x) and np.isnan(y)), (key(r), f, x, y)


def test_leading_missing_bars_fire_nothing():
    o, h, l, c, v, imp = bars([94, 96, 100.5, 99.5])
    for a in (o, h, l, c):
        a[:2] = np.nan
    assert T.scan_level(o, h, l, c, v, imp, ("PD", 100.0, 1, 0, 0, "PD_H"), U30, U1) == []


def test_protected_guard():
    import build_catalogue as B
    for n in ("NQ_mbp-1_1302_20220728T1330.dbn.zst", "NQ_tick_2023-05-01.parquet", "NQ_1m_2022_2026.parquet", "x_2024-01-02.parquet"):
        with pytest.raises(PermissionError):
            B.guard(Path("/tmp") / n)
    assert B.guard(Path("/tmp/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst"))
