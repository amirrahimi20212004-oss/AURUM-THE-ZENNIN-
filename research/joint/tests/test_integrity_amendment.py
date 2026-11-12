"""Tests for Integrity Amendment 1 (synthetic data only)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / "research/joint"))
sys.path.insert(0, str(R / "research/joint/tests"))
import integrity as I  # noqa: E402
from test_joint import bars, synth_trades  # noqa: E402

ET = "America/New_York"


def _et(times):
    return pd.Series(pd.to_datetime(times).tz_localize(ET))


def test_halt_allows_historical_trading_until_1730_and_rejects_1731_1759():
    ok = I.halt_check(_et(["2012-03-07 17:00", "2012-03-07 17:15", "2012-03-07 17:29", "2012-03-07 17:30", "2012-03-07 18:00"]))
    assert ok["ok"] and ok["bars_1700_1730"] == 4
    bad = I.halt_check(_et(["2012-03-07 17:31", "2012-03-07 17:59"]))
    assert not bad["ok"] and bad["bars_in_halt_1731_1759"] == 2


def test_expiry_friday_gap_is_expected_only_with_the_right_pattern():
    m1 = bars(synth_trades(seed=3), "1min")
    d = pd.Timestamp("2013-03-15")                                     # NQH3 expiry Friday
    # the shared fixture's stop rule (hour >= 9 and minute >= 30) leaves NQH3 bars at hh:00-hh:29 after 10:00, so
    # impose the real pattern explicitly: the expiring contract stops at the 09:30 final settlement
    et = m1.ts.dt.tz_convert(ET)
    m1 = m1[~((I.J.trading_day(m1.ts) == d) & (m1.symbol == "NQH3") & (et.dt.hour * 60 + et.dt.minute >= 570))]
    st = I.expiry_friday_status(m1, [d])[d]
    assert st["expiring"] == "NQH3" and st["next"] == "NQM3"
    assert st["rth_bars_expiring"] == 0 and st["rth_bars_next"] >= 380 and st["inside_roll_window"] and st["expected_gap"]
    # if the next contract were missing too, the gap must NOT be treated as expected
    m2 = m1[~((I.J.trading_day(m1.ts) == d) & (m1.symbol == "NQM3"))]
    assert not I.expiry_friday_status(m2, [d])[d]["expected_gap"]
    # an ordinary missing day is never an expiry-Friday gap
    assert I.expiry_friday_status(m1, [pd.Timestamp("2013-03-13")]) == {}
