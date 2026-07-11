"""T-UNIT for the two integrity checks that need no DB access — kept in
their own file (not `test_marketdata_integrity.py`) so they still run
without Postgres, unlike the DB-backed scan checks."""

from datetime import UTC, datetime, timedelta, timezone

from aurum_core.marketdata.integrity import (
    check_unsupported_timeframe,
    validate_utc_timestamp,
)


def test_check_unsupported_timeframe_accepts_supported() -> None:
    for timeframe in ("1m", "5m", "15m", "1h", "4h"):
        assert check_unsupported_timeframe(timeframe).passed is True


def test_check_unsupported_timeframe_rejects_daily() -> None:
    """ "D" is a valid `CandleClosed.timeframe` value (contract, unchanged)
    but not a Milestone 2 *supported* build target — docs/04 §5 daily-
    boundary-convention blocker."""
    finding = check_unsupported_timeframe("D")
    assert finding.passed is False


def test_check_unsupported_timeframe_rejects_garbage() -> None:
    finding = check_unsupported_timeframe("3m")
    assert finding.passed is False
    assert "3m" in finding.reasons[0]


def test_validate_utc_timestamp_accepts_aware_utc() -> None:
    finding = validate_utc_timestamp(datetime(2026, 7, 10, 12, 0, tzinfo=UTC))
    assert finding.passed is True


def test_validate_utc_timestamp_rejects_naive() -> None:
    finding = validate_utc_timestamp(datetime(2026, 7, 10, 12, 0))
    assert finding.passed is False
    assert "timezone-aware" in finding.reasons[0]


def test_validate_utc_timestamp_rejects_non_utc_offset() -> None:
    non_utc = datetime(2026, 7, 10, 12, 0, tzinfo=timezone(timedelta(hours=1)))
    finding = validate_utc_timestamp(non_utc)
    assert finding.passed is False
    assert "UTC" in finding.reasons[0]
