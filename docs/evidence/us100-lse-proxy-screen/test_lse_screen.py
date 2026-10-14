"""Hand-built toy tests for lse_screen.py (code behaviour only, never strategy performance)."""

from __future__ import annotations

import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lse_screen as L  # noqa: E402

P, B = L.P, L.B
MON = date(2024, 3, 4)


@pytest.fixture(autouse=True)
def toy_scale(monkeypatch):
    """Toy prices near 1000 move 2% per step; relax the 0.3% roll rule except where it is under test."""
    monkeypatch.setattr(L, "ROLL_JUMP", 1.0)


def utc_ms(d: date, minute: int, sec: float = 0.0) -> int:
    dt = datetime(d.year, d.month, d.day, minute // 60, minute % 60, tzinfo=B.NY) + timedelta(seconds=sec)
    return int(dt.astimezone(timezone.utc).timestamp() * 1000)


def bar_session(closes, d=MON, V=100.0, ohlc=None):
    """One bar per RTH minute; o=h=l=c=close unless ohlc maps minute index -> (o,h,l,c)."""
    full = list(closes) + [closes[-1]] * (P.RTH_MINUTES - len(closes))
    k = {"ms": np.array([utc_ms(d, P.RTH_OPEN + i) for i in range(len(full))], dtype=np.int64)}
    o, h, lo, c = [], [], [], []
    for i, x in enumerate(full):
        oo, hh, ll, cc = (ohlc or {}).get(i, (x, x, x, x))
        o.append(oo), h.append(hh), lo.append(ll), c.append(cc)
    k.update(o=np.array(o), h=np.array(h), l=np.array(lo), c=np.array(c), v=np.ones(len(full)))
    s = L.build_bar_sessions(k)[0]
    s.V = V
    return s


OPEN15 = [1000.0] * 15
SHORT = OPEN15 + [1020, 1021, 1022, 1023, 1024, 1025, 1018]  # arms 09:45, H1 short signal 09:51
BASE = L.L2_COSTS[0]
ZERO = L.BarCost("zero", 0.0, 0.0)


def test_ny_day_minute_matches_scalar_conversion_across_dst():
    rnd = random.Random(1)
    ms = np.array(sorted(rnd.randrange(1_457_000_000_000, 1_790_000_000_000) for _ in range(3000)), dtype=np.int64)
    day, minute = L.ny_day_minute(ms)
    for m, dn, mi in zip(ms[::7], day[::7], minute[::7]):
        assert (L.day_of(dn), int(mi)) == B.ny_minute(int(m))


def test_bar_short_target_needs_trade_through_and_pays_entry_cost_only():
    s = bar_session(SHORT + [1017, 1012, 1009, 1008.75])  # target 1017-0.125-8 = 1008.875
    t = L.simulate_bars(s, P.CONFIGS[0], BASE)[0][0]
    assert (t.direction, t.signal_bar_ny, t.entry_fill, t.target) == ("short", "09:51", 1016.875, 1008.875)
    assert t.exit_reason == "time_flat"  # 1008.75 is not a full tick through 1008.875
    s = bar_session(SHORT + [1017, 1012, 1008.5])
    t = L.simulate_bars(s, P.CONFIGS[0], BASE)[0][0]
    assert (t.exit_reason, t.exit_fill, t.net, t.gross) == ("target", 1008.875, 8.0, 8.125)


def test_bar_stop_first_when_both_touched_and_flagged():
    ohlc = {23: (1017, 1030, 1000, 1015)}  # bar after entry touches both stop and target
    t = L.simulate_bars(bar_session(SHORT + [1017, 1015], ohlc=ohlc), P.CONFIGS[0], ZERO)[0][0]
    assert (t.exit_reason, t.ambiguous, t.exit_fill, t.net) == ("stop", True, 1025.0, -8.0)


def test_bar_stop_gap_fills_at_open_plus_cost():
    ohlc = {23: (1030, 1031, 1029, 1030)}
    t = L.simulate_bars(bar_session(SHORT + [1017, 1030], ohlc=ohlc), P.CONFIGS[0], BASE)[0][0]
    assert (t.exit_reason, t.exit_fill) == ("stop", 1030.125)
    assert t.net == pytest.approx(1016.875 - 1030.125)


def test_bar_time_exit_at_1555_open_and_commission():
    t = L.simulate_bars(bar_session(SHORT + [1017] + [1015] * 400), P.CONFIGS[0], L.L2_COSTS[4])[0][0]
    assert t.exit_reason == "time_flat" and t.exit_time_utc.endswith("20:55:00+00:00")
    assert t.entry_fill == 1016.625 and t.exit_fill == 1015.375
    assert t.net == pytest.approx(1016.625 - 1015.375 - 1.0)  # 0.5 pt commission per side
    assert t.exec_cost == pytest.approx(t.gross - t.net)


def test_bar_and_tick_simulators_produce_the_same_first_signal():
    rnd = random.Random(7)
    checked = 0
    for _ in range(60):
        px, path = 1000.0, []
        for _ in range(P.RTH_MINUTES):
            px += rnd.choice([-3, -2, -1, 0, 1, 2, 3]) * 1.0
            path.append(px)
        bs = bar_session(path, V=60.0)
        ticks = [(utc_ms(MON, P.RTH_OPEN + i), c, c + 1.0) for i, c in enumerate(path)]
        ts = P.make_session(MON, [t[0] for t in ticks], [t[1] for t in ticks], [t[2] for t in ticks],
                            [P.RTH_OPEN + i for i in range(len(path))])
        ts.V = 60.0
        for cfg in P.CONFIGS:
            a = L.simulate_bars(bs, cfg, ZERO)[0]
            b = P.simulate(ts, cfg, P.COSTS[0])[0]
            if a or b:
                assert (a[0].signal_bar_ny, a[0].direction) == (b[0].signal_bar_ny, b[0].direction)
                checked += 1
    assert checked > 20


def test_bar_trade_helper_matches_simulator_exit():
    s = bar_session(SHORT + [1017, 1012, 1008.5])
    t = L.simulate_bars(s, P.CONFIGS[0], BASE)[0][0]
    i = 22  # 09:52 entry bar
    net, j = L.bar_trade(s, i, -1, t.S, 1.0, 0.125)
    assert net == pytest.approx(t.net) and s.bars[j].m == P.RTH_OPEN + 24


def test_tick_trade_helper_matches_frozen_simulator():
    ticks = [(m, b, b + 1.0) for m, b in enumerate(SHORT + [1017, 1012, 1008, 1009])]
    full = ticks + [(len(ticks) + i, 1009.0, 1010.0) for i in range(P.RTH_MINUTES - len(ticks))]
    s = P.make_session(MON, [utc_ms(MON, P.RTH_OPEN + m) for m, _, _ in full], [b for _, b, _ in full],
                       [a for _, _, a in full], [P.RTH_OPEN + m for m, _, _ in full])
    s.V = 100.0
    t = P.simulate(s, P.CONFIGS[0], P.COSTS[0])[0][0]
    mins = np.asarray(s.minute)
    arr = {"ms": np.asarray(s.ms), "bid": np.asarray(s.bid), "ask": np.asarray(s.ask), "flat": int(np.nonzero(mins >= P.FLAT)[0][0])}
    net, _ = L.tick_trade(s, arr, 22, -1, t.S, 1.0)
    assert net == pytest.approx(t.net) == 8.0


def test_roll_artifact_and_eligibility_rules(monkeypatch):
    monkeypatch.setattr(L, "ROLL_JUMP", 0.003)
    s = bar_session([1000.0] * 100 + [1004.0] * 290)  # 0.4% jump between consecutive bars
    assert (s.eligible, s.reason) == (False, "roll_artifact_jump_gt_0.3pct")
    assert bar_session([1000.0] * 100 + [1002.0] * 290).eligible  # 0.2%: kept
    assert bar_session([1000.0], d=date(2018, 12, 5)).reason == "nyse_holiday"  # extended 2016-2020 list


def test_l1_session_quality_rule_amendment_a1():
    n = P.RTH_MINUTES
    ms = np.array([utc_ms(MON, P.RTH_OPEN + i) for i in range(n)], dtype=np.int64)
    bid = 1000.0 + np.arange(n) * 0.0
    for vol, ask, ok in ((np.zeros(n), bid + 0.1, False), (np.ones(n), bid + 0.1, False),
                         (np.ones(n), bid + np.r_[[1.9, 2.0] * (n // 2)], True)):
        s = L.l1_sessions({"us": ms * 1000, "bid": bid, "ask": ask, "vol": vol})[0]
        assert s.eligible is ok and (ok or s.reason == "non_quote_data")


def test_holm_and_bootstrap():
    adj = L.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": None})
    assert adj == {"a": 0.03, "b": 0.06, "c": 0.06, "d": None}
    assert L.stationary_bootstrap_p([1.0] * 50, n=500) == 0.0
    assert L.stationary_bootstrap_p([-1.0] * 50, n=500) == 1.0
    x = [1.0, -0.5] * 40
    assert L.stationary_bootstrap_p(x, n=500) == L.stationary_bootstrap_p(x, n=500)  # deterministic seed


def test_random_timing_null_is_deterministic_and_respects_trade_counts():
    s = bar_session(SHORT + [1017, 1012, 1008.5])
    n1 = L.null_random_timing("bars", [s], {MON.isoformat(): 2}, P.CONFIGS[0], n=20)
    n2 = L.null_random_timing("bars", [s], {MON.isoformat(): 2}, P.CONFIGS[0], n=20)
    assert (n1 == n2).all() and len(n1) == 20
    assert (L.null_random_timing("bars", [s], {}, P.CONFIGS[0], n=5) == 0).all()


def test_frozen_protocol_unchanged():
    L.check_frozen()
