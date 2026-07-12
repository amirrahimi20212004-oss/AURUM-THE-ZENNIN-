"""`marketdata.providers.quality` tests (Milestone 7 Part C). Pure
functions over already-fetched bars/health — no database, no adapter,
no live vendor required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.providers.health import evaluate_heartbeat
from aurum_core.marketdata.providers.quality import (
    ProviderGapDetection,
    QuotedBar,
    compute_confidence,
    detect_drift,
    detect_gaps,
    validate_precision,
)

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)


def _bar(*, index: int, close: str = "1900", vendor: str = "vendor-a") -> HistoricalBar:
    return HistoricalBar(
        vendor=vendor,
        instrument="XAU/USD",
        resolution="5m",
        open_time=_START + _STEP * index,
        open=close,
        high=close,
        low=close,
        close=close,
        volume=None,
        raw_payload={},
    )


def _quoted(
    *, index: int, close: str = "1900", bid: str | None = None, ask: str | None = None
) -> QuotedBar:
    return QuotedBar(bar=_bar(index=index, close=close), bid=bid, ask=ask)


def _connected_health(provider_id: str = "p1") -> object:
    return evaluate_heartbeat(
        provider_id=provider_id,
        last_success_at=_START,
        now=_START,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )


def test_validate_precision_clean_when_sources_agree() -> None:
    bars_a = [_bar(index=0), _bar(index=1)]
    bars_b = [_bar(index=0, vendor="vendor-b"), _bar(index=1, vendor="vendor-b")]
    result = validate_precision(
        provider_a="vendor-a", bars_a=bars_a, provider_b="vendor-b", bars_b=bars_b
    )
    assert result.clean
    assert result.precision_mismatches == ()


def test_validate_precision_reports_precision_mismatch() -> None:
    bar_a = HistoricalBar(
        vendor="vendor-a",
        instrument="XAU/USD",
        resolution="5m",
        open_time=_START,
        open="1900",
        high="1900",
        low="1900",
        close="1900",
        volume=None,
        raw_payload={},
    )
    bar_b = HistoricalBar(
        vendor="vendor-b",
        instrument="XAU/USD",
        resolution="5m",
        open_time=_START,
        open="1900",
        high="1900",
        low="1900",
        close="1900.00",  # same value, different decimal representation
        volume=None,
        raw_payload={},
    )
    result = validate_precision(
        provider_a="vendor-a", bars_a=[bar_a], provider_b="vendor-b", bars_b=[bar_b]
    )
    assert not result.clean
    assert len(result.precision_mismatches) == 1


def test_detect_gaps_clean_when_every_interval_present() -> None:
    bars = [_bar(index=0), _bar(index=1), _bar(index=2)]
    result = detect_gaps(
        provider_id="p1",
        bars=bars,
        resolution="5m",
        start=_START,
        end=_START + _STEP * 3,
    )
    assert result.clean
    assert result.expected_count == 3
    assert result.present_count == 3


def test_detect_gaps_reports_missing_intervals() -> None:
    bars = [_bar(index=0), _bar(index=2)]  # index 1 missing
    result = detect_gaps(
        provider_id="p1",
        bars=bars,
        resolution="5m",
        start=_START,
        end=_START + _STEP * 3,
    )
    assert not result.clean
    assert result.missing_open_times == (_START + _STEP,)


def test_detect_drift_clean_when_bars_match_exactly() -> None:
    bars_a = [_quoted(index=0), _quoted(index=1)]
    bars_b = [_quoted(index=0), _quoted(index=1)]
    result = detect_drift(provider_a="a", bars_a=bars_a, provider_b="b", bars_b=bars_b)
    assert result.clean


def test_detect_drift_reports_price_divergence_beyond_tolerance() -> None:
    bars_a = [_quoted(index=0, close="1900")]
    bars_b = [_quoted(index=0, close="1901")]
    result = detect_drift(
        provider_a="a",
        bars_a=bars_a,
        provider_b="b",
        bars_b=bars_b,
        price_divergence_tolerance=Decimal("0.5"),
    )
    assert any(f.kind == "price_divergence" for f in result.findings)


def test_detect_drift_tolerates_price_divergence_within_tolerance() -> None:
    bars_a = [_quoted(index=0, close="1900")]
    bars_b = [_quoted(index=0, close="1900.10")]
    result = detect_drift(
        provider_a="a",
        bars_a=bars_a,
        provider_b="b",
        bars_b=bars_b,
        price_divergence_tolerance=Decimal("0.5"),
    )
    assert result.clean


def test_detect_drift_reports_timestamp_drift_within_tolerance_window() -> None:
    bar_a = QuotedBar(bar=_bar(index=0, close="1900"))
    bar_b = QuotedBar(
        bar=HistoricalBar(
            vendor="b",
            instrument="XAU/USD",
            resolution="5m",
            open_time=_START + timedelta(seconds=30),
            open="1900",
            high="1900",
            low="1900",
            close="1900",
            volume=None,
            raw_payload={},
        )
    )
    result = detect_drift(
        provider_a="a",
        bars_a=[bar_a],
        provider_b="b",
        bars_b=[bar_b],
        timestamp_drift_tolerance=timedelta(minutes=1),
    )
    assert any(f.kind == "timestamp_drift" for f in result.findings)


def test_detect_drift_reports_bid_ask_inversion() -> None:
    bars_a = [_quoted(index=0, bid="1901", ask="1900")]  # inverted
    result = detect_drift(provider_a="a", bars_a=bars_a, provider_b="b", bars_b=bars_a)
    assert any(f.kind == "bid_ask_inversion" for f in result.findings)


def test_detect_drift_reports_weekend_closure_mismatch() -> None:
    saturday_noon = datetime(2026, 1, 3, 12, 0, tzinfo=UTC)  # a Saturday
    weekend_bar = QuotedBar(
        bar=HistoricalBar(
            vendor="a",
            instrument="XAU/USD",
            resolution="5m",
            open_time=saturday_noon,
            open="1900",
            high="1900",
            low="1900",
            close="1900",
            volume=None,
            raw_payload={},
        )
    )
    result = detect_drift(
        provider_a="a", bars_a=[weekend_bar], provider_b="b", bars_b=[]
    )
    assert any(f.kind == "weekend_mismatch" for f in result.findings)


def test_detect_drift_reports_holiday_mismatch_only_for_declared_window() -> None:
    holiday_start = _START
    holiday_end = _START + timedelta(days=1)
    bar = _quoted(index=0)
    result = detect_drift(
        provider_a="a",
        bars_a=[bar],
        provider_b="b",
        bars_b=[],
        holiday_windows=[(holiday_start, holiday_end)],
    )
    assert any(f.kind == "holiday_mismatch" for f in result.findings)


def test_compute_confidence_high_when_everything_clean() -> None:
    health = _connected_health()
    gaps = ProviderGapDetection(
        provider_id="p1", expected_count=1, present_count=1, missing_open_times=()
    )
    confidence = compute_confidence(
        provider_id="p1",
        health=health,  # type: ignore[arg-type]
        precision_clean=True,
        gap_detection=gaps,
        drift_findings=0,
    )
    assert confidence.label == "high"


def test_compute_confidence_low_when_not_connected() -> None:
    disconnected = evaluate_heartbeat(
        provider_id="p1",
        last_success_at=_START - timedelta(hours=1),
        now=_START,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    confidence = compute_confidence(provider_id="p1", health=disconnected)
    assert confidence.label == "low"


def test_compute_confidence_unknown_when_no_heartbeat() -> None:
    unknown = evaluate_heartbeat(
        provider_id="p1",
        last_success_at=None,
        now=_START,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    confidence = compute_confidence(provider_id="p1", health=unknown)
    assert confidence.label == "unknown"


def test_compute_confidence_medium_when_checks_not_all_run() -> None:
    health = _connected_health()
    confidence = compute_confidence(provider_id="p1", health=health)  # type: ignore[arg-type]
    assert confidence.label == "medium"
