"""Tests for `dataset_certification` (Milestone 23, deliverables 4, 5,
7, 11). Requires a real Postgres with migrations applied."""

import uuid
from pathlib import Path

import pytest
from sqlalchemy import select

from aurum_core.marketdata.dataset_certification import (
    DatasetIdentityConflictError,
    DatasetNotPromotableError,
    assert_dataset_promotable_for_research,
    certify_dataset,
    compute_dataset_content_hash,
    compute_dataset_fingerprint,
    compute_dataset_id,
    get_dataset_manifest,
)
from aurum_core.marketdata.dataset_import import ImportResult, import_dataset_file
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)
from aurum_core.marketdata.models import DatasetCertificationRecord, DatasetManifest

_COLUMNS = (
    "event_timestamp,timestamp_timezone,provider_symbol,open,high,low,close,"
    "bid_open,bid_high,bid_low,bid_close,ask_open,ask_high,ask_low,ask_close,"
    "volume_type,volume"
)


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _register_instrument(canonical: str, provider_symbol: str) -> str:
    version = "v-test-1"
    register_instrument_metadata(
        InstrumentMetadata(
            canonical_symbol=canonical,
            metadata_version=version,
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
    return version


def _row(ts: str, symbol: str, volume: str = "100") -> str:
    return ",".join(
        [
            ts,
            "UTC",
            symbol,
            "1900.00",
            "1901.00",
            "1899.00",
            "1900.50",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "tick_volume",
            volume,
        ]
    )


def _write_csv(path: Path, rows: list[str]) -> None:
    path.write_text(_COLUMNS + "\n" + "\n".join(rows) + "\n")


def _clean_5m_dataset(tmp_path: Path, n_bars: int = 3) -> tuple[str, str, ImportResult]:
    """Returns (canonical_instrument, metadata_version, import_result) for
    `n_bars` contiguous, clean 5m bars starting 2024-01-02T12:00:00Z (a
    Tuesday, on the 5m grid — no weekend/session anomalies)."""
    symbol = _unique("SYM")
    canonical = _unique("TEST/CLEAN")
    version = _register_instrument(canonical, symbol)
    path = tmp_path / "clean.csv"
    rows = [
        _row(ts=f"2024-01-02T12:{5 * i:02d}:00Z", symbol=symbol) for i in range(n_bars)
    ]
    _write_csv(path, rows)
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
    )
    return canonical, version, result


def test_clean_dataset_certifies(tmp_path: Path) -> None:
    canonical, version, result = _clean_5m_dataset(tmp_path)
    report = certify_dataset(
        result,
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=version,
    )
    assert report.certification_status == "CERTIFIED"
    assert report.total_rows == 3
    assert report.missing_bar_count == 0
    assert report.completeness_percentage_string() == "100.00%"


def test_missing_bars_yield_certified_with_warnings(tmp_path: Path) -> None:
    symbol = _unique("SYM")
    canonical = _unique("TEST/GAP")
    version = _register_instrument(canonical, symbol)
    path = tmp_path / "gap.csv"
    _write_csv(
        path,
        [
            _row(ts="2024-01-02T12:00:00Z", symbol=symbol),
            _row(ts="2024-01-02T12:15:00Z", symbol=symbol),  # skips :05 and :10
        ],
    )
    result = import_dataset_file(
        path,
        source_provider="sample",
        canonical_instrument=canonical,
        asset_class="metal",
        timeframe="5m",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
    )
    report = certify_dataset(
        result,
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=version,
    )
    assert report.certification_status == "CERTIFIED_WITH_WARNINGS"
    assert report.missing_bar_count == 2
    assert report.expected_rows == 4


def test_zero_rows_rejected(tmp_path: Path) -> None:
    canonical, version, result = _clean_5m_dataset(tmp_path, n_bars=0)
    report = certify_dataset(
        result,
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=version,
    )
    assert report.certification_status == "REJECTED"
    assert "NO_ACCEPTED_ROWS" in report.certification_reasons


def test_unsupported_timeframe_yields_unsupported_source(tmp_path: Path) -> None:
    canonical, version, result = _clean_5m_dataset(tmp_path)
    report = certify_dataset(
        result,
        canonical_instrument=canonical,
        timeframe="3m",  # not in DATASET_TIMEFRAME_SECONDS
        source_provider="sample",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=version,
    )
    assert report.certification_status == "UNSUPPORTED_SOURCE"


def test_missing_instrument_metadata_yields_insufficient_metadata(
    tmp_path: Path,
) -> None:
    canonical, _version, result = _clean_5m_dataset(tmp_path)
    report = certify_dataset(
        result,
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id=_unique("ds"),
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=None,
    )
    assert report.certification_status == "INSUFFICIENT_METADATA"


def test_deterministic_fingerprint_same_content_same_config(tmp_path: Path) -> None:
    canonical, version, result = _clean_5m_dataset(tmp_path)
    kwargs = {
        "canonical_instrument": canonical,
        "timeframe": "5m",
        "source_provider": "sample",
        "source_dataset_id": _unique("ds"),
        "source_revision": "rev-1",
        "source_origin": "sample",
        "instrument_metadata_version": version,
    }
    report_a = certify_dataset(result, dry_run=True, **kwargs)  # type: ignore[arg-type]
    report_b = certify_dataset(result, dry_run=True, **kwargs)  # type: ignore[arg-type]
    assert report_a.dataset_fingerprint == report_b.dataset_fingerprint
    assert report_a.dataset_id == report_b.dataset_id


def test_identity_conflict_on_content_change_under_same_revision(
    tmp_path: Path,
) -> None:
    canonical, version, result_a = _clean_5m_dataset(tmp_path, n_bars=3)
    same_source_dataset_id = _unique("ds")
    certify_dataset(
        result_a,
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id=same_source_dataset_id,
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=version,
    )
    # Same identity tuple, different content (5 bars instead of 3).
    _, _, result_b = _clean_5m_dataset(tmp_path, n_bars=5)
    with pytest.raises(DatasetIdentityConflictError):
        certify_dataset(
            result_b,
            canonical_instrument=canonical,
            timeframe="5m",
            source_provider="sample",
            source_dataset_id=same_source_dataset_id,
            source_revision="rev-1",
            source_origin="sample",
            instrument_metadata_version=version,
        )


def test_reimport_same_content_is_idempotent(tmp_path: Path) -> None:
    canonical, version, result = _clean_5m_dataset(tmp_path)
    kwargs = {
        "canonical_instrument": canonical,
        "timeframe": "5m",
        "source_provider": "sample",
        "source_dataset_id": _unique("ds"),
        "source_revision": "rev-1",
        "source_origin": "sample",
        "instrument_metadata_version": version,
    }
    report_a = certify_dataset(result, **kwargs)  # type: ignore[arg-type]
    report_b = certify_dataset(result, **kwargs)  # type: ignore[arg-type]
    assert report_a.dataset_id == report_b.dataset_id
    assert report_a.dataset_fingerprint == report_b.dataset_fingerprint
    manifest = get_dataset_manifest(report_a.dataset_id)
    assert manifest is not None


def test_dry_run_performs_no_database_write(tmp_path: Path) -> None:
    canonical, version, result = _clean_5m_dataset(tmp_path)
    dataset_id = compute_dataset_id(
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id="dry-run-ds",
        source_revision="rev-1",
    )
    report = certify_dataset(
        result,
        canonical_instrument=canonical,
        timeframe="5m",
        source_provider="sample",
        source_dataset_id="dry-run-ds",
        source_revision="rev-1",
        source_origin="sample",
        instrument_metadata_version=version,
        dry_run=True,
    )
    assert report.certification_status == "CERTIFIED"
    with session_scope() as session:
        manifest_row = session.get(DatasetManifest, dataset_id)
        cert_rows = (
            session.execute(
                select(DatasetCertificationRecord).where(
                    DatasetCertificationRecord.dataset_id == dataset_id
                )
            )
            .scalars()
            .all()
        )
    assert manifest_row is None
    assert cert_rows == []


def test_promotable_guard_rejects_non_real_market_origin() -> None:
    with pytest.raises(DatasetNotPromotableError):
        assert_dataset_promotable_for_research(
            certification_status="CERTIFIED", source_origin="sample"
        )
    with pytest.raises(DatasetNotPromotableError):
        assert_dataset_promotable_for_research(
            certification_status="CERTIFIED", source_origin="synthetic"
        )


def test_promotable_guard_rejects_unfavourable_status() -> None:
    with pytest.raises(DatasetNotPromotableError):
        assert_dataset_promotable_for_research(
            certification_status="REJECTED", source_origin="real_market"
        )


def test_promotable_guard_allows_real_market_certified() -> None:
    assert_dataset_promotable_for_research(
        certification_status="CERTIFIED", source_origin="real_market"
    )
    assert_dataset_promotable_for_research(
        certification_status="CERTIFIED_WITH_WARNINGS", source_origin="real_market"
    )


def test_compute_dataset_content_hash_ignores_row_order(tmp_path: Path) -> None:
    _canonical, _version, result = _clean_5m_dataset(tmp_path, n_bars=3)
    forward = compute_dataset_content_hash(result.accepted_bars)
    reversed_bars = tuple(reversed(result.accepted_bars))
    backward = compute_dataset_content_hash(reversed_bars)
    assert forward == backward


def test_fingerprint_changes_when_content_changes(tmp_path: Path) -> None:
    _canonical_a, _va, result_a = _clean_5m_dataset(tmp_path, n_bars=3)
    hash_a = compute_dataset_content_hash(result_a.accepted_bars)
    fp_a = compute_dataset_fingerprint(
        content_hash=hash_a,
        source_provider="sample",
        source_dataset_id="ds",
        source_revision="rev-1",
        instrument_metadata_version="v1",
        timeframe="5m",
        timezone_interpretation="UTC",
        ingestion_config_version="v1",
        code_version="v1",
    )
    _canonical_b, _vb, result_b = _clean_5m_dataset(tmp_path, n_bars=5)
    hash_b = compute_dataset_content_hash(result_b.accepted_bars)
    fp_b = compute_dataset_fingerprint(
        content_hash=hash_b,
        source_provider="sample",
        source_dataset_id="ds",
        source_revision="rev-1",
        instrument_metadata_version="v1",
        timeframe="5m",
        timezone_interpretation="UTC",
        ingestion_config_version="v1",
        code_version="v1",
    )
    assert fp_a != fp_b
