"""Fixture-only candle data (Sprint 1 Milestone 1).

Not real market data (docs/02 P-11: synthetic data must never be
presented as real, and is tagged so it can never enter a `verified`
dataset). Small, hand-picked, deterministic values used only to drive
the walking-skeleton pipeline through the coordinator in tests — no
production code imports this module (test_support_is_not_importable_
from_production, tests/test_package_imports.py's own module list never
includes anything under `tests.support`).
"""

import dataclasses
import hashlib
import json
from datetime import UTC, datetime

from aurum_contracts import CandleClosed, CandleId, Price


@dataclasses.dataclass(frozen=True, slots=True)
class FixtureCandle:
    candle_id: str
    timeframe: str
    open: str
    high: str
    low: str
    close: str
    close_time: datetime


FIXTURE_CANDLES: tuple[FixtureCandle, ...] = (
    FixtureCandle(
        candle_id="fixture-XAUUSD-5m-0001",
        timeframe="5m",
        open="1900.00",
        high="1905.00",
        low="1899.00",
        close="1903.50",
        close_time=datetime(2026, 7, 10, 12, 5, tzinfo=UTC),
    ),
    FixtureCandle(
        candle_id="fixture-XAUUSD-5m-0002",
        timeframe="5m",
        open="1903.50",
        high="1904.00",
        low="1901.00",
        close="1902.25",
        close_time=datetime(2026, 7, 10, 12, 10, tzinfo=UTC),
    ),
)


def to_candle_closed_event(fixture: FixtureCandle) -> CandleClosed:
    """Build a real `CandleClosed` contract event from fixture data. Pure
    data mapping — no decision logic of any kind lives here."""
    return CandleClosed(
        candle_id=CandleId(fixture.candle_id),
        timeframe=fixture.timeframe,  # type: ignore[arg-type]
        open=Price.from_str(fixture.open),
        high=Price.from_str(fixture.high),
        low=Price.from_str(fixture.low),
        close=Price.from_str(fixture.close),
        close_time=fixture.close_time,
    )


def fixture_dataset_content_hash() -> str:
    """Deterministic content hash of the whole fixture set (docs/04 §6:
    a snapshot manifest carries "content hashes"). Same fixtures, same
    hash, every time — this is what lets the registry's snapshot-manifest
    seeding be idempotent across repeated test runs."""
    canonical = json.dumps(
        [dataclasses.asdict(candle) for candle in FIXTURE_CANDLES],
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
