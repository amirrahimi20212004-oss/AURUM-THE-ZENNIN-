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

from aurum_contracts.decimal_value import FEATURE_DECIMAL_CONTEXT, DecimalValue
from aurum_contracts.events import (
    AurumEvent,
    CandleClosed,
    DataQualityChanged,
    DatasetCertificationCompleted,
    DatasetImported,
    DatasetRejected,
    DatasetSuperseded,
    NoTradeRecorded,
    RegimeUpdated,
    RunCompleted,
    SystemHalted,
    SystemResumed,
    serialize_event,
)
from aurum_contracts.feature_vector import (
    FeatureStatus,
    FeatureValue,
    FeatureValueEntry,
    FeatureVector,
    serialize_feature_vector,
)
from aurum_contracts.identifiers import (
    CandleId,
    ClassificationRef,
    CorrelationId,
    DataRegionRef,
    DatasetId,
    FeatureId,
    FeatureVectorRef,
    FingerprintRef,
    HaltId,
    ParameterId,
    RecordId,
)
from aurum_contracts.price import Price
from aurum_contracts.regime import (
    TIER_B_REGIMES,
    RegimeId,
    RegimeRecord,
    serialize_regime_record,
)

__all__ = [
    "FEATURE_DECIMAL_CONTEXT",
    "TIER_B_REGIMES",
    "AurumEvent",
    "CandleClosed",
    "CandleId",
    "ClassificationRef",
    "CorrelationId",
    "DataQualityChanged",
    "DataRegionRef",
    "DatasetCertificationCompleted",
    "DatasetId",
    "DatasetImported",
    "DatasetRejected",
    "DatasetSuperseded",
    "DecimalValue",
    "FeatureId",
    "FeatureStatus",
    "FeatureValue",
    "FeatureValueEntry",
    "FeatureVector",
    "FeatureVectorRef",
    "FingerprintRef",
    "HaltId",
    "NoTradeRecorded",
    "ParameterId",
    "Price",
    "RecordId",
    "RegimeId",
    "RegimeRecord",
    "RegimeUpdated",
    "RunCompleted",
    "SystemHalted",
    "SystemResumed",
    "serialize_event",
    "serialize_feature_vector",
    "serialize_regime_record",
]
