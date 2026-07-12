"""`marketdata.providers.outages` tests (Milestone 7 Part E). Pure
functions — no database required.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.marketdata.providers.outages import (
    detect_late_bar,
    detect_partial_outage,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def test_detect_partial_outage_reports_no_missing_when_fully_served() -> None:
    outage = detect_partial_outage(
        provider_id="p1",
        expected_instruments=["XAU/USD", "EUR/USD"],
        observed_instruments=["XAU/USD", "EUR/USD"],
    )
    assert not outage.is_partial_outage
    assert outage.missing_instruments == ()


def test_detect_partial_outage_reports_missing_instruments_sorted_and_deduped() -> None:
    outage = detect_partial_outage(
        provider_id="p1",
        expected_instruments=["XAU/USD", "EUR/USD", "XAU/USD"],
        observed_instruments=["EUR/USD"],
    )
    assert outage.is_partial_outage
    assert outage.missing_instruments == ("XAU/USD",)


def test_detect_late_bar_within_grace_period_is_not_late() -> None:
    close_time = _NOW
    late_bar = detect_late_bar(
        provider_id="p1",
        close_time=close_time,
        received_at=close_time + timedelta(seconds=5),
        max_acceptable_delay=timedelta(seconds=10),
    )
    assert not late_bar.is_late
    assert late_bar.delay == timedelta(0)


def test_detect_late_bar_beyond_grace_period_is_late() -> None:
    close_time = _NOW
    late_bar = detect_late_bar(
        provider_id="p1",
        close_time=close_time,
        received_at=close_time + timedelta(seconds=30),
        max_acceptable_delay=timedelta(seconds=10),
    )
    assert late_bar.is_late
    assert late_bar.delay == timedelta(seconds=20)


def test_detect_late_bar_rejects_naive_datetimes() -> None:
    import pytest

    with pytest.raises(ValueError):
        detect_late_bar(
            provider_id="p1",
            close_time=datetime(2026, 1, 5, 12, 0),  # naive
            received_at=_NOW,
            max_acceptable_delay=timedelta(seconds=10),
        )
