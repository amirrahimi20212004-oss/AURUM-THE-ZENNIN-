"""An in-memory `HistoricalMarketDataAdapter` for tests that need to
inject controlled/malformed/conflicting bars — not importable from
production code (same convention as `fixture_candles.py`, docs/02 P-11).
`FixtureFileAdapter` itself is exercised directly by adapter-contract
tests; this fake exists only for ingestion/normalisation/integrity edge
cases the checked-in CSV fixture can't easily express (malformed rows,
natural-key conflicts, precision drift, gaps).
"""

from collections.abc import Iterator
from datetime import datetime, timedelta

from aurum_core.marketdata.adapters.base import AdapterCapabilities, HistoricalBar


def generate_1m_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    """One synthetic, valid 1m bar per minute in `[start, end)` — for
    tests that need a distinct, isolated instrument name (so they can't
    collide with other tests' data on the same natural keys) without a
    matching `FixtureFileAdapter` CSV file. Flat, deterministic OHLC
    (open=close=1900.00, high=1900.01, low=1899.99) — content doesn't
    matter for these tests, only that valid candles exist and build."""
    bars = []
    current = start
    while current < end:
        bars.append(
            HistoricalBar(
                vendor="fake-test-vendor",
                instrument=instrument,
                resolution="1m",
                open_time=current,
                open="1900.00",
                high="1900.01",
                low="1899.99",
                close="1900.00",
                volume="100",
                raw_payload={
                    "open": "1900.00",
                    "high": "1900.01",
                    "low": "1899.99",
                    "close": "1900.00",
                    "volume": "100",
                },
            )
        )
        current += timedelta(minutes=1)
    return bars


def generate_1h_bars_with_closures(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    """One synthetic 1h bar per hour in `[start, end)`, **skipping
    weekends and a one-hour daily maintenance pause** — the shape a real
    CME-family instrument actually has (DOC-16 §1/§4, DOC-07 §3a).

    This exists because `generate_1m_bars` above is *continuous*: it
    emits a bar every minute including weekends, so for fixture
    instruments a span of N hours contains exactly N hourly candles.
    That equivalence is false for every real instrument, and it is
    precisely why a count-vs-clock-time defect in the feature engine's
    warm-up window went undetected for three milestones — every
    `ema_close_1h = OK` value ever produced came from continuous
    synthetic fixtures. Any test asserting warm-up behaviour must use a
    generator that models closure, or it proves nothing about real data.

    Closure model, deliberately simple and mechanical (no calendar
    source is claimed): Saturday/Sunday omitted entirely, plus the
    21:00-22:00 UTC hour omitted on weekdays. Content is flat and
    deterministic for the same reason `generate_1m_bars` is — only the
    *presence and spacing* of candles matters here.
    """
    bars = []
    current = start.replace(minute=0, second=0, microsecond=0)
    while current < end:
        is_weekend = current.weekday() >= 5
        is_daily_pause = current.hour == 21
        if not is_weekend and not is_daily_pause:
            bars.append(
                HistoricalBar(
                    vendor="fake-test-vendor",
                    instrument=instrument,
                    resolution="1h",
                    open_time=current,
                    open="1900.00",
                    high="1900.01",
                    low="1899.99",
                    close="1900.00",
                    volume="100",
                    raw_payload={
                        "open": "1900.00",
                        "high": "1900.01",
                        "low": "1899.99",
                        "close": "1900.00",
                        "volume": "100",
                    },
                )
            )
        current += timedelta(hours=1)
    return bars


class FakeAdapter:
    def __init__(self, bars: list[HistoricalBar], *, is_synthetic: bool = True) -> None:
        self._bars = bars
        self._is_synthetic = is_synthetic

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id="fake-test-vendor",
            adapter_version="0.0.0-test",
            supports_ticks=False,
            supports_historical_bars=True,
            supported_resolutions=("1m", "5m", "15m", "1h", "4h"),
            symbol_format_example="XAU/USD",
            is_synthetic=self._is_synthetic,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        for bar in self._bars:
            try:
                in_range = start <= bar.open_time < end
            except TypeError:
                # A deliberately malformed (e.g. naive) open_time can't be
                # compared to aware start/end — let it through so
                # ingestion's own validation is what rejects it, rather
                # than this test helper silently filtering it out first.
                in_range = True
            if in_range:
                yield bar
