"""Synthetic tests for Stage I.5 functions (no market data)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s15lib as S  # noqa: E402


def ev(rows):
    return pd.DataFrame(rows, columns=["event_id", "session", "side", "level", "level_type", "breach_idx", "event_idx", "u30"])


def test_research_class():
    assert S.research_class("FAILED_BREAKOUT", "PD", "") == "PRIMARY"
    assert S.research_class("FAILED_ACCEPTANCE", "OR30", "") == "PRIMARY"
    assert S.research_class("FAILED_BREAKOUT", "SESSION", "") == "EXCLUDED_CLASS"
    assert S.research_class("FAILED_BREAKOUT", "SWING", "LIQUIDITY_SWEEP") == "EXCLUDED_CLASS"
    assert S.research_class("RAPID_REJECTION", "DISP", "") == "EXCLUDED_CLASS"
    assert S.research_class("RECLAIM", "VA", "") == "SECONDARY"
    assert S.research_class("ACCEPTANCE", "ON", "FATIGUE_BREAK") == "SECONDARY"
    assert S.research_class("ACCEPTANCE", "ON", "") == "CONTEXT"
    assert S.research_class("ACCEPTANCE_HELD", "PD", "") == "CONTROL"
    assert S.research_class("BREACH_CENSORED", "PD", "") == "CENSORED"


def test_cluster_join_and_split_rules():
    d = ev([("a", "s", 1, 100.0, "PD", 10, 12, 10.0),     # leader
            ("b", "s", 1, 104.0, "ON", 20, 22, 10.0),     # within G (20 <= 12+30) and D (4 <= 5) -> joins
            ("c", "s", 1, 110.0, "VA", 25, 27, 10.0),     # D: min |110-100|,|110-104| = 6 > 5 -> new
            ("d", "s", -1, 104.0, "OR30", 21, 23, 10.0),  # other side -> new
            ("e", "s", 1, 101.0, "PD", 60, 61, 10.0)])    # 60 > 22+30 -> new
    r = S.cluster_events(d).set_index("event_id")
    assert r.at["a", "episode_id"] == r.at["b", "episode_id"] and r.at["b", "episode_rank"] == 2
    assert len({r.at[x, "episode_id"] for x in "acde"}) == 4


def test_cluster_is_causal_prefix_stable():
    rng = np.random.default_rng(0)
    rows = []
    for i in range(60):
        b = int(rng.integers(0, 380))
        rows.append((f"e{i}", "s", int(rng.choice([-1, 1])), float(100 + rng.normal(0, 8)), "PD", b, b + int(rng.integers(0, 30)), 10.0))
    d = ev(rows)
    full = S.cluster_events(d).set_index("event_id")
    for cut in (100, 200, 300):
        part = S.cluster_events(d[d.event_idx <= cut]).set_index("event_id")
        for k in part.index:
            assert part.at[k, "episode_id"] == full.at[k, "episode_id"]


def test_overlap_edges():
    d = ev([("a", "s", 1, 100.0, "PD", 10, 20, 10.0), ("b", "s", 1, 140.0, "ON", 15, 25, 10.0), ("c", "s", -1, 90.0, "VA", 30, 31, 10.0)])
    d = S.cluster_events(d)
    e = S.interval_overlap_edges(d)
    assert len(e) == 1 and e.relation.iloc[0] == "SAME_SIDE_OTHER_EPISODE"


def test_placebo_levels_exclusion_dedup_rounding():
    fx = dict(PD_H=100.0, PD_L=80.0, ON_H=np.nan, ON_L=np.nan, VAH=95.0, VAL=85.0, OR30_H=np.nan, OR30_L=np.nan)
    av = {k: (0, 0) for k in fx}
    lv = S.placebo_levels(fx, 4.0, av)
    real = [v for v in fx.values() if np.isfinite(v)]
    for _, p, side, *_ in lv:
        assert min(abs(p - q) for q in real) >= 4.0 and p % 0.25 == 0
    for i, a in enumerate(lv):
        for b in lv[:i]:
            if a[2] == b[2]:
                assert abs(a[1] - b[1]) >= 2.0


def test_match_sets():
    A = pd.DataFrame(dict(date=["d", "d", "d"], dir=[1, 1, -1], minute=[10, 40, 10]))
    B = pd.DataFrame(dict(date=["d", "d"], dir=[1, -1], minute=[14, 30]))
    a, b = S.match_sets(A, B)
    assert abs(a - 1 / 3) < 1e-12 and b == 0.5


def test_bv2_rule_matches_signals_logic():
    h = np.array([101, 99, 99, 100]); l = np.array([97, 94, 95, 96]); c = np.array([99, 96, 98, 99])
    out = S.bv2_rule(h, l, c, val=95.0, vah=100.0)
    # bar 0: h 101 > 100 and 95 <= 99 <= 100 -> short; bar 1: l 94 < 95, c 96 inside -> long; bar 2/3 nothing
    assert out == [(0, -1), (1, 1)]


def test_five_min_aggregation():
    o = np.arange(10.0); h = o + 1; l = o - 1; c = o + 0.5
    O, H, L, C = S.five_min(o, h, l, c)
    assert list(O) == [0, 5] and list(H) == [5, 10] and list(L) == [-1, 4] and list(C) == [4.5, 9.5]
