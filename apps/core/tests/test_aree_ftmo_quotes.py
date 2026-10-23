"""FTMO read-only quote measurement: parsing and summaries (synthetic)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import ftmo_quotes as fq  # type: ignore[import-not-found]

HDR = "<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>"
OFF = fq.parse_offsets("2026-10-01:3,2026-11-02:2")


def test_server_offset_is_required_and_applied() -> None:
    rows = [HDR, "2026.10.20\t16:30:00.000\t5000.0\t5000.5\t\t\t6"]
    q = fq.parse(rows, OFF)
    assert q[0].t == datetime(2026, 10, 20, 13, 30, tzinfo=UTC)
    with pytest.raises(ValueError):
        fq.parse(["2026.09.20\t16:30:00.000\t1\t2\t\t\t6"], OFF)


def test_one_sided_ticks_carry_the_other_side_and_early_ticks_drop() -> None:
    rows = [
        HDR,
        "2026.10.20\t16:30:00.000\t5000.0\t\t\t\t2",  # ask unknown: dropped
        "2026.10.20\t16:30:01.000\t\t5000.5\t\t\t4",
        "2026.10.20\t16:30:02.000\t5000.2\t\t\t\t2",
    ]
    q = fq.parse(rows, OFF)
    assert [(x.bid, x.ask) for x in q] == [(5000.0, 5000.5), (5000.2, 5000.5)]


def test_summary_windows_in_new_york_time_and_crossed_quotes_reported() -> None:
    t0 = datetime(2026, 10, 20, 13, 30, tzinfo=UTC)  # 09:30 ET (EDT)
    qs = [
        fq.Quote(t0, 5000.0, 5000.5),
        fq.Quote(t0.replace(second=10), 5000.0, 5000.0),
        fq.Quote(t0.replace(minute=31), 5000.0, 5001.0),
    ]
    s = fq.summarise(qs, "US500.cash")
    w = s["open_0930_0935"]
    assert w["ticks"] == 2 and w["crossed_or_zero"] == 1
    assert w["median_bp"] == pytest.approx(2.0, rel=1e-3)


def test_fix_window_is_never_summarised_for_gold_in_any_dst_regime() -> None:
    # 2026-03-11: US on summer time, UK not yet -> fix = 11:30-12:30 ET
    inside = datetime(2026, 3, 11, 15, 45, tzinfo=UTC)
    outside = datetime(2026, 3, 11, 17, 0, tzinfo=UTC)
    assert fq.in_fix_window(inside) and not fq.in_fix_window(outside)
    s = fq.summarise(
        [fq.Quote(inside, 2000.0, 2000.3), fq.Quote(outside, 2000.0, 2000.4)], "XAUUSD"
    )
    assert s["ny_1130_1600"]["ticks"] == 1


def test_quality_reports_stale_gaps_duplicates_and_order() -> None:
    t0 = datetime(2026, 10, 20, 13, 30, tzinfo=UTC)  # 09:30 ET
    qs = [
        fq.Quote(t0, 1.0, 1.1),
        fq.Quote(t0, 1.0, 1.1),
        fq.Quote(t0.replace(minute=32), 1.0, 1.1),
        fq.Quote(t0.replace(minute=31), 1.0, 1.1),
    ]
    r = fq.quality(qs, "US500.cash")
    assert r["duplicate_timestamps"] == 1 and r["non_monotonic"] == 1
    w = r["by_session_and_window"]["2026-10-20"]["open_0930_0935"]  # type: ignore[index]
    assert w["max_gap_s"] == 120.0 and w["stale_seconds"] == 60.0
