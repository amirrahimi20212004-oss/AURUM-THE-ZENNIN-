"""Synthetic tests for R1 event detection (no market data)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r1_events as R  # noqa: E402


def bars(path, wick=0.0):
    c = np.asarray(path, float)
    o = np.r_[c[0], c[:-1]]
    return o, np.maximum(o, c) + wick, np.minimum(o, c) - wick, c


def ev(path, u=10.0, wick=0.0, offset=0.0):
    o, h, l, c = bars(path, wick)
    return [e for e in R.detect(o, h, l, c, u, offset) if e["level"] in (100.0, 100.0 + offset)]


def test_cross_upward():
    e = ev([85, 88, 92, 96, 99, 100.5, 103])                  # armed (close <= 90), touches 100, closes 100.5 -> CROSS
    up = [x for x in e if x["direction"] == 1]
    assert len(up) == 1 and up[0]["type"] == "CROSS" and up[0]["complete_idx"] == 5


def test_reject_pure_touch_and_penetrated():
    pure = [x for x in ev([85, 92, 98, 100, 97, 94]) if x["direction"] == 1]       # touches exactly 100, falls to <= 95
    assert pure[0]["type"] == "REJECT_PURE_TOUCH" and not pure[0]["penetrated"]
    o, h, l, c = bars([85, 92, 98, 99.75, 97, 94])
    h[3] = 100.5                                                                  # wick beyond 100, close below
    e = [x for x in R.detect(o, h, l, c, 10.0) if x["level"] == 100.0 and x["direction"] == 1]
    assert e[0]["type"] == "REJECT_PENETRATED" and e[0]["penetrated"]


def test_not_armed_without_distance():
    e = [x for x in ev([95, 97, 99, 100.5, 102]) if x["direction"] == 1]           # never closed <= 90 -> not armed
    assert e == []


def test_same_bar_close_decides_cross():
    o, h, l, c = bars([85, 92, 98, 100.5])
    l[3] = 94.0                                                                   # dipped to L - D and closed above L
    e = [x for x in R.detect(o, h, l, c, 10.0) if x["level"] == 100.0 and x["direction"] == 1]
    assert e[0]["type"] == "CROSS"


def test_timeout_unresolved():
    path = [85, 92, 98] + [99.5] * 70                                              # hovers below L, never resolves
    o, h, l, c = bars(path)
    h[3] = 100.0
    e = [x for x in R.detect(o, h, l, c, 10.0) if x["level"] == 100.0 and x["direction"] == 1]
    assert e[0]["type"] == "UNRESOLVED" and e[0]["complete_idx"] is None


def test_rearm_required_for_second_event():
    # touch/reject, then touch again WITHOUT moving >= A away -> no second event; after re-arming -> second event
    near = [x for x in ev([85, 92, 98, 100, 94.5, 98, 100, 94]) if x["direction"] == 1]
    assert len(near) == 1
    far = [x for x in ev([85, 92, 98, 100, 94.5, 89, 95, 100, 94]) if x["direction"] == 1]
    assert len(far) == 2


def test_downward_mirror_and_placebo_offset():
    dn = [x for x in ev([115, 108, 102, 99.5, 97]) if x["direction"] == -1]
    assert dn[0]["type"] == "CROSS"
    pl = ev([75, 80, 86, 89, 90.5, 93], offset=-10.0)                              # placebo grid at ...90: same rules
    assert any(x["level"] == 90.0 and x["type"] == "CROSS" for x in pl)


def test_completion_window_ends_before_1530():
    path = [85] * 355 + [92, 98, 99, 99.5, 100.5]                                  # touch/cross at index >= 359 -> unresolved
    o, h, l, c = bars(path)
    e = [x for x in R.detect(o, h, l, c, 10.0) if x["level"] == 100.0 and x["direction"] == 1]
    assert all(x["type"] == "UNRESOLVED" or x["complete_idx"] <= R.LAST_COMPLETION_IDX for x in e)


def test_placebo_offsets_avoid_round_and_quarter_levels():
    off = R.PLACEBO_OFFSETS
    for q in (0, 25, 50, 75, 100):
        assert np.all(np.abs(off - q) >= 5)
