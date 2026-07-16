"""Tests for `dataset_import` (Milestone 23, deliverable 3). Requires a
real Postgres with migrations applied (canonical-symbol resolution reads
`instrument_registry`, DB-backed).

Every test registers its own uuid-suffixed instrument so it never
depends on `instrument_templates`' seeded rows or another test's rows
(Test Isolation Pattern)."""

import uuid
from pathlib import Path

from aurum_core.marketdata.dataset_import import (
    AMBIGUOUS_TIMESTAMP,
    CONFLICTING_DUPLICATE,
    INVALID_NUMERIC,
    INVALID_OHLC,
    MALFORMED_ROW,
    import_dataset_file,
)
from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)

_COLUMNS = (
    "event_timestamp,timestamp_timezone,provider_symbol,open,high,low,close,"
    "bid_open,bid_high,bid_low,bid_close,ask_open,ask_high,ask_low,ask_close,"
    "volume_type,volume"
)


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _register_instrument(tmp_symbol: str, provider_symbol: str) -> None:
    register_instrument_metadata(
        InstrumentMetadata(
            canonical_symbol=tmp_symbol,
            metadata_version="v-test-1",
            asset_class="metal",
            series_type="cash_session",
            base_currency="XAU",
            quote_currency="USD",
            price_precision=None,
            tick_size=None,
            trading_timezone=None,
            session_calendar_ref=None,
            weekend_rule=None,
            dst_behavior=None,
            expected_timeframes=("5m", "15m", "1h", "1d"),
            volume_semantics="unknown",
            bid_ask_available=None,
            provider_symbol_map={"sample": provider_symbol},
            requires_provider_verification=True,
            verification_notes="test fixture, unconfirmed by design",
        )
    )


def _write_csv(path: Path, rows: list[str]) -> None:
    path.write_text(_COLUMNS + "\n" + "\n".join(rows) + "\n")


def _row(
    ts: str = "2024-01-02T12:00:00Z",
    tz: str = "UTC",
    symbol: str = "SYM",
    o: str = "1900.00",
    h: str = "1901.00",
    lo: str = "1899.00",
    c: str = "1900.50",
    bid: tuple[str, str, str, str] | None = None,
    ask: tuple[str, str, str, str] | None = None,
    volume_type: str = "tick_volume",
    volume: str = "100",
) -> str:
    bid_vals = bid or ("", "", "", "")
    ask_vals = ask or ("", "", "", "")
    return ",".join(
        [ts, tz, symbol, o, h, lo, c, *bid_vals, *ask_vals, volume_type, volume]
    )


def test_valid_file_imports_all_bars(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/VALID")
    _register_instrument(canonical, symbol)
    path = tmp_path / "valid.csv"
    _write_csv(
        path,
        [
            _row(ts="2024-01-02T12:00:00Z", symbol=symbol),
            _row(ts="2024-01-02T12:05:00Z", symbol=symbol),
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.rows_read == 2
    assert len(result.accepted_bars) == 2
    assert result.rejected_rows == ()
    assert all(bar.quality_status == "ok" for bar in result.accepted_bars)


def test_malformed_row_missing_price_is_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/MALFORMED")
    _register_instrument(canonical, symbol)
    path = tmp_path / "malformed.csv"
    _write_csv(path, [_row(symbol=symbol, o="")])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert len(result.rejected_rows) == 1
    assert result.rejected_rows[0].reason_code in (
        MALFORMED_ROW,
        INVALID_NUMERIC,
        INVALID_OHLC,
    )


def test_ambiguous_timestamp_missing_timezone_column_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/AMBIG")
    _register_instrument(canonical, symbol)
    path = tmp_path / "ambig.csv"
    _write_csv(path, [_row(symbol=symbol, tz="")])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert len(result.rejected_rows) == 1
    assert result.rejected_rows[0].reason_code == AMBIGUOUS_TIMESTAMP


def test_non_utc_timezone_declaration_rejected(tmp_path: Path) -> None:
    """Proxy for "timezone conversion"/"DST transitions": only 'UTC' is
    supported this milestone (B-01/B-08/B-09 unresolved) — any other
    declared zone is rejected outright, never DST-converted."""
    symbol = _unique("SYM")
    canonical = _unique("TEST/NONUTC")
    _register_instrument(canonical, symbol)
    path = tmp_path / "nonutc.csv"
    _write_csv(path, [_row(symbol=symbol, tz="America/New_York")])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert len(result.rejected_rows) == 1
    assert result.rejected_rows[0].reason_code == AMBIGUOUS_TIMESTAMP


def test_conflicting_explicit_offset_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/OFFSETCONFLICT")
    _register_instrument(canonical, symbol)
    path = tmp_path / "offset.csv"
    _write_csv(path, [_row(ts="2024-01-02T12:00:00+02:00", symbol=symbol)])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert len(result.rejected_rows) == 1
    assert result.rejected_rows[0].reason_code == AMBIGUOUS_TIMESTAMP


def test_exact_duplicate_row_is_deduped(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/DUP")
    _register_instrument(canonical, symbol)
    path = tmp_path / "dup.csv"
    row = _row(symbol=symbol)
    _write_csv(path, [row, row])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert len(result.accepted_bars) == 1
    assert result.duplicate_count == 1
    assert result.conflicting_duplicate_count == 0


def test_conflicting_duplicate_rejected_and_first_kept(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/CONFLICT")
    _register_instrument(canonical, symbol)
    path = tmp_path / "conflict.csv"
    _write_csv(
        path,
        [
            _row(symbol=symbol, o="1900.00", h="1901.00", lo="1899.00", c="1900.50"),
            _row(symbol=symbol, o="1950.00", h="1951.00", lo="1949.00", c="1950.50"),
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert len(result.accepted_bars) == 1
    assert result.accepted_bars[0].mid.open.as_decimal_string() == "1900.00"
    assert result.conflicting_duplicate_count == 1
    assert result.rejected_rows[0].reason_code == CONFLICTING_DUPLICATE


def test_out_of_order_row_detected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/OOO")
    _register_instrument(canonical, symbol)
    path = tmp_path / "ooo.csv"
    _write_csv(
        path,
        [
            _row(ts="2024-01-02T12:05:00Z", symbol=symbol),
            _row(ts="2024-01-02T12:00:00Z", symbol=symbol),
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.out_of_order_count == 1
    assert len(result.accepted_bars) == 2  # detected, not dropped


def test_invalid_ohlc_row_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/BADOHLC")
    _register_instrument(canonical, symbol)
    path = tmp_path / "badohlc.csv"
    _write_csv(path, [_row(symbol=symbol, h="1898.00")])  # high < open/close
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert result.rejected_rows[0].reason_code == INVALID_OHLC


def test_nan_and_infinity_prices_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/NANINF")
    _register_instrument(canonical, symbol)
    path = tmp_path / "naninf.csv"
    _write_csv(
        path,
        [
            _row(symbol=symbol, o="NaN"),
            _row(ts="2024-01-02T12:05:00Z", symbol=symbol, o="Infinity"),
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert len(result.rejected_rows) == 2
    assert all(r.reason_code == INVALID_NUMERIC for r in result.rejected_rows)


def test_zero_and_negative_prices_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/ZERONEG")
    _register_instrument(canonical, symbol)
    path = tmp_path / "zeroneg.csv"
    _write_csv(
        path,
        [
            _row(symbol=symbol, o="0"),
            _row(ts="2024-01-02T12:05:00Z", symbol=symbol, o="-1.00"),
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert len(result.rejected_rows) == 2


def test_weekend_bar_is_flagged(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/WEEKEND")
    _register_instrument(canonical, symbol)
    path = tmp_path / "weekend.csv"
    # 2024-01-06 is a Saturday.
    _write_csv(path, [_row(ts="2024-01-06T12:00:00Z", symbol=symbol)])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.weekend_anomaly_count == 1
    assert result.accepted_bars[0].quality_status == "flagged"
    assert "WEEKEND_ANOMALY" in result.accepted_bars[0].quality_flags


def test_session_boundary_misalignment_flagged(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/MISALIGN")
    _register_instrument(canonical, symbol)
    path = tmp_path / "misalign.csv"
    _write_csv(path, [_row(ts="2024-01-02T12:00:07Z", symbol=symbol)])  # not on 5m grid
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.session_anomaly_count == 1
    assert "SESSION_BOUNDARY_MISALIGNED" in result.accepted_bars[0].quality_flags


def test_unmapped_provider_symbol_rejected(tmp_path: Path) -> None:
    canonical = _unique("TEST/UNMAPPED")
    path = tmp_path / "unmapped.csv"
    _write_csv(path, [_row(symbol=_unique("NEVER-REGISTERED"))])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert result.rejected_rows[0].reason_code == MALFORMED_ROW


def test_provider_symbol_resolving_to_different_instrument_rejected(
    tmp_path: Path,
) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/REAL")
    other_canonical = _unique("TEST/OTHER")
    _register_instrument(canonical, symbol)
    path = tmp_path / "mismatch.csv"
    _write_csv(path, [_row(symbol=symbol)])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=other_canonical,  # declared instrument does not match
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert result.rejected_rows[0].reason_code == MALFORMED_ROW


def test_volume_without_declared_type_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/VOLNOTYPE")
    _register_instrument(canonical, symbol)
    path = tmp_path / "volnotype.csv"
    _write_csv(path, [_row(symbol=symbol, volume_type="", volume="100")])
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert result.rejected_rows[0].reason_code == MALFORMED_ROW


def test_zero_volume_sequence_detected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/ZEROVOL")
    _register_instrument(canonical, symbol)
    path = tmp_path / "zerovol.csv"
    rows = [
        _row(ts=f"2024-01-02T12:{5 * i:02d}:00Z", symbol=symbol, volume="0")
        for i in range(6)
    ]
    _write_csv(path, rows)
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.zero_volume_sequence_detected is True


def test_precision_inconsistency_detected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/PRECISION")
    _register_instrument(canonical, symbol)
    path = tmp_path / "precision.csv"
    _write_csv(
        path,
        [
            _row(symbol=symbol, o="1900.00", h="1901.00", lo="1899.00", c="1900.50"),
            _row(
                ts="2024-01-02T12:05:00Z",
                symbol=symbol,
                o="1900.000",
                h="1901.000",
                lo="1899.000",
                c="1900.500",
            ),
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.precision_inconsistency_detected is True


def test_bid_ask_partial_fill_rejected(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/PARTIALBIDASK")
    _register_instrument(canonical, symbol)
    path = tmp_path / "partial.csv"
    _write_csv(
        path,
        [_row(symbol=symbol, bid=("1899.90", "", "", ""))],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert result.accepted_bars == ()
    assert result.rejected_rows[0].reason_code == INVALID_OHLC


def test_bid_ask_fully_present_is_accepted(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/FULLBIDASK")
    _register_instrument(canonical, symbol)
    path = tmp_path / "full.csv"
    _write_csv(
        path,
        [
            _row(
                symbol=symbol,
                bid=("1899.90", "1900.90", "1898.90", "1900.40"),
                ask=("1900.10", "1901.10", "1899.10", "1900.60"),
            )
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id="ds-1",
        source_revision="rev-1",
    )
    assert len(result.accepted_bars) == 1
    bar = result.accepted_bars[0]
    assert bar.bid is not None
    assert bar.ask is not None
