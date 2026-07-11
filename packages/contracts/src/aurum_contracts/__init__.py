"""aurum_contracts — the authoritative Python binding for Project Aurum's
event contracts (packages/contracts). Canonical schemas live in
../schemas/*.json.

Import events and identifiers from this top-level package only —
`aurum_contracts.events` / `aurum_contracts.identifiers` are
implementation detail and may be reorganised. This `__init__` re-export
is the one documented public import path (Sprint 1 Ticket 3's binding
requirement): application code does `from aurum_contracts import X`,
never a submodule path.
"""

from aurum_contracts.events import (
    AurumEvent,
    CandleClosed,
    DataQualityChanged,
    NoTradeRecorded,
    RunCompleted,
    SystemHalted,
    SystemResumed,
    serialize_event,
)
from aurum_contracts.identifiers import (
    CandleId,
    CorrelationId,
    DataRegionRef,
    FingerprintRef,
    HaltId,
    RecordId,
)
from aurum_contracts.price import Price

__all__ = [
    "AurumEvent",
    "CandleClosed",
    "CandleId",
    "CorrelationId",
    "DataQualityChanged",
    "DataRegionRef",
    "FingerprintRef",
    "HaltId",
    "NoTradeRecorded",
    "Price",
    "RecordId",
    "RunCompleted",
    "SystemHalted",
    "SystemResumed",
    "serialize_event",
]
