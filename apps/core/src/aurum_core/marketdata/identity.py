"""Deterministic identity construction (ADR-0009): `candle_id`,
`DataRegionRef`, and the L0 natural-key payload hash. Pure functions,
no I/O, no randomness — every call with the same inputs returns the same
string (docs/02 P-01).
"""

import hashlib
import json
from datetime import datetime
from typing import Any

from aurum_contracts import CandleId, DataRegionRef


def compute_payload_hash(raw_payload: dict[str, Any]) -> str:
    """Deterministic content hash of a vendor's raw payload — used to
    distinguish a true duplicate redelivery (identical hash, silently
    idempotent) from a conflicting redelivery (same natural key,
    different hash, rejected — docs/04 §3)."""
    canonical = json.dumps(raw_payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_candle_id(
    *, instrument: str, timeframe: str, close_time: datetime, candle_build_version: str
) -> CandleId:
    """ADR-0009: `{instrument}|{timeframe}|{close_time.isoformat()}|
    {candle_build_version}`. Includes the build version so a rebuild
    (docs/04 §8) always produces a *new* id — an existing reproducibility
    fingerprint's `source_candle_ids` therefore always resolves to
    exactly the row it originally saw, never a silently-changed one."""
    return CandleId(
        f"{instrument}|{timeframe}|{close_time.isoformat()}|{candle_build_version}"
    )


def compute_data_region_ref(
    *,
    instrument: str,
    layer: str,
    timeframe_or_resolution: str,
    region_start: datetime,
    region_end: datetime,
) -> DataRegionRef:
    """ADR-0009: `{instrument}|{layer}|{timeframe_or_resolution}|
    {region_start.isoformat()}/{region_end.isoformat()}`. Carried on
    `DataQualityChanged` and `data_quality_states.data_region` for
    human/audit legibility — the queryable columns are `region_start`/
    `region_end`, never a re-parse of this string."""
    return DataRegionRef(
        f"{instrument}|{layer}|{timeframe_or_resolution}|"
        f"{region_start.isoformat()}/{region_end.isoformat()}"
    )
