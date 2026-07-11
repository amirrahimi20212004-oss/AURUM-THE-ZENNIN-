"""`marketdata.reconciliation` tests (Milestone 6 Part A item 3): pure
comparisons between two independently-sourced `HistoricalBar`
sequences — no database, no adapter, no live vendor required.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.marketdata import HistoricalBar, reconcile

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)


def _bar(
    *,
    index: int,
    open_: str,
    high: str,
    low: str,
    close: str,
    vendor: str = "vendor-a",
) -> HistoricalBar:
    return HistoricalBar(
        vendor=vendor,
        instrument="XAU/USD",
        resolution="5m",
        open_time=_START + _STEP * index,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=None,
        raw_payload={},
    )


def test_reconcile_reports_clean_when_sources_agree_exactly() -> None:
    primary = [
        _bar(index=0, open_="1900", high="1902", low="1899", close="1901"),
        _bar(index=1, open_="1901", high="1903", low="1900", close="1902"),
    ]
    secondary = [
        _bar(
            index=0,
            open_="1900",
            high="1902",
            low="1899",
            close="1901",
            vendor="vendor-b",
        ),
        _bar(
            index=1,
            open_="1901",
            high="1903",
            low="1900",
            close="1902",
            vendor="vendor-b",
        ),
    ]
    report = reconcile(
        instrument="XAU/USD",
        resolution="5m",
        primary=primary,
        primary_vendor="vendor-a",
        secondary=secondary,
        secondary_vendor="vendor-b",
    )
    assert report.clean
    assert report.primary_bar_count == 2
    assert report.secondary_bar_count == 2
    assert report.discrepancies == ()


def test_reconcile_detects_duplicate_timestamp_within_a_source() -> None:
    primary = [
        _bar(index=0, open_="1900", high="1902", low="1899", close="1901"),
        _bar(index=0, open_="1900", high="1905", low="1899", close="1904"),
    ]
    report = reconcile(
        instrument="XAU/USD",
        resolution="5m",
        primary=primary,
        primary_vendor="vendor-a",
        secondary=[],
        secondary_vendor="vendor-b",
    )
    duplicate_kinds = [d.kind for d in report.discrepancies]
    assert "duplicate_timestamp" in duplicate_kinds
    assert not report.clean


def test_reconcile_detects_price_mismatch() -> None:
    primary = [_bar(index=0, open_="1900", high="1902", low="1899", close="1901")]
    secondary = [
        _bar(
            index=0,
            open_="1900",
            high="1902",
            low="1899",
            close="1903",  # genuine price disagreement
            vendor="vendor-b",
        )
    ]
    report = reconcile(
        instrument="XAU/USD",
        resolution="5m",
        primary=primary,
        primary_vendor="vendor-a",
        secondary=secondary,
        secondary_vendor="vendor-b",
    )
    assert len(report.discrepancies) == 1
    assert report.discrepancies[0].kind == "price_mismatch"
    assert "close" in report.discrepancies[0].detail


def test_reconcile_detects_precision_mismatch_not_price_mismatch() -> None:
    primary = [_bar(index=0, open_="1900", high="1902", low="1899", close="1901")]
    secondary = [
        _bar(
            index=0,
            open_="1900",
            high="1902",
            low="1899",
            close="1901.00",  # same value, different decimal representation
            vendor="vendor-b",
        )
    ]
    report = reconcile(
        instrument="XAU/USD",
        resolution="5m",
        primary=primary,
        primary_vendor="vendor-a",
        secondary=secondary,
        secondary_vendor="vendor-b",
    )
    assert len(report.discrepancies) == 1
    assert report.discrepancies[0].kind == "precision_mismatch"


def test_reconcile_detects_missing_bars_in_either_direction() -> None:
    primary = [
        _bar(index=0, open_="1900", high="1902", low="1899", close="1901"),
        _bar(index=1, open_="1901", high="1903", low="1900", close="1902"),
    ]
    secondary = [
        _bar(
            index=1,
            open_="1901",
            high="1903",
            low="1900",
            close="1902",
            vendor="vendor-b",
        ),
        _bar(
            index=2,
            open_="1902",
            high="1904",
            low="1901",
            close="1903",
            vendor="vendor-b",
        ),
    ]
    report = reconcile(
        instrument="XAU/USD",
        resolution="5m",
        primary=primary,
        primary_vendor="vendor-a",
        secondary=secondary,
        secondary_vendor="vendor-b",
    )
    kinds = {d.kind for d in report.discrepancies}
    assert "missing_in_secondary" in kinds  # index 0, only in primary
    assert "missing_in_primary" in kinds  # index 2, only in secondary
    assert not report.clean


def test_reconcile_never_mutates_or_merges_inputs() -> None:
    primary = [_bar(index=0, open_="1900", high="1902", low="1899", close="1901")]
    secondary = [
        _bar(
            index=0,
            open_="1900",
            high="1902",
            low="1899",
            close="1905",
            vendor="vendor-b",
        )
    ]
    primary_snapshot = tuple(primary)
    secondary_snapshot = tuple(secondary)
    reconcile(
        instrument="XAU/USD",
        resolution="5m",
        primary=primary,
        primary_vendor="vendor-a",
        secondary=secondary,
        secondary_vendor="vendor-b",
    )
    # `reconcile` only ever reports — it must never write back into
    # either input sequence in an attempt to "resolve" the conflict.
    assert tuple(primary) == primary_snapshot
    assert tuple(secondary) == secondary_snapshot
