"""AREE S03: structural tests. No network, no market data, no outcomes."""

from __future__ import annotations

import math
import random
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import s02_data as d2  # type: ignore[import-not-found]
import s03_core as c3  # type: ignore[import-not-found]
import s03_month_end as m3  # type: ignore[import-not-found]


def _cal() -> Any:
    return d2.sessions(date(2016, 1, 4), date(2018, 12, 31))


def _tr(cal: list[date], seed: int) -> list[float]:
    rng = random.Random(seed)
    v = [1.0]
    for _ in cal[1:]:
        v.append(v[-1] * math.exp(rng.gauss(0, 0.01)))
    return v


def _bars(cal: list[date], seed: int, drop: tuple[date, ...] = ()) -> Any:
    rng = random.Random(seed)
    out = {}
    for d in cal:
        px, b = 100.0, {}
        for k in range(390):
            o = px
            c = o * math.exp(rng.gauss(0, 0.0005))
            if (d, k) not in drop:
                b[k] = (o, max(o, c), min(o, c), c, 10.0)
            px = c
        out[d.isoformat()] = b
    return out


def test_month_positions_and_control_days() -> None:
    days = c3.calendar_days(_cal())
    for d in days:
        assert 1 <= d.pos <= d.n_month
        if d.is_control:
            assert d.pos >= 5 and d.n_month - d.pos >= 4
    assert sum(d.is_month_end for d in days) == 35  # Feb 2016 .. Dec 2018


def test_signal_never_reads_session_d_or_later() -> None:
    cal = _cal()
    days = c3.calendar_days(cal)
    eq, bd = _tr(cal, 1), _tr(cal, 2)
    for d in days:
        x = c3.signal(eq, bd, d)
        if x is None:
            assert d.pos == 1
            continue
        pe = eq[: d.i] + [1e9] * (len(eq) - d.i)
        pb = bd[: d.i] + [1e9] * (len(bd) - d.i)
        assert c3.signal(pe, pb, d) == x


def test_window_return_requires_real_entry_and_exit_bars_and_coverage() -> None:
    b = {k: (100.0, 100.0, 100.0, 100.0 + k / 100, 1.0) for k in range(390)}
    assert c3.window_return(b, 330, 389) == pytest.approx(math.log(103.89 / 100.0))
    assert c3.window_return({k: v for k, v in b.items() if k != 330}, 330, 389) is None
    sparse = {k: v for k, v in b.items() if k in (330, 389) or k < 300}
    assert c3.window_return(sparse, 330, 389) is None


def test_analysis_runs_end_to_end_on_synthetic_data() -> None:
    cal = _cal()
    days = c3.calendar_days(cal)
    tr = {s: _tr(cal, i) for i, s in enumerate(("SPY", "TLT", "QQQ", "GLD"))}
    intr = {s: _bars(cal, 10 + i) for i, s in enumerate(("ES.F", "NQ.F", "SPY", "QQQ"))}
    assert m3.audit(cal, days, tr)["violations"] == 0
    r = m3.analyse(cal, days, tr, intr, "ES.F")
    assert set(r) >= {"A1", "B1", "falsifiers", "C_economics"}
    assert len(r["falsifiers"]["detail"]["variants"]) == 6
    st = m3.status(r)
    assert st["overall"].startswith("EXPLORATORY")


def test_run_refuses_before_loading_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(m3, "load", lambda: pytest.fail("data loaded before approval"))
    monkeypatch.setattr(
        m3.m2, "load", lambda: pytest.fail("data loaded before approval")
    )
    monkeypatch.delenv("AREE_S03_APPROVED", raising=False)
    monkeypatch.setattr(sys, "argv", ["s03_month_end.py", "run"])
    with pytest.raises(SystemExit):
        m3.main()


def test_analysis_uses_only_spy_and_tlt_daily_series() -> None:
    """Evidence for the S03 runner blocker (doc 19): GLD and QQQ daily are
    loaded by the shared S02 loader but never read. Removing them from the
    daily inputs must leave every S03 result identical."""
    cal = _cal()
    days = c3.calendar_days(cal)
    full = {s: _tr(cal, i) for i, s in enumerate(("SPY", "TLT", "QQQ", "GLD"))}
    only = {s: full[s] for s in ("SPY", "TLT")}
    intr = {s: _bars(cal, 10 + i) for i, s in enumerate(("ES.F", "NQ.F", "SPY", "QQQ"))}
    for inst in ("ES.F", "NQ.F", "SPY"):
        assert m3.analyse(cal, days, full, intr, inst) == m3.analyse(
            cal, days, only, intr, inst
        )
    assert m3.audit(cal, days, full) == m3.audit(cal, days, only)
