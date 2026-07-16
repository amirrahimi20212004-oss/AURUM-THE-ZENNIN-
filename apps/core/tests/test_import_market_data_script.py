"""Tests for `scripts/import_market_data.py` (Milestone 23, deliverable
9: exit-status and dry-run behaviour). Requires a real Postgres with
migrations applied.

Imports the script module directly (it lives outside `src/`, mirroring
its own `sys.path.insert` trick) rather than via subprocess — faster and
lets tests assert on internals if ever needed, while still exercising
the exact `main(argv)` entry point a real CLI invocation uses.
"""

import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select

from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import DatasetManifest

_SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import import_market_data  # type: ignore[import-not-found] # noqa: E402

_COLUMNS = (
    "event_timestamp,timestamp_timezone,provider_symbol,open,high,low,close,"
    "bid_open,bid_high,bid_low,bid_close,ask_open,ask_high,ask_low,ask_close,"
    "volume_type,volume"
)


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _write_clean_csv(path: Path, symbol: str) -> None:
    rows = [
        f"2024-01-02T12:{5 * i:02d}:00Z,UTC,{symbol},1900.00,1901.00,1899.00,"
        f"1900.50,,,,,,,,,tick_volume,100"
        for i in range(3)
    ]
    path.write_text(_COLUMNS + "\n" + "\n".join(rows) + "\n")


def test_main_returns_zero_for_certified_dataset(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Uses the real 'XAU/USD' canonical instrument (the script only
    auto-registers `instrument_templates`' three fixed Version-1
    instruments — an ad hoc test symbol would never resolve)."""
    path = tmp_path / "clean.csv"
    _write_clean_csv(path, "XAUUSD")
    exit_code = import_market_data.main(
        [
            "--file",
            str(path),
            "--provider",
            "sample",
            "--instrument",
            "XAU/USD",
            "--asset-class",
            "metal",
            "--timeframe",
            "5m",
            "--source-origin",
            "sample",
            "--source-dataset-id",
            _unique("ds"),
            "--source-revision",
            "rev-1",
        ]
    )
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "CERTIFIED" in out


def test_main_returns_nonzero_for_rejected_dataset(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "bad.csv"
    # invalid OHLC on every row -> zero accepted bars -> REJECTED
    path.write_text(
        _COLUMNS
        + "\n"
        + "2024-01-02T12:00:00Z,UTC,XAUUSD,1900.00,1898.00,1899.00,1900.50,"
        ",,,,,,,,tick_volume,100\n"
    )
    exit_code = import_market_data.main(
        [
            "--file",
            str(path),
            "--provider",
            "sample",
            "--instrument",
            "XAU/USD",
            "--asset-class",
            "metal",
            "--timeframe",
            "5m",
            "--source-origin",
            "sample",
            "--source-dataset-id",
            _unique("ds"),
            "--source-revision",
            "rev-1",
        ]
    )
    assert exit_code == 1
    out = capsys.readouterr().out
    assert "REJECTED" in out


def test_main_dry_run_writes_no_manifest(tmp_path: Path) -> None:
    symbol = _unique("SCRIPTSYM")
    canonical = _unique("SCRIPT/DRYRUN")
    path = tmp_path / "clean.csv"
    _write_clean_csv(path, symbol)
    source_dataset_id = _unique("ds")
    exit_code = import_market_data.main(
        [
            "--file",
            str(path),
            "--provider",
            "sample",
            "--instrument",
            canonical,
            "--asset-class",
            "metal",
            "--timeframe",
            "5m",
            "--source-origin",
            "sample",
            "--source-dataset-id",
            source_dataset_id,
            "--source-revision",
            "rev-1",
            "--dry-run",
        ]
    )
    assert exit_code in (
        0,
        1,
    )  # INSUFFICIENT_METADATA (1) since not registered in dry-run
    with session_scope() as session:
        rows = (
            session.execute(
                select(DatasetManifest).where(
                    DatasetManifest.canonical_instrument == canonical
                )
            )
            .scalars()
            .all()
        )
    assert rows == []


def test_main_missing_file_returns_two() -> None:
    exit_code = import_market_data.main(
        [
            "--file",
            "/nonexistent/path/does-not-exist.csv",
            "--provider",
            "sample",
            "--instrument",
            "XAU/USD",
            "--asset-class",
            "metal",
            "--timeframe",
            "5m",
            "--source-origin",
            "sample",
            "--source-dataset-id",
            "ds",
            "--source-revision",
            "rev-1",
        ]
    )
    assert exit_code == 2
