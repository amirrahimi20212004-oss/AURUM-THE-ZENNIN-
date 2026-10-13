"""Code-behaviour tests for backtest_mnq_session_strategy.py.

Every price series here is HAND-BUILT TOY DATA used only to check that the
code does what RESEARCH_PROTOCOL.md says. Nothing here is a strategy
result, and no test reads or produces market performance.

Run:  python3 -m pytest -q docs/evidence/mnq-edge-research
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import backtest_mnq_session_strategy as bt

NY = bt.NY
UTC = timezone.utc


# ---------------------------------------------------------------- toy builders


def ts_for(d: date, minute: int) -> datetime:
    return datetime(
        d.year, d.month, d.day, minute // 60, minute % 60, tzinfo=NY
    ).astimezone(UTC)


def toy_session(
    spec=None, base=1000.0, V=100.0, d=date(2019, 7, 1), drop=(), symbol="MNQU9", vol=10
):
    """390 RTH bars; unspecified bars are flat at the previous close.
    spec maps 'HH:MM' -> (o, h, l, c)."""
    spec = {int(k[:2]) * 60 + int(k[3:]): v for k, v in (spec or {}).items()}
    bars, last = [], base
    for m in range(bt.RTH_OPEN, bt.RTH_LAST + 1):
        if m in drop:
            continue
        o, h, lo, c = spec.get(m, (last, last, last, last))
        bars.append(bt.Bar(m, o, h, lo, c, vol, ts_for(d, m)))
        last = c
    ok, why = bt.eligibility(bars)
    return bt.Session(d, symbol, bars, ok, why, V)


def ramp(spec, start, end, frm, to):
    """Linear toy ramp of closes between two clock times (inclusive)."""
    s = int(start[:2]) * 60 + int(start[3:])
    e = int(end[:2]) * 60 + int(end[3:])
    n = e - s
    prev = frm
    for i, m in enumerate(range(s, e + 1)):
        c = round((frm + (to - frm) * i / n) * 4) / 4
        spec[f"{m // 60:02d}:{m % 60:02d}"] = (prev, max(prev, c), min(prev, c), c)
        prev = c
    return spec


BASE = bt.COSTS[0]
ZERO = bt.Cost("zero", 0.0, 0, 0)


def short_setup(after=None):
    """FP-A = 1000, V = 100 -> k*V = 15, S = 8 points.
    09:45-09:55 rally to 1020 (arms up at the first close >= 1015);
    10:00 bar closes 1012, below the prior 5-bar lows, still above FP: short
    signal; entry at the 10:01 open (1012)."""
    spec = ramp({}, "09:45", "09:55", 1000, 1020)
    for m in ("09:56", "09:57", "09:58", "09:59"):
        spec[m] = (1020, 1021, 1019, 1020)
    spec["10:00"] = (1020, 1020, 1011.5, 1012)
    spec.update(after or {})
    return spec


# ---------------------------------------------------------------- protocol / registry


def test_protocol_hash_is_frozen():
    assert bt.check_protocol_frozen() == bt.PROTOCOL_SHA256


def test_variant_registry_matches_protocol():
    labels = [c.label for c in bt.VARIANTS]
    assert labels == ["B0"] + [f"V{i:02d}" for i in range(1, 15)]
    b0 = bt.VARIANTS[0]
    assert (
        b0.fp,
        b0.k,
        b0.s,
        b0.r,
        b0.n,
        b0.max_trades,
        b0.news,
        b0.family,
        b0.roll,
        b0.cooldown,
    ) == ("A", 0.15, 0.08, 1.0, 5, 3, "NONE", "H1", "calendar", 5)
    expected_changes = {
        "V01": {"fp"},
        "V02": {"fp"},
        "V03": {"k"},
        "V04": {"k"},
        "V05": {"s"},
        "V06": {"s"},
        "V07": {"r"},
        "V08": {"r"},
        "V09": {"max_trades"},
        "V10": {"max_trades"},
        "V11": {"news"},
        "V12": {"family"},
        "V13": {"roll"},
        "V14": {"max_trades", "cooldown"},
    }
    fields = (
        "fp",
        "k",
        "s",
        "r",
        "n",
        "max_trades",
        "cooldown",
        "news",
        "family",
        "roll",
    )
    for cfg in bt.VARIANTS[1:]:
        changed = {f for f in fields if getattr(cfg, f) != getattr(b0, f)}
        assert changed == expected_changes[cfg.label], cfg.label
    assert bt.VARIANTS[7].r == 1.5 and bt.VARIANTS[8].r == 2.0


def test_cost_levels_match_protocol():
    assert [
        (c.label, c.commission_side, c.entry_slip_ticks, c.stop_slip_ticks)
        for c in bt.COSTS
    ] == [
        ("base", 1.00, 1, 1),
        ("S1", 1.25, 1, 2),
        ("S2", 1.50, 2, 2),
        ("S3", 1.50, 2, 4),
    ]


def test_no_network_or_credentials():
    tree = ast.parse((HERE / "backtest_mnq_session_strategy.py").read_text())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    assert mods <= {
        "__future__",
        "argparse",
        "csv",
        "hashlib",
        "json",
        "math",
        "random",
        "re",
        "statistics",
        "sys",
        "dataclasses",
        "datetime",
        "pathlib",
        "typing",
        "zoneinfo",
    }, mods
    src = (HERE / "backtest_mnq_session_strategy.py").read_text()
    assert "environ" not in src and "getpass" not in src


# ---------------------------------------------------------------- sessions / V / roll


def test_eligibility_rules():
    assert toy_session().eligible
    s = toy_session(drop=range(bt.RTH_OPEN + 100, bt.RTH_OPEN + 106))  # 6 missing
    assert not s.eligible and "6 RTH bars missing" in s.reason
    assert toy_session(
        drop=range(bt.RTH_OPEN + 100, bt.RTH_OPEN + 105)
    ).eligible  # 5 missing
    assert not toy_session(drop=[bt.RTH_OPEN]).eligible
    early = toy_session(drop=range(13 * 60 + 15, bt.RTH_LAST + 1))  # 13:15 early close
    assert not early.eligible


def test_third_friday_and_last_trade_inference():
    assert bt.third_friday(2024, 12) == date(2024, 12, 20)
    assert bt.contract_last_trade("MNQH5", {}, 2024) == date(2025, 3, 21)
    assert bt.contract_last_trade("MNQZ3", {}, 2024) == date(2023, 12, 15)
    assert bt.contract_last_trade("MNQH0", {}, 2029) == date(2030, 3, 15)
    assert bt.contract_last_trade("MNQZ4", {"MNQZ4": date(2024, 12, 20)}, 2024) == date(
        2024, 12, 20
    )


def _ds_with(contracts_days):
    """contracts_days: {symbol: [dates]} -> DataSet with flat RTH bars."""
    bars = {}
    for sym, days in contracts_days.items():
        bars[sym] = {d: toy_session(d=d, symbol=sym).bars for d in days}
    return bt.DataSet({"source": bt.TOY_SOURCE}, bars, {}, True)


def test_calendar_roll_switches_eight_days_before_last_trade():
    days = [
        date(2024, 12, 10),
        date(2024, 12, 11),
        date(2024, 12, 12),
        date(2024, 12, 13),
    ]
    ds = _ds_with({"MNQZ4": days, "MNQH5": days})
    # MNQZ4 last trade 2024-12-20 -> leave it at the 2024-12-12 session
    fronts = {d: bt.calendar_front("MNQ", d, ds) for d in days}
    assert fronts[date(2024, 12, 11)] == "MNQZ4"
    assert fronts[date(2024, 12, 12)] == "MNQH5"


def test_v_is_mean_of_previous_20_eligible_ranges_and_warmup_untraded():
    d0 = date(2019, 7, 1)
    days = [
        d0 + timedelta(days=i)
        for i in range(40)
        if (d0 + timedelta(days=i)).weekday() < 5
    ][:22]
    bars = {"MNQU9": {}}
    for i, d in enumerate(days):
        spec = {"10:00": (1000, 1000 + i + 1, 1000, 1000)}  # range = i+1 points
        bars["MNQU9"][d] = toy_session(spec, d=d).bars
    ds = bt.DataSet({}, bars, {"MNQU9": date(2019, 9, 20)}, True)
    ss = bt.build_sessions(ds)
    assert all(s.V is None for s in ss[:20])
    assert pytest.approx(sum(range(1, 21)) / 20) == ss[20].V
    assert pytest.approx(sum(range(2, 22)) / 20) == ss[21].V


def test_volume_roll_uses_previous_session_volume():
    days = [date(2024, 12, 9), date(2024, 12, 10)]
    bars = {
        "MNQZ4": {d: toy_session(d=d, symbol="MNQZ4", vol=5).bars for d in days},
        "MNQH5": {d: toy_session(d=d, symbol="MNQH5", vol=50).bars for d in days},
    }
    ds = bt.DataSet({}, bars, {}, True)
    ss = bt.build_sessions(ds, roll="volume")
    assert ss[0].symbol == "MNQZ4"  # first day: calendar rule
    assert ss[1].symbol == "MNQH5"  # day 2: higher volume on day 1


def test_nq_used_only_before_mnq_launch():
    d_pre, d_post = date(2019, 4, 1), date(2019, 7, 1)
    ds = _ds_with({"NQM9": [d_pre, d_post]})
    ss = bt.build_sessions(ds)
    assert [s.d for s in ss] == [d_pre]  # NQ is not used after MNQ launch


# ---------------------------------------------------------------- signals and exits


def test_short_signal_entry_next_open_and_target_needs_trade_through():
    spec = short_setup(
        {"10:05": (1008, 1008, 1003.75, 1004)}
    )  # target 1004 traded through by 1 tick
    trades, day = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    assert len(trades) == 1
    t = trades[0]
    assert t.direction == -1 and t.entry_time == ts_for(date(2019, 7, 1), 10 * 60 + 1)
    assert t.entry_ref == 1012 and t.stop == 1020 and t.target == 1004
    assert t.exit_reason == "target" and t.exit_ref == 1004
    assert t.gross_pnl == pytest.approx(8 * 2.0)  # 8 points x $2 (MNQ)


def test_target_touch_without_trade_through_is_not_filled():
    spec = short_setup({"10:05": (1008, 1008, 1004, 1006)})  # touches 1004 only
    trades, _ = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    assert trades[0].exit_reason != "target"


def test_ambiguous_bar_is_resolved_stop_first():
    spec = short_setup(
        {"10:03": (1012, 1021, 1000, 1010)}
    )  # touches stop 1020 and target 1004
    trades, _ = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    t = trades[0]
    assert t.exit_reason == "stop"
    assert t.ambiguous_bar is True
    assert t.exit_ref == 1020 and t.gross_pnl == pytest.approx(-16.0)


def test_stop_gap_fills_at_worse_open():
    spec = short_setup({"10:03": (1025, 1026, 1024, 1025)})
    trades, _ = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    assert trades[0].exit_reason == "stop" and trades[0].exit_ref == 1025


def test_costs_and_slippage_arithmetic():
    spec = short_setup({"10:03": (1012, 1021, 1011, 1015)})  # stop
    t = bt.simulate_session(toy_session(spec), bt.B0, BASE)[0][0]
    assert t.gross_pnl == pytest.approx(-16.0)
    assert t.commission == pytest.approx(2.0)
    assert t.slippage_cost == pytest.approx(
        (1 + 1) * 0.25 * 2.0
    )  # entry 1 tick + stop 1 tick
    assert t.net_pnl == pytest.approx(-16.0 - 2.0 - 1.0)
    assert t.entry_fill == pytest.approx(1012 - 0.25) and t.exit_fill == pytest.approx(
        1020 + 0.25
    )
    s3 = bt.simulate_session(toy_session(spec), bt.B0, bt.COSTS[3])[0][0]
    assert s3.net_pnl == pytest.approx(-16.0 - 3.0 - (2 + 4) * 0.25 * 2.0)


def test_forced_flat_at_1555_open():
    trades, _ = bt.simulate_session(
        toy_session(short_setup({"15:55": (1010, 1010, 1010, 1010)})), bt.B0, ZERO
    )
    assert trades[0].exit_reason == "time_flat"
    assert trades[0].exit_time == ts_for(date(2019, 7, 1), 15 * 60 + 55)


def test_no_signals_before_0945_or_after_1529():
    early = ramp({}, "09:31", "09:40", 1000, 1020)
    early["09:41"] = (1020, 1020, 1011, 1012)
    trades, _ = bt.simulate_session(toy_session(early), bt.B0, ZERO)
    assert trades == []  # the 09:41 break is before the 09:45 signal window
    late = ramp({}, "15:20", "15:28", 1000, 1020)
    late["15:30"] = (1020, 1020, 1011, 1012)  # signal bar after 15:29
    assert bt.simulate_session(toy_session(late), bt.B0, ZERO)[0] == []


def test_disarm_when_price_returns_to_fair_without_signal():
    spec = ramp({}, "09:45", "09:55", 1000, 1020)
    for m in ("09:56", "09:57", "09:58", "09:59"):
        spec[m] = (1020, 1021, 1019, 1020)
    spec["10:00"] = (
        1020,
        1020,
        998,
        999,
    )  # back at/below FP in one bar: disarm, no signal
    for m in ("10:01", "10:02", "10:03", "10:04", "10:05"):
        spec[m] = (1001, 1002, 1000.5, 1001)
    spec["10:06"] = (
        1001,
        1001,
        995,
        996,
    )  # a later structure break without fresh displacement
    trades, _ = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    assert trades == []


def test_max_trades_cooldown_and_one_position():
    spec = {}
    t0 = 9 * 60 + 45
    for rep in range(6):  # six identical toy setups, 40 minutes apart
        base_m = t0 + rep * 40
        hh = lambda m: f"{m // 60:02d}:{m % 60:02d}"
        ramp(spec, hh(base_m), hh(base_m + 10), 1000, 1020)
        for j in range(11, 15):
            spec[hh(base_m + j)] = (1020, 1021, 1019, 1020)
        spec[hh(base_m + 15)] = (1020, 1020, 1011.5, 1012)
        spec[hh(base_m + 18)] = (1008, 1008, 1003.5, 1004)
        ramp(spec, hh(base_m + 19), hh(base_m + 25), 1004, 1000)
    sess = toy_session(spec)
    t3, _ = bt.simulate_session(sess, bt.B0, ZERO)
    assert len(t3) == 3  # M = 3
    t1, _ = bt.simulate_session(sess, bt.VARIANTS[9], ZERO)
    assert len(t1) == 1  # M = 1
    t10, _ = bt.simulate_session(sess, bt.VARIANTS[10], ZERO)
    assert len(t10) == 6
    for a, b in zip(t10, t10[1:]):
        assert b.entry_time > a.exit_time  # never two positions at once


def test_daily_loss_stop_blocks_new_entries():
    spec = {}
    hh = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    for rep in range(5):
        base_m = 9 * 60 + 45 + rep * 40
        ramp(spec, hh(base_m), hh(base_m + 10), 1000, 1020)
        for j in range(11, 15):
            spec[hh(base_m + j)] = (1020, 1021, 1019, 1020)
        spec[hh(base_m + 15)] = (1020, 1020, 1011.5, 1012)
        spec[hh(base_m + 17)] = (1012, 1021, 1012, 1019)  # stop out
        ramp(spec, hh(base_m + 18), hh(base_m + 25), 1019, 1000)
    trades, day = bt.simulate_session(
        toy_session(spec), bt.replace(bt.B0, max_trades=10), ZERO
    )
    # each loss = 8 points = $16; daily stop at -3*S*$2 = -$48 -> 3 losses then stop
    assert len(trades) == 3 and day.net == pytest.approx(-48.0)


def test_fp_b_and_fp_c_definitions():
    spec = {"09:31": (1000, 1010, 998, 1004), "09:40": (1004, 1006, 990, 995)}
    s = toy_session(spec)
    # FP-B = (max high + min low) / 2 over 09:30-09:44 = (1010 + 990) / 2
    spec_sig = dict(spec)
    spec_sig.update(ramp({}, "09:45", "09:55", 995, 1025))
    for m in ("09:56", "09:57", "09:58", "09:59"):
        spec_sig[m] = (1025, 1026, 1024, 1025)
    spec_sig["10:00"] = (1025, 1025, 1016, 1017)
    t, _ = bt.simulate_session(toy_session(spec_sig), bt.VARIANTS[1], ZERO)
    assert t and t[0].fp == pytest.approx(1000.0)
    vw = ramp({}, "10:31", "10:35", 1000, 1030)
    for m in ("10:36", "10:37", "10:38", "10:39"):
        vw[m] = (1030, 1031, 1029, 1030)
    vw["10:40"] = (1030, 1030, 1019.5, 1020)
    tc, _ = bt.simulate_session(toy_session(vw, vol=7), bt.VARIANTS[2], ZERO)
    assert len(tc) == 1 and tc[0].direction == -1
    assert (
        1000.0 < tc[0].fp < 1005.0
    )  # RTH VWAP of 66 flat bars at 1000 and a short rally
    zero = toy_session(spec, vol=0)
    with pytest.raises(bt.DataRejected):
        bt.simulate_session(zero, bt.VARIANTS[2], ZERO)
    assert s.eligible


def test_h2_continuation_goes_with_the_displacement():
    spec = ramp({}, "09:45", "09:55", 1000, 1020)
    spec = ramp(
        spec, "09:56", "10:00", 1020, 1007
    )  # pullback to <= FP + 0.5kV (1007.5)
    for m in ("10:01", "10:02", "10:03", "10:04"):
        spec[m] = (1007, 1008, 1006.5, 1007.5)
    spec["10:05"] = (1007.5, 1012, 1007.5, 1011)  # breaks above prior 5-bar highs
    trades, _ = bt.simulate_session(toy_session(spec), bt.VARIANTS[12], ZERO)
    assert trades and trades[0].direction == 1
    h1, _ = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    assert all(t.direction == -1 for t in h1)


def test_news_proxy_blocks_entry_and_forces_exit():
    spec = short_setup()
    s = toy_session(spec)
    t_none, _ = bt.simulate_session(s, bt.B0, ZERO)
    t_proxy, _ = bt.simulate_session(s, bt.VARIANTS[11], ZERO)
    assert t_none and t_none[0].entry_time == ts_for(date(2019, 7, 1), 10 * 60 + 1)
    assert all(
        not (
            598
            <= t.entry_time.astimezone(NY).hour * 60
            + t.entry_time.astimezone(NY).minute
            <= 605
        )
        for t in t_proxy
    )
    # a trade open at 13:58 is closed at that open under PROXY
    late = ramp({}, "13:20", "13:30", 1000, 1020)
    for m in ("13:31", "13:32", "13:33", "13:34"):
        late[m] = (1020, 1021, 1019, 1020)
    late["13:35"] = (1020, 1020, 1011.5, 1012)
    tp, _ = bt.simulate_session(toy_session(late), bt.VARIANTS[11], ZERO)
    assert tp and tp[0].exit_reason == "news_proxy"


def test_nq_session_pnl_uses_mnq_dollars_per_point():
    spec = short_setup({"10:05": (1008, 1008, 1003.75, 1004)})
    t = bt.simulate_session(
        toy_session(spec, symbol="NQU9", d=date(2019, 3, 1)), bt.B0, ZERO
    )[0][0]
    assert t.gross_pnl == pytest.approx(16.0)


def test_intraday_adverse_excursion_capped_at_stop():
    spec = short_setup(
        {"10:03": (1012, 1050, 1011, 1015)}
    )  # spikes far beyond stop 1020
    trades, day = bt.simulate_session(toy_session(spec), bt.B0, ZERO)
    assert day.adverse == pytest.approx(-16.0)
    assert trades[0].mae_usd == pytest.approx(-16.0)


# ---------------------------------------------------------------- statistics / verdict


def test_drawdown_streak_bootstrap():
    assert bt.max_drawdown([10, -5, -10, 20, -30]) == -30
    assert bt.longest_streak([1, -1, -2, -3, 2, -1]) == 3
    p_pos = bt.block_bootstrap_p([10.0] * 50, n=200)
    p_neg = bt.block_bootstrap_p([-10.0] * 50, n=200)
    assert p_pos == 0.0 and p_neg == 1.0
    assert bt.block_bootstrap_p([1.0] * 5) is None


def test_verdict_rules():
    good = {"net_pnl": 100.0, "trades": 150, "sessions_with_trade": 80}
    assert bt.verdict(good, good, 0.05, 5, True) == "PASS"
    assert bt.verdict(good, good, 0.05, 5, False) == "INSUFFICIENT DATA"
    assert bt.verdict({**good, "net_pnl": -1}, good, 0.05, 5, True) == "FAIL"
    assert bt.verdict(good, {**good, "net_pnl": 0}, 0.05, 5, True) == "FAIL"
    assert bt.verdict({**good, "trades": 99}, good, 0.05, 5, True) == "INCONCLUSIVE"
    assert bt.verdict(good, good, 0.10, 5, True) == "INCONCLUSIVE"
    assert bt.verdict(good, good, 0.05, 3, True) == "INCONCLUSIVE"


# ---------------------------------------------------------------- ingestion and rejection


def write_bars(
    path, rows, header=("ts_event", "symbol", "open", "high", "low", "close", "volume")
):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def toy_full_days(days, sym="MNQU9", seed=1, shift_minutes=0, start=1000.0):
    """Toy full-day bars 08:00-16:59 ET with a varied tick walk and an
    RTH-open volume spike, so structural and clock checks can be exercised."""
    rng = random.Random(seed)
    rows, px = [], start
    for d in days:
        for m in range(8 * 60, 17 * 60):
            step = rng.choice([-2, -1, 0, 1, 2, 3]) * bt.TICK
            o, c = px, px + step
            h, lo = max(o, c) + bt.TICK, min(o, c) - bt.TICK
            vol = rng.randint(8, 12) * (10 if bt.RTH_OPEN <= m < bt.RTH_OPEN + 5 else 1)
            ts = ts_for(d, m) + timedelta(minutes=shift_minutes)
            rows.append(
                [
                    ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    sym,
                    f"{o:.2f}",
                    f"{h:.2f}",
                    f"{lo:.2f}",
                    f"{c:.2f}",
                    vol,
                ]
            )
            px = c
    return rows


def weekdays(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def make_manifest(
    tmp,
    rows,
    source=bt.TOY_SOURCE,
    header=None,
    defs=(("MNQU9", "2019-09-20"),),
    extra=None,
):
    bars = tmp / "bars.csv"
    write_bars(bars, rows, header) if header else write_bars(bars, rows)
    dpath = tmp / "defs.csv"
    with open(dpath, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["symbol", "last_trade_date"])
        w.writerows(defs)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    man = {
        "source": source,
        "venue": "CME Globex",
        "schema": "ohlcv-1m",
        "price_format": "decimal",
        "license_note": "toy fixture for code tests",
        "obtained_on": "2026-10-13",
        "bars": [{"path": "bars.csv", "sha256": sha(bars)}],
        "definitions": {"path": "defs.csv", "sha256": sha(dpath)},
    }
    man.update(extra or {})
    mp = tmp / "manifest.json"
    mp.write_text(json.dumps(man))
    return mp


def test_valid_toy_data_loads_only_in_toy_mode(tmp_path):
    mp = make_manifest(tmp_path, toy_full_days(weekdays(date(2019, 7, 1), 3)))
    with pytest.raises(bt.DataRejected, match="code tests only"):
        bt.load_dataset(mp)
    ds = bt.load_dataset(mp, allow_toy=True)
    assert ds.toy and "MNQU9" in ds.bars


def test_unknown_source_rejected(tmp_path):
    mp = make_manifest(
        tmp_path, toy_full_days(weekdays(date(2019, 7, 1), 3)), source="histdata:NSXUSD"
    )
    with pytest.raises(bt.DataRejected, match="not an accepted CME futures source"):
        bt.load_dataset(mp, allow_toy=True)


@pytest.mark.parametrize(
    "symbol",
    ["NAS100", "US100.cash", "NSXUSD", "^NDX", "NDX", "NQ=F", "MNQ.v.0", "MNQ"],
)
def test_non_contract_symbols_rejected(tmp_path, symbol):
    rows = toy_full_days(weekdays(date(2019, 7, 1), 2), sym=symbol)
    mp = make_manifest(tmp_path, rows)
    with pytest.raises(bt.DataRejected, match="not an MNQ/NQ contract code"):
        bt.load_dataset(mp, allow_toy=True)


def test_quote_cfd_columns_rejected(tmp_path):
    rows = [r + [r[2], r[2]] for r in toy_full_days(weekdays(date(2019, 7, 1), 2))]
    mp = make_manifest(
        tmp_path,
        rows,
        header=(
            "ts_event",
            "symbol",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "bid_open",
            "ask_open",
        ),
    )
    with pytest.raises(bt.DataRejected, match="quote/CFD-style columns"):
        bt.load_dataset(mp, allow_toy=True)


def test_zero_volume_rejected(tmp_path):
    rows = [r[:6] + [0] for r in toy_full_days(weekdays(date(2019, 7, 1), 2))]
    with pytest.raises(bt.DataRejected, match="volume is always zero"):
        bt.load_dataset(make_manifest(tmp_path, rows), allow_toy=True)


def test_synthetic_constant_increment_rejected(tmp_path):
    rows = []
    d = date(2019, 7, 1)
    for i, m in enumerate(range(8 * 60, 17 * 60)):
        p = 1000 + i * 0.5
        rows.append(
            [
                ts_for(d, m).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "MNQU9",
                p,
                p + 0.5,
                p,
                p + 0.5,
                10 + (i % 7),
            ]
        )
    with pytest.raises(bt.DataRejected, match="identical"):
        bt.load_dataset(make_manifest(tmp_path, rows), allow_toy=True)


def test_off_tick_and_bad_ohlc_rejected(tmp_path):
    rows = toy_full_days(weekdays(date(2019, 7, 1), 1))
    rows[10][5] = "1000.10"
    with pytest.raises(bt.DataRejected, match="tick grid|inconsistent OHLC"):
        bt.load_dataset(make_manifest(tmp_path, rows), allow_toy=True)


def test_duplicate_and_out_of_order_rejected(tmp_path):
    rows = toy_full_days(weekdays(date(2019, 7, 1), 1))
    dup = rows[:50] + [rows[49]] + rows[50:]
    with pytest.raises(bt.DataRejected, match="duplicate"):
        bt.load_dataset(make_manifest(tmp_path, dup), allow_toy=True)
    swapped = rows[:50] + [rows[51], rows[50]] + rows[52:]
    with pytest.raises(bt.DataRejected, match="out-of-order"):
        bt.load_dataset(make_manifest(tmp_path, swapped), allow_toy=True)


@pytest.mark.parametrize(
    "bad",
    [
        "2019-07-01T13:30:00",
        "2019-07-01T09:30:00-04:00",
        "2019-07-01T13:30:30Z",
        "yesterday",
    ],
)
def test_wrong_timestamps_rejected(tmp_path, bad):
    rows = toy_full_days(weekdays(date(2019, 7, 1), 1))
    rows[5][0] = bad
    with pytest.raises(bt.DataRejected):
        bt.load_dataset(make_manifest(tmp_path, rows), allow_toy=True)


def test_nanosecond_timestamps_and_fixed_point_prices(tmp_path):
    rows = toy_full_days(weekdays(date(2019, 7, 1), 2))
    for r in rows:
        dt = datetime.strptime(r[0], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        r[0] = str(int(dt.timestamp()) * 1_000_000_000)
        for j in range(2, 6):
            r[j] = str(int(round(float(r[j]) * 1e9)))
    mp = make_manifest(tmp_path, rows, extra={"price_format": "fixed_1e9"})
    ds = bt.load_dataset(mp, allow_toy=True)
    first = next(iter(ds.bars["MNQU9"].values()))[0]
    assert first.o == pytest.approx(1000.0)


def test_one_hour_clock_shift_rejected(tmp_path):
    rows = toy_full_days(
        weekdays(date(2019, 7, 1), 5), shift_minutes=60
    )  # stamped an hour late
    with pytest.raises(bt.DataRejected, match="clock check failed"):
        bt.load_dataset(make_manifest(tmp_path, rows), allow_toy=True)


def test_bars_in_daily_halt_rejected(tmp_path):
    days = weekdays(date(2019, 7, 1), 4)
    rows = toy_full_days(days)
    extra = []
    for d in days:
        for m in range(17 * 60, 17 * 60 + 5):
            extra.append(
                [
                    ts_for(d, m).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "MNQU9",
                    "1000.00",
                    "1000.25",
                    "999.75",
                    "1000.00",
                    3,
                ]
            )
    merged = sorted(rows + extra, key=lambda r: r[0])
    with pytest.raises(bt.DataRejected, match="17:00-18:00 ET halt"):
        bt.load_dataset(make_manifest(tmp_path, merged), allow_toy=True)


def test_sha256_mismatch_rejected(tmp_path):
    mp = make_manifest(tmp_path, toy_full_days(weekdays(date(2019, 7, 1), 2)))
    (tmp_path / "bars.csv").write_text((tmp_path / "bars.csv").read_text() + "\n")
    with pytest.raises(bt.DataRejected, match="sha256"):
        bt.load_dataset(mp, allow_toy=True)


def test_missing_columns_rejected(tmp_path):
    rows = [r[:6] for r in toy_full_days(weekdays(date(2019, 7, 1), 1))]
    mp = make_manifest(
        tmp_path, rows, header=("ts_event", "symbol", "open", "high", "low", "close")
    )
    with pytest.raises(bt.DataRejected, match="missing required columns"):
        bt.load_dataset(mp, allow_toy=True)


# ---------------------------------------------------------------- CLI plumbing (toy mode only)


def test_cli_refuses_toy_data_without_flag(tmp_path, capsys):
    mp = make_manifest(tmp_path, toy_full_days(weekdays(date(2019, 7, 1), 2)))
    assert bt.main(["audit", "--manifest", str(mp), "--out", str(tmp_path / "o")]) == 3
    assert "DATA REJECTED" in capsys.readouterr().err


def test_toy_mode_refuses_evidence_directory(tmp_path):
    mp = make_manifest(tmp_path, toy_full_days(weekdays(date(2019, 7, 1), 2)))
    assert bt.main(["run", "--manifest", str(mp), "--toy-plumbing-test"]) == 2
    assert not (HERE / "trade_log.csv").exists()


def test_end_to_end_plumbing_with_toy_data(tmp_path):
    days = weekdays(date(2019, 5, 6), 30)
    mp = make_manifest(
        tmp_path,
        toy_full_days(days, seed=7),
        defs=(("MNQU9", "2019-09-20"), ("MNQM9", "2019-06-21")),
    )
    # contract MNQM9 is absent from the bars; MNQU9 is used throughout
    out = tmp_path / "out"
    assert (
        bt.main(
            ["audit", "--manifest", str(mp), "--out", str(out), "--toy-plumbing-test"]
        )
        == 0
    )
    assert (
        bt.main(
            ["run", "--manifest", str(mp), "--out", str(out), "--toy-plumbing-test"]
        )
        == 0
    )
    report = (out / "performance_report.md").read_text()
    assert report.startswith(f"# {bt.TOY_BANNER}") and "Holdout locked" in report
    assert (out / "selection.json").exists()
    res = json.loads((out / "results.json").read_text())
    assert "verdict_B0" not in res
    for cfg in bt.VARIANTS:
        for cost in bt.COSTS:
            assert f"{cfg.label}|{cost.label}|train" in res["runs"]
    for name in ("trade_log.csv", "daily_pnl.csv"):
        with open(out / name) as fh:
            rows = list(csv.DictReader(fh))
        assert all(r["data"] == bt.TOY_BANNER for r in rows)
    with open(out / "daily_pnl.csv") as fh:
        hdr = next(csv.reader(fh))
    for col in (
        "date",
        "net_pnl",
        "intraday_adverse_excursion",
        "trades",
        "cum_pnl",
        "drawdown",
        "variant",
        "cost_level",
        "period",
    ):
        assert col in hdr
    # unlocking the holdout with toy data never yields a verdict
    assert (
        bt.main(
            [
                "run",
                "--manifest",
                str(mp),
                "--out",
                str(out),
                "--toy-plumbing-test",
                "--unlock-holdout",
            ]
        )
        == 0
    )
    res2 = json.loads((out / "results.json").read_text())
    assert res2["verdict_B0"] == "NO CLAIM (toy data)"
    assert res2["coverage"]["ok"] is False


def test_selection_file_tamper_detected(tmp_path):
    days = weekdays(date(2022, 12, 1), 40)  # spans train -> validation
    mp = make_manifest(
        tmp_path,
        toy_full_days(days, sym="MNQH3", seed=3),
        defs=(("MNQH3", "2023-03-17"),),
    )
    out = tmp_path / "out"
    assert (
        bt.main(
            ["run", "--manifest", str(mp), "--out", str(out), "--toy-plumbing-test"]
        )
        == 0
    )
    sel = json.loads((out / "selection.json").read_text())
    sel["validation_sha256"] = "0" * 64
    (out / "selection.json").write_text(json.dumps(sel))
    with pytest.raises(SystemExit, match="does not match"):
        bt.main(
            ["run", "--manifest", str(mp), "--out", str(out), "--toy-plumbing-test"]
        )


def test_calendar_spread_rows_are_skipped_not_traded(tmp_path):
    rows = toy_full_days(weekdays(date(2019, 7, 1), 3))
    spread = [
        [r[0], "MNQU9-MNQZ9", "5.00", "5.25", "4.75", "5.00", 2] for r in rows[:30]
    ]
    merged = sorted(rows + spread, key=lambda r: r[0])
    bt.SKIPPED.clear()
    ds = bt.load_dataset(make_manifest(tmp_path, merged), allow_toy=True)
    assert set(ds.bars) == {"MNQU9"}
    assert ds.audit["skipped"]["calendar_spread_rows"] == 30
