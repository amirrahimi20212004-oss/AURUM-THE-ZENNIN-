"""Tests for `dataset_resampling` (Milestone 23, deliverable 6). Pure
unit tests — no database required."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from aurum_contracts import FingerprintRef, Price

from aurum_core.marketdata.dataset_contract import ImportedBar, PriceQuad
from aurum_core.marketdata.dataset_resampling import resample_bars

_FP = FingerprintRef("fp-test-1")


def _quad(o: str, h: str, lo: str, c: str) -> PriceQuad:
    return PriceQuad(
        open=Price.from_str(o),
        high=Price.from_str(h),
        low=Price.from_str(lo),
        close=Price.from_str(c),
    )


def _bar(minute: int, o: str, h: str, lo: str, c: str, volume: int = 10) -> ImportedBar:
    ts = datetime(2024, 1, 2, 12, minute, tzinfo=UTC)
    return ImportedBar(
        canonical_instrument="XAU/USD",
        provider_instrument="XAUUSD",
        asset_class="metal",
        timeframe="5m",
        event_timestamp=ts,
        source_timestamp_text=ts.isoformat(),
        source_timezone_label="UTC",
        mid=_quad(o, h, lo, c),
        bid=None,
        ask=None,
        volume_type="tick_volume",
        volume_value=volume,
        source_provider="sample",
        source_dataset_id="ds-1",
        source_revision="rev-1",
        ingestion_timestamp=ts,
        quality_status="ok",
        quality_flags=(),
    )


def test_complete_window_resamples_5m_to_15m() -> None:
    bars = (
        _bar(0, "1900.00", "1901.00", "1899.50", "1900.50"),
        _bar(5, "1900.50", "1902.00", "1900.00", "1901.50"),
        _bar(10, "1901.50", "1901.80", "1899.00", "1900.00"),
    )
    resampled, summary = resample_bars(
        bars,
        source_timeframe="5m",
        target_timeframe="15m",
        source_dataset_fingerprint=_FP,
    )
    assert summary.windows_considered == 1
    assert summary.bars_built == 1
    assert summary.windows_incomplete == 0
    (result,) = resampled
    assert result.bar.mid.open.as_decimal_string() == "1900.00"
    assert result.bar.mid.close.as_decimal_string() == "1900.00"
    assert result.bar.mid.high.as_decimal_string() == "1902.00"
    assert result.bar.mid.low.as_decimal_string() == "1899.00"
    assert result.bar.volume_value == 30
    assert result.source_bar_count == 3
    assert result.source_dataset_fingerprint == _FP


def test_incomplete_window_is_skipped_not_fabricated() -> None:
    bars = (
        _bar(0, "1900.00", "1901.00", "1899.50", "1900.50"),
        _bar(5, "1900.50", "1902.00", "1900.00", "1901.50"),
        # missing the 12:10 bar — window incomplete
    )
    resampled, summary = resample_bars(
        bars,
        source_timeframe="5m",
        target_timeframe="15m",
        source_dataset_fingerprint=_FP,
    )
    assert resampled == ()
    assert summary.windows_incomplete == 1
    assert summary.bars_built == 0


def test_provenance_links_to_source_fingerprint() -> None:
    bars = tuple(
        _bar(5 * i, "1900.00", "1901.00", "1899.00", "1900.50") for i in range(3)
    )
    resampled, _summary = resample_bars(
        bars,
        source_timeframe="5m",
        target_timeframe="15m",
        source_dataset_fingerprint=FingerprintRef("specific-fp-value"),
    )
    assert all(r.source_dataset_fingerprint == "specific-fp-value" for r in resampled)


def test_volume_aggregation_falls_back_to_unknown_on_mixed_types() -> None:
    mixed = (
        _bar(0, "1900.00", "1901.00", "1899.00", "1900.50"),
        replace(
            _bar(5, "1900.00", "1901.00", "1899.00", "1900.50"),
            volume_type="real_volume",
        ),
        _bar(10, "1900.00", "1901.00", "1899.00", "1900.50"),
    )
    resampled, _summary = resample_bars(
        mixed,
        source_timeframe="5m",
        target_timeframe="15m",
        source_dataset_fingerprint=_FP,
    )
    (result,) = resampled
    assert result.bar.volume_type == "unknown"
    assert result.bar.volume_value is None


def test_target_must_be_strictly_coarser() -> None:
    bars = (_bar(0, "1900.00", "1901.00", "1899.00", "1900.50"),)
    with pytest.raises(ValueError, match="strictly coarser"):
        resample_bars(
            bars,
            source_timeframe="5m",
            target_timeframe="5m",
            source_dataset_fingerprint=_FP,
        )


def test_mixed_source_identity_rejected() -> None:
    bar_a = _bar(0, "1900.00", "1901.00", "1899.00", "1900.50")
    bar_b = replace(bar_a, source_revision="rev-2")
    with pytest.raises(ValueError, match="more than one source dataset identity"):
        resample_bars(
            (bar_a, bar_b),
            source_timeframe="5m",
            target_timeframe="15m",
            source_dataset_fingerprint=_FP,
        )


def test_full_day_5m_cascades_to_daily() -> None:
    """288 5m bars spanning one full UTC day resample directly to exactly
    one 1d bar under this milestone's disclosed UTC-midnight convention."""
    # Build 288 bars across 24 hours using minute offsets beyond _bar's
    # single-hour signature by constructing timestamps directly.
    built = []
    for i in range(288):
        total_minutes = 5 * i
        hour, minute = divmod(total_minutes, 60)
        ts = datetime(2024, 1, 2, hour, minute, tzinfo=UTC)
        built.append(
            ImportedBar(
                canonical_instrument="XAU/USD",
                provider_instrument="XAUUSD",
                asset_class="metal",
                timeframe="5m",
                event_timestamp=ts,
                source_timestamp_text=ts.isoformat(),
                source_timezone_label="UTC",
                mid=_quad("1900.00", "1901.00", "1899.00", "1900.50"),
                bid=None,
                ask=None,
                volume_type="tick_volume",
                volume_value=1,
                source_provider="sample",
                source_dataset_id="ds-1",
                source_revision="rev-1",
                ingestion_timestamp=ts,
                quality_status="ok",
                quality_flags=(),
            )
        )
    resampled, summary = resample_bars(
        tuple(built),
        source_timeframe="5m",
        target_timeframe="1d",
        source_dataset_fingerprint=_FP,
    )
    assert summary.bars_built == 1
    assert len(resampled) == 1
    assert resampled[0].source_bar_count == 288
    assert resampled[0].bar.event_timestamp == datetime(2024, 1, 2, 0, 0, tzinfo=UTC)
