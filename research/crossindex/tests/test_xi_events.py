"""Synthetic tests for PSP/SMT event detection (no market data)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xi_events as X  # noqa: E402


def minutes(hour_specs, start="2019-03-05 09:00", n=60):
    """hour_specs: list of (open, high, low, close) per hour -> 1-min bars reproducing those OHLC exactly."""
    rows = []
    t0 = pd.Timestamp(start, tz=X.ET)
    for h, (o, hi, lo, c) in enumerate(hour_specs):
        for m in range(n):
            ts = t0 + pd.Timedelta(hours=h, minutes=m)
            if m == 0:
                v = (o, max(o, c), min(o, c), o)
            elif m == 1:
                v = (o, hi, lo, (o + c) / 2)
            elif m == n - 1:
                v = ((o + c) / 2, max(o, c), min(o, c), c)
            else:
                v = ((o + c) / 2,) * 4
            rows.append(dict(time=ts.tz_convert("UTC"), open=v[0], high=v[1], low=v[2], close=v[3]))
    return pd.DataFrame(rows)


def run(nq, es, n=60):
    P = X.pair(X.hourly(minutes(nq, n=n)), X.hourly(minutes(es, n=n)))
    return P, X.signals(P)


def test_transcript_example_es_strong():
    # hour 0 reference; hour 1: NQ bearish, ES bullish (PSP, ES strong); hour 2: NQ breaks hour-1 low, ES holds (SMT, ES strong)
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0), (100.0, 100.5, 99.0, 99.5)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8), (50.8, 51.2, 50.2, 51.0)]
    P, S = run(nq, es)
    h = S.index
    assert S.loc[h[1], "psp"] and S.loc[h[1], "psp_strong"] == "E"
    assert S.loc[h[2], "smt_low"] and S.loc[h[2], "smt_strong"] == "E"
    assert S.loc[h[1], "combined_aligned"] and S.loc[h[1], "combined_strong"] == "E"


def test_doji_is_no_psp_and_equality_is_protected():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.5), (100.5, 101, 99.5, 100.2)]   # hour 1 NQ doji; hour 2 equal low
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8), (50.8, 51.0, 49.9, 50.6)]           # hour 2 ES breaks low only
    P, S = run(nq, es)
    h = S.index
    assert not S.loc[h[1], "psp"] and S.loc[h[1], "doji_any"]
    assert not P.loc[h[2], "N_brk_low"] and P.loc[h[2], "N_eq_low"]                       # equality = protected
    assert S.loc[h[2], "smt_low"] and S.loc[h[2], "smt_strong"] == "N"


def test_both_break_or_neither_is_no_smt_and_outside_is_ambiguous():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 98.5, 100.0), (100, 102, 97, 99)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 48.5, 50.0), (50, 50.9, 49.0, 50.2)]
    P, S = run(nq, es)
    h = S.index
    assert not S.loc[h[1], "smt"]                         # both broke their lows
    assert S.loc[h[2], "outside_ambiguous"] and not S.loc[h[2], "smt"]


def test_invalid_hour_blocks_signals():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8)]
    P, S = run(nq, es, n=40)                               # 40 bars < 50 -> invalid
    assert not P["valid"].any() and not S.psp.any()


def test_non_consecutive_hours_do_not_combine():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0), (100, 101, 99.6, 100.2), (100.2, 100.5, 99.0, 99.5)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8), (50.8, 51.2, 50.2, 51.0), (51, 51.5, 50.5, 51.2)]
    Pq, Pe = X.hourly(minutes(nq)), X.hourly(minutes(es))
    drop = Pq.index[2]                                      # remove hour 2 entirely -> hour 3 is not consecutive to hour 1
    P = X.pair(Pq.drop(drop), Pe.drop(drop))
    S = X.signals(P)
    assert S.loc[P.index[1], "psp"] and not S.loc[P.index[1], "combined"]


def test_roll_hours_excluded():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8)]
    Hq, He = X.hourly(minutes(nq)), X.hourly(minutes(es))
    P = X.pair(Hq, He, roll_hours={Hq.index[1]})
    assert not P.loc[Hq.index[1], "valid"] and not X.signals(P).psp.any()


def test_misaligned_strong_index_is_combined_but_not_aligned():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0), (100.0, 100.5, 99.6, 100.3)]  # hour 2: NQ holds low
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8), (50.8, 51.0, 49.8, 50.1)]          # hour 2: ES breaks low
    P, S = run(nq, es)
    h = S.index
    assert S.loc[h[1], "combined"] and not S.loc[h[1], "combined_aligned"]


def test_trading_day_boundary_blocks_consecutiveness():
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8)]
    P = X.pair(X.hourly(minutes(nq, start="2019-03-05 17:00")), X.hourly(minutes(es, start="2019-03-05 17:00")))
    assert not P["prev_ok"].iloc[1]                        # 17:00 and 18:00 belong to different trading days


def test_two_sided_agreeing_divergence_is_smt():
    # transcript example plus ES higher high: low side (ES protects) and high side (ES breaks) both name ES
    nq = [(100, 101, 99, 100.5), (100.5, 101, 99.5, 100.0), (100.0, 100.5, 99.0, 99.5)]
    es = [(50, 51, 49, 50.5), (50.5, 51, 50.0, 50.8), (50.8, 51.2, 50.2, 51.0)]
    P, S = run(nq, es)
    h = S.index
    assert S.loc[h[2], "smt"] and S.loc[h[2], "smt_two_sided"] and S.loc[h[2], "smt_strong"] == "E"
    assert not S.loc[h[2], "outside_ambiguous"]
