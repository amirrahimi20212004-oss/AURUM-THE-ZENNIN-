"""Proves aurum_core can consume the authoritative event-contracts binding
through its one documented public path (Sprint 1 Ticket 3).

No business logic uses these events yet (pipeline/event bus are later
tickets) — this only proves the import path is real and working now,
not merely theoretically possible.
"""

from datetime import UTC, datetime

from aurum_contracts import (
    CandleClosed,
    CandleId,
    Price,
    RunCompleted,
    serialize_event,
)
from aurum_contracts import CorrelationId as ContractsCorrelationId
from aurum_contracts import FingerprintRef as ContractsFingerprintRef


def test_aurum_core_can_import_and_construct_a_contract_event() -> None:
    event = CandleClosed(
        candle_id=CandleId("XAUUSD-5m-20260710T1205Z"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1905.00"),
        low=Price.from_str("1899.00"),
        close=Price.from_str("1903.50"),
        close_time=datetime(2026, 7, 10, 12, 5, tzinfo=UTC),
    )
    assert event.event_type == "CandleClosed"
    assert event.close.as_decimal_string() == "1903.50"


def test_aurum_core_can_serialise_a_contract_event() -> None:
    event = RunCompleted(
        correlation_id=ContractsCorrelationId("run-1"),
        evaluation_time=datetime(2026, 7, 10, 12, 5, tzinfo=UTC),
        outcome="no_trade",
        fingerprint_ref=ContractsFingerprintRef("fp-1"),
    )
    payload = serialize_event(event)
    assert '"outcome": "no_trade"' in payload
