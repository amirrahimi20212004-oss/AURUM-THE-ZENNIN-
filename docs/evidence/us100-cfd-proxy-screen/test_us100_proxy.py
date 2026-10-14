"""Deterministic toy-data tests for the US100 CFD proxy screen.

Every price here is hand-built. These tests check code behaviour (ingestion,
audit, bar building, fill sides, tick sequencing, costs, verdict rules), never
strategy performance. Run: python3 -m pytest -q test_us100_proxy.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import backtest_us100_proxy as P  # noqa: E402
import build_us100_1m_bars as B  # noqa: E402

MON = date(2024, 3, 4)  # an ordinary Monday (EST, UTC-5)


def utc_ms(d: date, minute: int, sec: float = 0.0) -> int:
    dt = datetime(d.year, d.month, d.day, minute // 60, minute % 60, tzinfo=B.NY) + timedelta(seconds=sec)
    return int(dt.astimezone(timezone.utc).timestamp() * 1000)


def session_from(
    ticks: Sequence[Tuple[int, float, float, float]], d: date = MON, V: Optional[float] = 100.0
) -> P.Session:
    """ticks: (NY minute, second, bid, ask)."""
    ms = [utc_ms(d, m, s) for m, s, _, _ in ticks]
    s = P.make_session(d, ms, [b for _, _, b, _ in ticks], [a for _, _, _, a in ticks], [m for m, _, _, _ in ticks])
    s.V = V
    return s


def path_ticks(
    closes: Sequence[float], spread: float = 1.0, extra: Optional[dict] = None
) -> List[Tuple[int, float, float, float]]:
    """One tick per RTH minute from 09:30 (bid = close). ``extra`` maps minute -> list of extra (sec, bid, ask)."""
    out = []
    full = list(closes) + [closes[-1]] * (P.RTH_MINUTES - len(closes))
    for i, c in enumerate(full):
        m = P.RTH_OPEN + i
        out.append((m, 0.0, c, c + spread))
        for sec, b, a in (extra or {}).get(m, []):
            out.append((m, sec, b, a))
    return out


OPEN15 = [1000.0] * 15  # 09:30-09:44 at the fair price
SHORT_SETUP = OPEN15 + [1020, 1021, 1022, 1023, 1024, 1025, 1018]  # arm 09:45, rise, break at 09:51
LONG_SETUP = OPEN15 + [980, 979, 978, 977, 976, 975, 982]  # mirror


def run(sess: P.Session, cfg: P.Cfg = P.CONFIGS[0], cost: P.Cost = P.COSTS[0], gaps=()):
    return P.simulate(sess, cfg, cost, gaps)


# ---------------------------------------------------------------------------
# ingestion and audit
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expect",
    [
        ("1709562600", 1709562600000),
        ("1709562600123", 1709562600123),
        ("1709562600123456", 1709562600123),
        ("1709562600123456789", 1709562600123),
        ("2024-03-04T14:30:00.123Z", 1709562600123),
        ("2024-03-04 14:30:00+00:00", 1709562600000),
        (1709562600123, 1709562600123),
    ],
)
def test_parse_time_units(raw, expect):
    assert B.parse_time_ms(raw, False) == expect


def test_parse_time_rejects_naive_and_non_utc():
    with pytest.raises(B.DataStop):
        B.parse_time_ms("2024-03-04T14:30:00", False)
    with pytest.raises(B.DataStop):
        B.parse_time_ms("2024-03-04T09:30:00-05:00", False)
    assert B.parse_time_ms("2024-03-04T14:30:00", True) == 1709562600000


def toy_day_rows(d: date, shift_min: int = 0) -> List[Tuple[int, float, float]]:
    """07:30-11:30 NY: 1 tick/min, 5 ticks/min in 09:30-09:34 (opening spike), plus RTH to 16:00."""
    rows = []
    for m in range(7 * 60 + 30, 16 * 60):
        n = 5 if 570 <= m < 575 else 1
        for k in range(n):
            rows.append((utc_ms(d, m, k * 10) + shift_min * 60_000, 1000.0 + (m % 7), 1001.0 + (m % 7)))
    return rows


def write_run(
    tmp: Path,
    days: Sequence[List[Tuple[int, float, float]]],
    manifest_counts: Optional[List[int]] = None,
    header=("time_msc", "bid", "ask", "flags"),
) -> Path:
    raw = tmp / "raw"
    raw.mkdir()
    entries = []
    for i, rows in enumerate(days):
        name = f"US100_chunk_{i:03d}.csv"
        with open(raw / name, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            for t, b, a in rows:
                w.writerow([t, b, a, 6])
        entries.append({"file": name, "rows": manifest_counts[i] if manifest_counts else len(rows)})
    total = sum(e["rows"] for e in entries)
    (raw / "run_manifest.json").write_text(json.dumps({"run_id": B.RUN_ID, "chunks": entries, "total_rows": total}))
    return raw


@pytest.fixture
def two_days():
    return [toy_day_rows(MON), toy_day_rows(MON + timedelta(days=1))]


def audit(raw: Path, monkeypatch, expected: int) -> dict:
    monkeypatch.setattr(B, "EXPECTED_ROWS", expected)
    return B.run_audit(B.discover(raw))


def test_discover_detects_columns_and_manifest(tmp_path, two_days):
    raw = write_run(tmp_path, two_days)
    spec = B.discover(raw)
    assert (spec.time_col, spec.bid_col, spec.ask_col, spec.flag_col) == ("time_msc", "bid", "ask", "flags")
    assert len(spec.chunks) == 2 and sum(spec.manifest_counts.values()) == spec.manifest_total
    with pytest.raises(B.DataStop):
        B.discover(raw, time_col="nope")


def test_discover_rejects_mixed_headers(tmp_path, two_days):
    raw = write_run(tmp_path, two_days)
    with open(raw / "US100_chunk_009.csv", "w") as fh:
        fh.write("time,bid,ask\n1,2,3\n")
    with pytest.raises(B.DataStop):
        B.discover(raw)


def test_clean_toy_run_passes_audit(tmp_path, monkeypatch, two_days):
    raw = write_run(tmp_path, two_days)
    res = audit(raw, monkeypatch, sum(map(len, two_days)))
    assert res["passed"], res["problems"]
    assert res["gaps_over_60s"] == 1  # the overnight jump between the two toy days
    assert any("gaps over 60 s" in n for n in res["notes"])  # 1 != 50: reported, not a stop
    assert res["clock_ratios"]["09:30"] == 5.0


def test_audit_stops_on_row_count_mismatch(tmp_path, monkeypatch, two_days):
    raw = write_run(tmp_path, two_days, manifest_counts=[len(two_days[0]) + 1, len(two_days[1])])
    res = audit(raw, monkeypatch, sum(map(len, two_days)))
    assert not res["passed"] and any("differ from the manifest" in p for p in res["problems"])
    res = audit(raw, monkeypatch, 10_229_203)
    assert any("expected" in p for p in res["problems"])


@pytest.mark.parametrize(
    "kind,needle",
    [
        ("order", "out-of-order"),
        ("invalid", "invalid quotes"),
        ("crossed", "ask < bid"),
        ("dup", "exact duplicate"),
    ],
)
def test_audit_stops_on_bad_rows(tmp_path, monkeypatch, two_days, kind, needle):
    rows = list(two_days[0])
    t, b, a = rows[100]
    if kind == "order":
        rows[100], rows[101] = rows[101], rows[100]
    elif kind == "invalid":
        rows[100] = (t, 0.0, a)
    elif kind == "crossed":
        rows[100] = (t, a + 1, a)
    else:
        rows.insert(101, rows[100])
    raw = write_run(tmp_path, [rows, two_days[1]])
    res = audit(raw, monkeypatch, len(rows) + len(two_days[1]))
    assert not res["passed"] and any(needle in p for p in res["problems"]), res["problems"]


def test_same_timestamp_different_quotes_is_not_a_duplicate(tmp_path, monkeypatch, two_days):
    rows = list(two_days[0])
    t, b, a = rows[100]
    rows.insert(101, (t, b + 0.5, a + 0.5))
    raw = write_run(tmp_path, [rows, two_days[1]])
    assert audit(raw, monkeypatch, len(rows) + len(two_days[1]))["exact_duplicates"] == 0


def test_audit_stops_on_clock_shift(tmp_path, monkeypatch):
    days = [toy_day_rows(MON, shift_min=60), toy_day_rows(MON + timedelta(days=1), shift_min=60)]
    raw = write_run(tmp_path, days)
    res = audit(raw, monkeypatch, sum(map(len, days)))
    assert not res["passed"] and any("clock check" in p for p in res["problems"])


def test_audit_lists_intraday_gap(tmp_path, monkeypatch, two_days):
    rows = [r for r in two_days[0] if not (utc_ms(MON, 600) <= r[0] < utc_ms(MON, 603))]
    raw = write_run(tmp_path, [rows, two_days[1]])
    res = audit(raw, monkeypatch, len(rows) + len(two_days[1]))
    assert res["passed"] and res["gaps_over_60s"] == 2  # the 10:00-10:02 hole plus the overnight jump
    g = res["gaps"][0]
    assert g["seconds"] == 240.0 and g["touches_ny_cash_session"] and g["from_utc"].startswith("2024-03-04T14:59")


def test_bars_refuse_to_write_inside_repo(tmp_path, two_days):
    raw = write_run(tmp_path, two_days)
    assert B.main(["bars", "--raw-dir", str(raw), "--out", str(HERE / "bars.csv")]) == 3
    assert not (HERE / "bars.csv").exists()


# ---------------------------------------------------------------------------
# bars and sessions
# ---------------------------------------------------------------------------


def test_build_bars_bid_and_ask_ohlc():
    ticks = [(0, 10.0, 11.0), (1, 12.0, 12.5), (2, 9.0, 9.5), (3, 11.0, 11.25), (4, 20.0, 21.0)]
    bars = B.build_bars(ticks, [570, 570, 570, 570, 571])
    b = bars[0]
    assert (b.bo, b.bh, b.bl, b.bc) == (10.0, 12.0, 9.0, 11.0)
    assert (b.ao, b.ah, b.al, b.ac) == (11.0, 12.5, 9.5, 11.25)
    assert (b.n, b.i0, b.i1) == (4, 0, 4) and (bars[1].i0, bars[1].i1) == (4, 5)


def test_eligibility_rules():
    assert session_from(path_ticks([1000.0])).eligible
    six_missing = [t for t in path_ticks([1000.0]) if not 700 <= t[0] < 706]
    assert session_from(six_missing).reason == "6_rth_minutes_without_ticks"
    assert session_from([t for t in path_ticks([1000.0]) if t[0] != 570]).reason == "no_0930_minute"
    assert session_from(path_ticks([1000.0]), d=date(2024, 7, 4)).reason == "nyse_holiday"
    assert session_from(path_ticks([1000.0]), d=date(2024, 11, 29)).reason == "nyse_early_close"


def test_dst_session_mapping():
    # Summer (EDT, UTC-4): 09:30 NY is 13:30 UTC
    assert B.ny_minute(int(datetime(2024, 7, 8, 13, 30, tzinfo=timezone.utc).timestamp() * 1000)) == (
        date(2024, 7, 8),
        570,
    )
    assert B.ny_minute(int(datetime(2024, 1, 8, 14, 30, tzinfo=timezone.utc).timestamp() * 1000)) == (
        date(2024, 1, 8),
        570,
    )


def test_v_uses_previous_eligible_sessions_in_same_week_only():
    vt = P.VTracker()

    def sess(d, hi):
        s = session_from(path_ticks([1000.0, hi]), d=d, V=None)
        return s

    mon, tue, wed = sess(MON, 1010), sess(MON + timedelta(1), 1030), sess(MON + timedelta(2), 1000)
    bad = session_from([t for t in path_ticks([1000.0, 1100]) if t[0] != 570], d=MON + timedelta(3), V=None)
    nxt = sess(MON + timedelta(7), 1000)
    got = []
    for s in (mon, tue, bad, wed, nxt):
        got.append(vt.v_for(s))
        vt.add(s)
    assert got[0] is None  # first session of the week: untraded
    assert got[1] == pytest.approx(10.0)  # Mon bid range 1000..1010 (the ask is not used)
    assert got[3] == pytest.approx((10.0 + 30.0) / 2)  # Thu ineligible: excluded from V
    assert got[4] is None  # a new sample week starts fresh


# ---------------------------------------------------------------------------
# fills and tick sequencing
# ---------------------------------------------------------------------------


def test_short_enters_at_bid_and_target_fills_on_ask_touch():
    s = session_from(path_ticks(SHORT_SETUP + [1017, 1012, 1008, 1009]))
    trades, day = run(s)
    assert len(trades) == 1
    t = trades[0]
    assert (t.direction, t.signal_bar_ny, t.entry_fill, t.stop, t.target) == ("short", "09:51", 1017.0, 1025.0, 1009.0)
    assert (t.exit_reason, t.exit_fill, t.exit_ask) == ("target", 1009.0, 1009.0)
    assert (t.net, t.gross, t.exec_cost) == (8.0, 9.0, 1.0)  # mid 1017.5 -> 1008.5; spread 1 paid
    assert day.net == 8.0 and day.trades == 1


def test_long_enters_at_ask_and_target_fills_on_bid_touch():
    s = session_from(path_ticks(LONG_SETUP + [983, 988, 992, 991]))
    t = run(s)[0][0]
    assert (t.direction, t.entry_fill, t.stop, t.target) == ("long", 984.0, 976.0, 992.0)
    assert (t.exit_reason, t.exit_fill, t.exit_bid) == ("target", 992.0, 992.0)
    assert (t.net, t.gross, t.exec_cost) == (8.0, 9.0, 1.0)


def test_short_target_needs_the_ask_not_the_bid():
    s = session_from(path_ticks(SHORT_SETUP + [1017, 1008.5]))  # bid 1008.5 < target, ask 1009.5 > target
    t = run(s)[0][0]
    assert t.exit_reason == "time_flat"


def test_stop_fills_at_the_worse_recorded_quote():
    s = session_from(path_ticks(SHORT_SETUP + [1017, 1029]))  # ask jumps to 1030, stop 1025
    t = run(s)[0][0]
    assert (t.exit_reason, t.exit_fill, t.net) == ("stop", 1030.0, -13.0)
    assert t.mae == -13.0


def test_stop_triggers_on_exit_side_quote_not_mid():
    # short stop 1025: ask 1025 (mid 1024.5) stops it; ask 1024.5 the minute before does not
    t = run(session_from(path_ticks(SHORT_SETUP + [1017, 1023.5, 1024])))[0][0]
    assert (t.exit_reason, t.exit_fill, t.net, t.exit_time_utc[11:16]) == ("stop", 1025.0, -8.0, "14:54")


def test_time_exit_at_first_tick_from_1555_on_exit_side():
    closes = SHORT_SETUP + [1017] + [1015] * 400
    ticks = [t for t in path_ticks(closes) if t[0] != P.FLAT] + [(P.FLAT, 20.0, 1014.0, 1015.5)]
    ticks.sort(key=lambda x: (x[0], x[1]))
    t = run(session_from(ticks))[0][0]
    assert (t.exit_reason, t.exit_fill, t.net) == ("time_flat", 1015.5, 1.5)
    assert t.exit_time_utc == datetime.fromtimestamp(utc_ms(MON, P.FLAT, 20) / 1000, timezone.utc).isoformat()


def test_same_millisecond_target_and_stop_resolves_to_stop_and_flags():
    extra = {P.RTH_OPEN + 23: [(30.0, 1008.0, 1009.0), (30.0, 1029.0, 1030.0)]}
    t = run(session_from(path_ticks(SHORT_SETUP + [1017, 1015], extra=extra)))[0][0]
    assert (t.exit_reason, t.exit_fill, t.ambiguous) == ("stop", 1030.0, True)
    extra = {P.RTH_OPEN + 23: [(30.0, 1008.0, 1009.0), (30.001, 1029.0, 1030.0)]}  # 1 ms apart: sequenced
    t = run(session_from(path_ticks(SHORT_SETUP + [1017, 1015], extra=extra)))[0][0]
    assert (t.exit_reason, t.exit_fill, t.ambiguous) == ("target", 1009.0, False)


def test_tick_order_inside_a_minute_decides_stop_vs_target():
    up_then_down = {P.RTH_OPEN + 23: [(10.0, 1029.0, 1030.0), (20.0, 1008.0, 1009.0)]}
    down_then_up = {P.RTH_OPEN + 23: [(10.0, 1008.0, 1009.0), (20.0, 1029.0, 1030.0)]}
    assert run(session_from(path_ticks(SHORT_SETUP + [1017, 1015], extra=up_then_down)))[0][0].exit_reason == "stop"
    assert run(session_from(path_ticks(SHORT_SETUP + [1017, 1015], extra=down_then_up)))[0][0].exit_reason == "target"


def test_entry_is_next_minute_tick_not_signal_bar():
    extra = {P.RTH_OPEN + 21: [(40.0, 1016.0, 1017.0)]}  # later tick in the signal minute: not the entry
    t = run(session_from(path_ticks(SHORT_SETUP + [1017.5, 1015], extra=extra)))[0][0]
    assert t.entry_fill == 1017.5 and t.entry_time_utc.endswith("14:52:00+00:00")


# ---------------------------------------------------------------------------
# costs
# ---------------------------------------------------------------------------


def test_cost_levels_widen_both_sides_and_slip_market_fills():
    s = session_from(path_ticks(SHORT_SETUP + [1017, 1029]))
    base, w25, w50, ws = (run(s, cost=c)[0][0] for c in P.COSTS)
    assert (base.entry_fill, base.exit_fill, base.net) == (1017.0, 1030.0, -13.0)
    assert (w25.entry_fill, w25.exit_fill, w25.net) == (1016.75, 1030.25, -13.5)
    assert (w50.entry_fill, w50.exit_fill, w50.net) == (1016.5, 1030.5, -14.0)
    assert (ws.entry_fill, ws.exit_fill, ws.net) == (1016.5, 1030.5, -14.0)  # W25 + 0.25 on both market fills
    for t in (base, w25, w50, ws):
        assert t.gross == -12.0 and t.exec_cost == pytest.approx(t.gross - t.net)


def test_target_limit_fill_gets_no_slip():
    s = session_from(path_ticks(SHORT_SETUP + [1017, 1012, 1007]))
    t = run(s, cost=P.COSTS[3])[0][0]
    assert t.entry_fill == 1016.5 and t.target == 1008.5
    assert (t.exit_reason, t.exit_fill) == ("target", 1008.5)  # eff ask 1008.25 <= 1008.5; fills at the limit


# ---------------------------------------------------------------------------
# frequency controls
# ---------------------------------------------------------------------------

WIN_BLOCK = [1020, 1021, 1022, 1023, 1024, 1025, 1018, 1017, 1008, 1008, 1008, 1008, 1008, 1008]
LOSS_BLOCK = [1020, 1021, 1022, 1023, 1024, 1025, 1018, 1017, 1029, 1029, 1029, 1029, 1029, 1029]


def test_max_trades_per_session():
    s = session_from(path_ticks(OPEN15 + WIN_BLOCK * 4))
    counts = {c.id: len(run(s, cfg=c)[0]) for c in P.CONFIGS if c.id in ("P0", "P3", "P4")}
    assert counts == {"P0": 3, "P3": 1, "P4": 4}


def test_daily_loss_stop_at_minus_three_S():
    s = session_from(path_ticks(OPEN15 + LOSS_BLOCK * 4))
    trades, day = run(s, cfg=P.CONFIGS[4])  # M = 10, so only the loss stop limits it
    assert [t.net for t in trades] == [-13.0, -13.0]  # -26 <= -24 = -3 S: no third entry
    assert day.net == -26.0 and day.intraday_adverse == -26.0


def test_cooldown_blocks_signal_inside_five_bars():
    # stop at bar e (ask 1030); e+1..e+4 climb; e+5 breaks below the prior 5 lows
    closes = SHORT_SETUP + [1017, 1029, 1031, 1032, 1033, 1034, 1020, 1020, 1020]
    s = session_from(path_ticks(closes))
    no_cd = run(s, cfg=P.Cfg("x", cooldown=0))[0]
    cd = run(s, cfg=P.CONFIGS[0])[0]
    assert len(no_cd) == 2 and no_cd[1].signal_bar_ny == "09:58"
    assert all(t.signal_bar_ny != "09:58" for t in cd)


def test_disarm_on_return_to_fair_price():
    closes = OPEN15 + [1020, 999, 1001, 1002, 1003, 1004, 1005, 1001]  # arms, reverts to FP, never re-arms
    assert run(session_from(path_ticks(closes)))[0] == []


def test_no_entry_after_1530():
    closes = [1000.0] * (P.SIGNAL_LAST - P.RTH_OPEN - 6) + [1020, 1021, 1022, 1023, 1024, 1025, 1018]
    s = session_from(path_ticks(closes))
    assert s.bars[P.SIGNAL_LAST - P.RTH_OPEN].m == P.SIGNAL_LAST
    trades = run(s)[0]
    assert len(trades) == 1 and trades[0].entry_time_utc.endswith("20:30:00+00:00")  # 15:30 NY: last allowed
    closes = [1000.0] * (P.SIGNAL_LAST - P.RTH_OPEN - 6) + [1020, 1021, 1022, 1023, 1024, 1025, 1018]
    ticks = [t for t in path_ticks(closes) if t[0] != P.ENTRY_LAST]
    assert run(session_from(ticks))[0] == []  # 15:30 minute has no ticks: next tick is 15:31, cancelled


def test_fp_b_uses_opening_range_midpoint():
    s = session_from(path_ticks([1000.0, 1010.0] + [1000.0] * 13 + SHORT_SETUP[15:] + [1017, 1008]))
    assert run(s, cfg=P.CONFIGS[5])[0][0].fp == 1005.0  # (1010 + 1000) / 2 over 09:30-09:44 bids
    assert run(s)[0][0].fp == 1000.0  # FP-A: first bid of 09:30


# ---------------------------------------------------------------------------
# gaps
# ---------------------------------------------------------------------------


def test_gap_while_open_and_gap_adjacent_flags():
    ticks = [t for t in path_ticks(SHORT_SETUP + [1017, 1015, 1015, 1015, 1012, 1008]) if not 593 <= t[0] < 596]
    t = run(session_from(ticks))[0][0]
    assert t.gap_while_open and t.gap_adjacent
    clean = run(session_from(path_ticks(SHORT_SETUP + [1017, 1012, 1008])))[0][0]
    assert not clean.gap_while_open and not clean.gap_adjacent
    near = [(utc_ms(MON, 570 + 18), utc_ms(MON, 570 + 18) + 90_000)]  # gap 3 min before the 09:51 signal bar
    far = [(utc_ms(MON, 570 + 10), utc_ms(MON, 570 + 10) + 90_000)]  # 11 min before
    s = session_from(path_ticks(SHORT_SETUP + [1017, 1012, 1008]))
    assert run(s, gaps=near)[0][0].gap_adjacent and not run(s, gaps=far)[0][0].gap_adjacent


# ---------------------------------------------------------------------------
# verdict rules (protocol section 7)
# ---------------------------------------------------------------------------


def fake(net: float, week: str, day: str, gap: bool = False) -> P.Trade:
    return P.Trade(
        "P0",
        "base",
        week,
        day,
        "short",
        "10:00",
        day + "T15:00:00+00:00",
        day + "T15:10:00+00:00",
        10,
        1.0,
        2.0,
        1.0,
        1.0,
        1.0,
        2.0,
        1.0,
        0,
        0,
        2.0,
        25.0,
        1.0,
        "target",
        False,
        gap,
        gap,
        net,
        0.0,
        net,
        0,
        0,
    )


def spread_trades() -> List[P.Trade]:
    out = []
    for w in range(10):
        for d in range(4):
            out.append(fake(2.0 if (w < 7) else -1.0, f"2024-W{w + 10:02d}", f"2024-03-{w % 9 + 1:02d}T{d}"))
    return out


ALL_POS = {c.id: 1.0 for c in P.CONFIGS}


def test_verdict_rejected_when_baseline_not_positive():
    v, checks = P.decide([fake(-1.0, "2024-W10", "2024-03-04")], ALL_POS, 5.0)
    assert v == P.REJECTED and not checks[0][1]
    assert P.decide([], ALL_POS, 5.0)[0] == P.REJECTED


def test_verdict_candidate_only_when_every_criterion_holds():
    ts = spread_trades()
    assert P.decide(ts, ALL_POS, 5.0)[0] == P.CANDIDATE
    assert P.decide(ts, ALL_POS, -0.1)[0] == P.INCONCLUSIVE  # fails W25
    assert P.decide(ts, {**ALL_POS, "P1": -1, "P2": -1, "P3": 0}, 5.0)[0] == P.INCONCLUSIVE  # 3 of 6
    one_week = [fake(100.0, "2024-W10", "2024-03-04")] + ts
    assert P.decide(one_week, ALL_POS, 5.0)[0] == P.INCONCLUSIVE  # concentration
    gapped = [fake(t.net, t.week, t.session_date, gap=t.net > 0) for t in ts]
    assert P.decide(gapped, ALL_POS, 5.0)[0] == P.INCONCLUSIVE  # positive only through gap trades
    few_weeks = [fake(30.0 if i < 2 else -1.0, f"2024-W{i + 10}", f"2024-03-0{i + 1}") for i in range(5)]
    v, checks = P.decide(few_weeks, ALL_POS, 5.0)
    assert v == P.INCONCLUSIVE and not checks[1][1]


def test_verdict_strings_are_exact_and_never_say_edge():
    assert P.CANDIDATE == "CANDIDATE ONLY — REQUIRES CME MNQ CONTRACT-LEVEL VALIDATION"
    assert P.REJECTED == "REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET"


# ---------------------------------------------------------------------------
# end to end on toy files; safety
# ---------------------------------------------------------------------------


def test_end_to_end_toy_run_writes_all_outputs(tmp_path, monkeypatch):
    days = [toy_day_rows(MON + timedelta(i)) for i in range(3)]
    raw = write_run(tmp_path, days)
    monkeypatch.setattr(B, "EXPECTED_ROWS", sum(map(len, days)))
    out = tmp_path / "out"
    out.mkdir()
    assert P.main(["--raw-dir", str(raw), "--out-dir", str(out)]) == 0
    for f in (
        "DATA_AUDIT.md",
        "data_audit.json",
        "trade_log.csv",
        "daily_pnl.csv",
        "performance_report.md",
        "proxy_results.json",
    ):
        assert (out / f).exists(), f
    res = json.loads((out / "proxy_results.json").read_text())
    assert [s["status"] for s in res["sessions"]] == ["no_prior_eligible_session_in_week", "traded", "traded"]
    assert res["verdict"] == P.REJECTED  # no trades in flat toy data: net 0
    report = (out / "performance_report.md").read_text()
    assert P.REJECTED in report and not re.search(r"\bedge\b", report, re.I)
    with open(out / "daily_pnl.csv") as fh:
        assert len(list(csv.DictReader(fh))) == 2 * len(P.CONFIGS) * len(P.COSTS)


def test_end_to_end_stops_when_audit_fails(tmp_path, monkeypatch):
    raw = write_run(tmp_path, [toy_day_rows(MON)])
    out = tmp_path / "out"
    out.mkdir()
    (out / "trade_log.csv").write_text("stale")
    assert P.main(["--raw-dir", str(raw), "--out-dir", str(out)]) == 4  # 10,229,203 rows expected
    assert (out / "DATA_AUDIT.md").exists() and not (out / "trade_log.csv").exists()


def test_protocol_hash_guard(monkeypatch, tmp_path):
    assert B.protocol_sha() == P.PROTOCOL_SHA256
    monkeypatch.setattr(P, "PROTOCOL_SHA256", "0" * 64)
    assert P.main(["--raw-dir", str(tmp_path)]) == 5


def test_raw_dir_inside_repo_is_refused(tmp_path):
    out = tmp_path / "o"
    out.mkdir()
    assert P.main(["--raw-dir", str(HERE), "--out-dir", str(out)]) == 3


def test_repo_guard_outside_a_checkout(monkeypatch, tmp_path):
    assert B.REPO is not None and B.inside_repo(B.REPO / "x")
    monkeypatch.setattr(B, "REPO", None)  # e.g. an unzipped copy in ~/Downloads
    assert B.inside_repo(HERE / "raw") and not B.inside_repo(tmp_path)


def test_no_network_or_broker_code():
    for f in ("backtest_us100_proxy.py", "build_us100_1m_bars.py"):
        src = (HERE / f).read_text()
        for bad in ("import socket", "urllib", "requests", "http.client", "MetaTrader5", "order_send"):
            assert bad not in src, (f, bad)
