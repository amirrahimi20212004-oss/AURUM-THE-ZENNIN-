"""P912 — tests for the opening-drift cost and robustness gate.

Data-free (synthetic fixtures live only inside these tests and are never
written to docs/evidence), plus checks on committed P912 evidence.
"""

from __future__ import annotations

import csv
import importlib
import importlib.util
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[3]
P912 = ROOT / "apps" / "core" / "scripts" / "research" / "p912"
EV = ROOT / "docs" / "evidence" / "p912"


def _load(name: str) -> ModuleType:
    key = f"p912_{name}"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, P912 / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


C = _load("costs")
L = _load("ledger")
TAIL = _load("tail")


# ------------------------------------------------------------ units
def test_bp_points_r_round_trip() -> None:
    assert C.bp_to_points(1.0, 6700.0) == pytest.approx(0.67)
    assert C.points_to_bp(0.67, 6700.0) == pytest.approx(1.0)
    assert C.points_to_r(0.67, 33.5) == pytest.approx(0.02)
    with pytest.raises(ValueError):
        C.points_to_r(1.0, 0.0)


def _rt(
    spread: float = 0.5, slip: float = 0.0, comm: float = 0.0, stop: bool = False
) -> Any:
    entry = C.Fill(
        "buy", 100.0 + spread / 2 + slip, 100.0 - spread / 2, 100.0 + spread / 2, None
    )
    exit_ = C.Fill(
        "sell", 110.0 - spread / 2 - slip, 110.0 - spread / 2, 110.0 + spread / 2, None
    )
    return C.RoundTrip(
        entry,
        exit_,
        lots=2.0,
        point_value=1.0,
        fx=1.0,
        commission_ccy=comm,
        stop_points=10.0,
        stop_exit=stop,
    )


def test_one_spread_per_round_trip_and_commission_once() -> None:
    b = C.breakdown(_rt(spread=0.5))
    assert b["total_points"] == pytest.approx(0.5)  # half in + half out
    assert b["total_ccy"] == pytest.approx(1.0)  # 0.5 points x 2 lots
    assert b["total_r"] == pytest.approx(0.05)  # 1.0 / (10 points x 2 lots)
    b2 = C.breakdown(_rt(spread=0.5, comm=3.0))
    assert b2["total_ccy"] == pytest.approx(4.0)
    assert b2["total_r"] == pytest.approx(0.2)


def test_slippage_excludes_spread_and_stop_slip_is_separate() -> None:
    b = C.breakdown(_rt(spread=0.5, slip=0.25, stop=True))
    assert b["entry_slippage_points"] == pytest.approx(0.25)
    assert b["stop_slippage_points"] == pytest.approx(0.25)
    assert b["exit_slippage_points"] is None
    assert b["total_points"] == pytest.approx(1.0)


def test_unknown_quote_makes_total_unknown_not_zero() -> None:
    e = C.Fill("buy", 100.3, None, None, None)
    x = C.Fill("sell", 110.0, 109.9, 110.1, None)
    b = C.breakdown(C.RoundTrip(e, x, 1.0, 1.0, 1.0, 0.0, 10.0))
    assert b["status"] == "UNKNOWN" and b["total_bp"] is None


# ------------------------------------------------------------ ledger and decision
def _write_ledger(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=L.FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in L.FIELDS})


def _row(inst: str, spread: float, **kw: str) -> dict[str, str]:
    r = {
        "session_date": "2026-11-02",
        "instrument": inst,
        "status": "RECORDED",
        "direction": "long",
        "entry_bid": f"{10000 - spread / 2}",
        "entry_ask": f"{10000 + spread / 2}",
        "entry_fill_price": f"{10000 + spread / 2}",
        "exit_bid": f"{10010 - spread / 2}",
        "exit_ask": f"{10010 + spread / 2}",
        "exit_fill_price": f"{10010 - spread / 2}",
        "exit_kind": "time",
        "commission_ccy": "0",
        "stop_points": "50",
        "filled_lots": "1",
        "point_value": "1",
        "fx_to_account": "1",
    }
    r.update(kw)
    return r


def test_decision_thresholds(tmp_path: Path) -> None:
    p = tmp_path / "l.csv"
    _write_ledger(p, [_row(i, 0.5) for i in L.INSTRUMENTS for _ in range(10)])  # 0.5 bp
    assert (
        L.analyse(p, be=3.29)["decision"]
        == "COST FEASIBILITY PASSED - EDGE UNVALIDATED"
    )
    _write_ledger(p, [_row(i, 5.0) for i in L.INSTRUMENTS for _ in range(10)])  # 5 bp
    assert L.analyse(p, be=3.29)["decision"] == "TERMINATE H1"
    _write_ledger(p, [_row(i, 2.0) for i in L.INSTRUMENTS for _ in range(10)])  # 2 bp
    assert L.analyse(p, be=3.29)["decision"] == "INCONCLUSIVE"
    _write_ledger(
        p, [_row("US500.cash", 0.5) for _ in range(20)]
    )  # one instrument only
    assert L.analyse(p, be=3.29)["decision"] == "INSUFFICIENT DATA"


def test_missing_and_unknown_rows_are_never_zero_cost(tmp_path: Path) -> None:
    p = tmp_path / "l.csv"
    rows = [_row(i, 0.5) for i in L.INSTRUMENTS for _ in range(8)]
    rows += [_row("US500.cash", 0.5, status="MISSED", missed_reason="away")] * 5
    rows += [_row("US100.cash", 0.5, entry_bid="UNKNOWN", entry_ask="UNKNOWN")] * 5
    _write_ledger(p, rows)
    res = L.analyse(p, be=3.29)
    assert res["rows_by_status"]["MISSED"] == 5
    assert res["measured_round_trips"] == 16  # the UNKNOWN rows are not counted as 0
    assert res["unknown_share"] == pytest.approx(5 / 21)
    assert res["decision"] == "INSUFFICIENT DATA"  # > 20% UNKNOWN


def test_no_label_can_promote_the_edge() -> None:
    labels = {
        L.decide([0.1] * 20, {i: [0.1] * 10 for i in L.INSTRUMENTS}, 3.29, 0.0),
        L.decide([9.0] * 20, {i: [9.0] * 10 for i in L.INSTRUMENTS}, 3.29, 0.0),
        L.decide([], {}, 3.29, 1.0),
    }
    for lab in labels:
        assert "VALIDATED" not in lab.replace("UNVALIDATED", "")
        assert "PURCHASE" not in lab


def test_committed_ledger_holds_no_fabricated_rows() -> None:
    rows = list(csv.DictReader((EV / "03-demo-execution-ledger.csv").open()))
    assert rows == []  # header only until the user records real sessions


# ------------------------------------------------------------ time semantics
def test_signal_helper_maps_0930_et_across_dst(tmp_path: Path) -> None:
    server = ZoneInfo("Europe/Athens")
    et = ZoneInfo("America/New_York")
    day = date(2024, 3, 12)  # US on DST, Europe not yet: offsets differ by an hour
    f = tmp_path / "m1.csv"
    lines = ["<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>"]
    for d in [day - timedelta(days=k) for k in range(40, -1, -1)]:
        if d.weekday() > 4:
            continue
        t0 = datetime(d.year, d.month, d.day, 9, 30, tzinfo=et)
        for i in range(390):
            ts = (t0 + timedelta(minutes=i)).astimezone(server)
            px = 100.0 + (i if d == day else 0.0)  # today rises from 09:30
            lines.append(
                f"{ts:%Y.%m.%d}\t{ts:%H:%M:%S}\t{px}\t{px + 1}\t{px - 1}\t{px + 0.5}"
            )
    f.write_text("\n".join(lines))
    out = L.signal(str(f), day, "Europe/Athens")
    assert out["direction"] == "long"
    assert out["d20_points"] == pytest.approx(2.0)  # high-low of flat prior sessions
    assert out["stop_points"] == pytest.approx(1.0)
    assert (datetime(2024, 3, 12, 9, 30, tzinfo=et).astimezone(UTC).hour) == 13


# ------------------------------------------------------------ tail preservation
def test_tail_summary_keeps_extreme_losses() -> None:
    tr = [
        {"date": f"2020-01-{d:02d}", "r_base": r, "reason": "stop" if r < 0 else "time"}
        for d, r in enumerate([0.5, -1.0, -3.5, 2.0, -1.0], start=1)
    ]
    s = TAIL.summary(tr)
    assert s["worst_trade_R"] == -3.5
    assert s["trades_below_-1.2R"] == 1
    assert s["fx_breaches_by_risk_pct"]["1.0"]["daily_3pct_breach_days"] == 1


# ------------------------------------------------------------ committed evidence
def test_reproduction_was_exact() -> None:
    rep = json.loads((EV / "reproduction.json").read_text())
    for h in rep["hypotheses"].values():
        assert h["disc_val_trades_identical"] and h["holdout_trades_identical"]
    assert rep["H1"]["holm_matches_committed"]


def test_repaired_results_recompute_and_exclude_filled_sessions() -> None:
    sys.path.insert(0, str(ROOT / "apps/core/scripts/research/p911"))
    st = importlib.import_module("stats")
    r = json.loads((EV / "repair_results.json").read_text())
    h1 = r["hypotheses"]["H1_OPEN_DRIFT"]
    again = st.clustered(h1["trades_dv"], "r_base")
    assert again["mean"] == pytest.approx(h1["disc_val"]["base"]["mean"])
    worst = min(t["r_base"] for t in h1["trades_dv"] + h1["trades_holdout"])
    assert worst > -1.2  # the forward-fill artefact (-3.49 R, 2015-08-24) is gone
    assert not any(
        t["date"] == "2015-08-24" and t["inst"] == "US500" for t in h1["trades_dv"]
    )
    assert (
        r["status"]["H1_OPEN_DRIFT"]["status_under_p911_rule"]
        != "VALIDATED RESEARCH CANDIDATE"
    )


def test_break_even_definitions() -> None:
    be = json.loads((EV / "breakeven_repaired.json").read_text())
    assert (
        be["BE_frozen_rule_bp"] == be["disc_val"]["breakeven_rt_bp_with_half_stop_slip"]
    )
    assert 0 < be["BE_frozen_rule_bp"] < be["disc_val"]["breakeven_rt_bp_spread_only"]
