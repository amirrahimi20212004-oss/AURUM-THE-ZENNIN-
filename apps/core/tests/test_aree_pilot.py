"""AREE pilot S01: structural tests that need no network and no data.

They check code behaviour (guard, sessions, causality, execution, stats),
never strategy performance.
"""

from __future__ import annotations

import copy
import random
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import core  # type: ignore[import-not-found]
import lse  # type: ignore[import-not-found]
import stats  # type: ignore[import-not-found]


def _rows(
    day: date, n: int = core.N_BARS, seed: int = 0, skip: int | None = None
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    t0 = datetime(day.year, day.month, day.day, 14, 30, tzinfo=UTC)  # 09:30 EST
    if date(day.year, 3, 15) <= day <= date(day.year, 10, 31):
        t0 -= timedelta(hours=1)  # EDT, inside the test's chosen dates
    px, out = 100.0 + seed, []
    for i in range(n):
        if i == skip:
            continue
        o = px
        c = o + rng.uniform(-0.1, 0.1)
        out.append(
            {
                "ts": (t0 + timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M:%S"),
                "open": o,
                "high": max(o, c) + 0.02,
                "low": min(o, c) - 0.02,
                "close": c,
                "volume": 1000.0 + i,
            }
        )
        px = c
    return out


def _tape(ndays: int = 130) -> Any:
    rows: list[dict[str, Any]] = []
    d, k = date(2010, 1, 4), 0
    while k < ndays:
        if d.weekday() < 5:
            rows += _rows(d, seed=k)
            k += 1
        d += timedelta(days=1)
    return core.sessions("SPY", rows)[0]


@pytest.mark.parametrize(
    ("s", "e"),
    [
        (date(2007, 12, 1), date(2008, 1, 2)),
        (date(2022, 12, 30), date(2023, 1, 2)),
        (date(2026, 10, 1), date(2026, 10, 2)),
        (date(2005, 1, 1), date(2005, 2, 1)),
    ],
)
def test_guard_refuses_reserved_consumed_and_forward(s: date, e: date) -> None:
    with pytest.raises(lse.ForbiddenPartitionError):
        lse.guard(s, e)


def test_guard_allows_pilot_window() -> None:
    lse.guard(date(2008, 1, 1), date(2023, 1, 1))


def test_load_refuses_before_any_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(lse, "_request", lambda p: pytest.fail("request made"))
    with pytest.raises(lse.ForbiddenPartitionError):
        lse.load("SPY", range(2023, 2024), tmp_path)


def test_incomplete_session_is_dropped_not_filled() -> None:
    rows = _rows(date(2010, 1, 4)) + _rows(date(2010, 1, 5), skip=200)
    ss, audit = core.sessions("SPY", rows)
    assert [s.day for s in ss] == ["2010-01-04"]
    assert audit["incomplete"] == 1


def test_bar_zero_is_0930_eastern_in_winter_and_summer() -> None:
    for d in (date(2010, 1, 4), date(2010, 7, 6)):
        ss, _ = core.sessions("SPY", _rows(d))
        assert len(ss) == 1 and len(ss[0]) == core.N_BARS


def test_no_trade_without_20_prior_sessions() -> None:
    ss = _tape(21)
    assert core.open_drift(ss[19]) is None
    assert core.open_drift(ss[20]) is not None or ss[20].c[4] == ss[20].o[0]


def test_future_poisoning_leaves_trade_and_features_identical() -> None:
    ss = _tape(130)
    checked = 0
    for s in ss[100:]:
        t = core.open_drift(s)
        if t is None:
            continue
        f = core.features(s, t)
        z = copy.copy(s)
        for a in ("o", "h", "l", "c", "v"):
            arr = list(getattr(s, a))
            arr[core.ENTRY_BAR :] = [1e9] * (len(arr) - core.ENTRY_BAR)
            setattr(z, a, arr)
        t2 = core.open_drift(z)
        assert t2 == t
        assert core.features(z, t2) == f
        checked += 1
    assert checked > 10


def test_view_refuses_entry_bar() -> None:
    s = _tape(1)[0]
    with pytest.raises(IndexError):
        core.View(s, core.ENTRY_BAR).o(core.ENTRY_BAR)


def _flat_session(path: dict[int, tuple[float, float, float]]) -> Any:
    o = [100.0] * core.N_BARS
    s = core.Session(
        "X", "2010-01-04", list(o), list(o), list(o), list(o), [1.0] * core.N_BARS
    )
    for j, (op, hi, lo) in path.items():
        s.o[j], s.h[j], s.l[j], s.c[j] = op, hi, lo, op
    return s


def test_time_exit_and_costs_are_one_spread_per_round_trip() -> None:
    s = _flat_session({core.EXIT_BAR: (101.0, 101.0, 101.0)})
    r = core.resolve(s, core.Trade(1, 1.0), 0.0, 0.0)
    assert r["reason"] == "time" and r["r"] == pytest.approx(1.0)
    rc = core.resolve(s, core.Trade(1, 1.0), 2.0, 0.0)
    assert rc["r"] == pytest.approx(1.0 - 2.0e-4 * 100.0)


def test_stop_first_and_gap_through() -> None:
    s = _flat_session({10: (98.0, 98.0, 98.0)})  # opens through a 99 stop
    r = core.resolve(s, core.Trade(1, 1.0), 0.0, 0.0)
    assert r["reason"] == "stop" and r["r"] == pytest.approx(-2.0)


def test_cell_diff_matches_difference_of_means() -> None:
    rs = [1.0, 2.0, 3.0, 0.0, 0.0, 1.0]
    ds = ["a", "b", "c", "d", "e", "f"]
    d = stats.cell_diff(rs, ds, [True, True, True, False, False, False])
    assert d["diff"] == pytest.approx(2.0 - 1 / 3)


def test_random_abstention_null_is_not_beaten_by_random_policy() -> None:
    rng = random.Random(1)
    rs = [rng.gauss(0, 1) for _ in range(400)]
    keep = [rng.random() < 0.5 for _ in rs]
    assert stats.random_abstention(rs, keep, reps=500)["p"] > 0.01


def test_holm_is_monotone() -> None:
    h = stats.holm({"a": 0.01, "b": 0.02, "c": 0.04})
    assert h["a"] == pytest.approx(0.03) and h["b"] == pytest.approx(0.04)
    assert h["c"] == pytest.approx(0.04)


def test_inventory_cites_only_existing_evidence() -> None:
    import subprocess

    import inventory  # type: ignore[import-not-found]

    for sha in inventory.REFS.values():
        if subprocess.run(
            ["git", "cat-file", "-e", sha], capture_output=True
        ).returncode:
            pytest.skip("research branches not fetched in this checkout")
    assert inventory.missing() == []
    ids = [r["id"] for r in inventory.ROWS]
    assert len(ids) == len(set(ids))


def test_s01_adequacy_numbers_never_ease_as_cost_rises() -> None:
    import power_audit  # type: ignore[import-not-found]

    if not power_audit.LEDGER.exists():
        pytest.skip("S01 ledger not present")
    assert power_audit.violations(power_audit.audit(power_audit.load())) == []


def test_power_audit_catches_a_cost_defined_target() -> None:
    """A design 'powered' only at a higher cost must be flagged."""
    import power_audit

    row = {"mean_R": 0.01, "se_R": 0.02, "mde_R": 0.05}
    fake = {
        "explore": {
            "gross": {
                **row,
                "trades_to_confirm_observed": 9e4,
                "powered_for_observed": 0.0,
            },
            "optimistic": {
                **row,
                "trades_to_confirm_observed": 9e4,
                "powered_for_observed": 0.0,
            },
            "base": {
                **row,
                "trades_to_confirm_observed": 9e4,
                "powered_for_observed": 0.0,
            },
            "conservative": {
                **row,
                "trades_to_confirm_observed": 1e3,
                "powered_for_observed": 1.0,
            },
        }
    }
    v = power_audit.violations(fake)
    assert any("required sample fell" in x for x in v)
    assert any("became 'powered'" in x for x in v)
