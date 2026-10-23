"""S03 v1.1 (owner Decision A): only the daily-input dependency changes.
Structural and synthetic tests only; no historical outcome is read."""

from __future__ import annotations

import hashlib
import random
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import s02_month_end as m2  # type: ignore[import-not-found]
import s03_month_end as v1  # type: ignore[import-not-found]
import s03_month_end_v1_1 as v11  # type: ignore[import-not-found]

V1_SHA = "08a75554f576f97d1ad8e37e07f564b466e28f978c8862922134fff6e7f911d4"


def test_v1_runner_is_byte_identical_to_its_freeze() -> None:
    assert hashlib.sha256(Path(v1.__file__).read_bytes()).hexdigest() == V1_SHA
    assert (
        v1.PREREG_SHA
        == "95484c136cd3b97cba361fb49b27d8057799d128ddbeb238ff62c474aeec6a9e"
    )


def test_v1_1_reuses_every_v1_statistical_object() -> None:
    src = Path(v11.__file__).read_text()
    for name in ("audit", "analyse", "status", "PRIMARY", "SECONDARY", "PREREG_SHA"):
        assert f"v1.{name}" in src
    for name in (
        "def audit",
        "def analyse",
        "def status",
        "def slope",
        "def diff_test",
        "COSTS_BP",
        "HAC_LAG",
        "ALPHA",
        "WINDOWS",
    ):
        assert name not in src, name


def test_load_daily_equals_v1_loader_on_spy_and_tlt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Synthetic vendor rows: identical SPY/TLT indices, no GLD/QQQ read."""
    rng = random.Random(4)
    days = v11.D.sessions(date(2008, 1, 2), date(2009, 12, 31))
    rows = {
        s: [{"ts": d.isoformat(), "close": 100 + rng.random()} for d in days]
        for s in ("SPY", "TLT", "QQQ", "GLD")
    }
    divs = {
        s: [{"effective_date": days[50].isoformat(), "dividend_amount": 0.5}]
        for s in ("SPY", "TLT", "QQQ", "GLD")
    }
    read: list[str] = []

    def candles(s: str) -> Any:
        read.append(s)
        return rows[s]

    monkeypatch.setattr(v11.D, "FIRST", date(2008, 1, 2))
    monkeypatch.setattr(v11.D, "LAST", date(2009, 12, 31))
    monkeypatch.setattr(v11.D, "candles_1d", candles)
    monkeypatch.setattr(v11.D, "reference", lambda ds, s: divs[s])
    c1, t1 = v11.load_daily()
    assert read == ["SPY", "TLT"]
    c0, t0 = m2.load()
    assert c1 == c0 and sorted(t1) == ["SPY", "TLT"]
    assert all(t1[s] == t0[s] for s in ("SPY", "TLT"))


def test_guard2_allows_every_v1_1_read() -> None:
    lines = v11.guard_reads()
    assert len(lines) == 6 and all("EXPLORATORY" in x for x in lines)
    assert not any(x.startswith(("GLD", "QQQ daily")) for x in lines)


def test_inputs_exclude_gld_and_qqq_daily() -> None:
    names = [f.name for f in v11.input_files()]
    assert len(names) == 48
    assert not any(n.startswith(("GLD", "QQQ_1d", "QQQ_div")) for n in names)


def test_run_refuses_before_loading_any_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(v11, "load", lambda: pytest.fail("data loaded before approval"))
    monkeypatch.setattr(
        v11, "load_daily", lambda: pytest.fail("data loaded before approval")
    )
    monkeypatch.setattr(sys, "argv", ["s03_month_end_v1_1.py", "run"])
    monkeypatch.delenv("AREE_S03_V11_APPROVED", raising=False)
    with pytest.raises(SystemExit):
        v11.main()
    monkeypatch.setenv("AREE_S03_V11_APPROVED", "0" * 64)
    with pytest.raises(SystemExit):
        v11.main()
