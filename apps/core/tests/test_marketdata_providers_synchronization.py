"""`marketdata.providers.synchronization` tests (Milestone 7). Pure
functions — no database required.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.marketdata.providers.synchronization import (
    measure_clock_alignment,
    synchronize_providers,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def test_within_tolerance_reports_synchronized() -> None:
    alignment = measure_clock_alignment(
        provider_id="p1",
        reference_time=_NOW,
        provider_reported_time=_NOW + timedelta(milliseconds=200),
        tolerance=timedelta(seconds=1),
    )
    assert alignment.within_tolerance
    assert alignment.offset == timedelta(milliseconds=200)


def test_beyond_tolerance_reports_not_synchronized() -> None:
    alignment = measure_clock_alignment(
        provider_id="p1",
        reference_time=_NOW,
        provider_reported_time=_NOW + timedelta(seconds=5),
        tolerance=timedelta(seconds=1),
    )
    assert not alignment.within_tolerance


def test_negative_offset_uses_absolute_value_for_tolerance() -> None:
    alignment = measure_clock_alignment(
        provider_id="p1",
        reference_time=_NOW,
        provider_reported_time=_NOW - timedelta(seconds=5),
        tolerance=timedelta(seconds=1),
    )
    assert not alignment.within_tolerance
    assert alignment.offset == timedelta(seconds=-5)


def test_synchronize_providers_reports_out_of_tolerance_ids() -> None:
    good = measure_clock_alignment(
        provider_id="good",
        reference_time=_NOW,
        provider_reported_time=_NOW,
        tolerance=timedelta(seconds=1),
    )
    bad = measure_clock_alignment(
        provider_id="bad",
        reference_time=_NOW,
        provider_reported_time=_NOW + timedelta(seconds=10),
        tolerance=timedelta(seconds=1),
    )
    sync = synchronize_providers(alignments=[good, bad])
    assert not sync.all_synchronized
    assert sync.providers_out_of_tolerance == ("bad",)
    assert sync.max_absolute_offset == timedelta(seconds=10)


def test_synchronize_providers_all_synchronized_when_all_within_tolerance() -> None:
    good = measure_clock_alignment(
        provider_id="good",
        reference_time=_NOW,
        provider_reported_time=_NOW,
        tolerance=timedelta(seconds=1),
    )
    sync = synchronize_providers(alignments=[good])
    assert sync.all_synchronized
    assert sync.providers_out_of_tolerance == ()
