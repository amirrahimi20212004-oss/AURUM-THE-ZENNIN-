"""Feature/regime dataset snapshot construction (DOC-04 §6; DOC-15 §5.1;
Milestone 3 task scope item 9) — lives in `intelligence`, not `research`,
because building one requires reading canonical candles via
`marketdata.MarketView`, and docs/03 §4's import matrix does not permit
`research` to import `marketdata` directly (only `common`, `pipeline`,
`intelligence`, `strategies` (framework), `risk`, `registry`). `research`
reads only the resulting immutable manifest (docs/15 §2: "Reads only
snapshot manifests, never live tables") via `research.snapshots`, which
imports this function through the one path the matrix allows
(`research` -> `intelligence`).
"""

from datetime import datetime
from hashlib import sha256
from json import dumps

from aurum_core.marketdata import build_market_view
from aurum_core.registry import ensure_dataset_snapshot_manifest


def create_feature_regime_snapshot(
    *,
    instrument: str,
    timeframe: str,
    start_time: datetime,
    end_time: datetime,
    candle_build_version: str,
    normalisation_version: str,
    feature_vector_schema_version: str,
    holdout_start: datetime | None,
    created_by: str,
) -> str:
    """Build and register an immutable dataset-snapshot manifest
    spanning `[start_time, end_time]` of `instrument`/`timeframe`
    canonical (`verified`-only) candles. `content_hash` is computed from
    the exact set of served candle IDs plus the versions that define
    this snapshot's meaning — same inputs, same hash, every time (DOC-04
    §6: "two runs referencing the same manifest see byte-identical data
    forever"). Idempotent: a second call with identical inputs resolves
    to the same manifest_id via `registry.ensure_dataset_snapshot_manifest`,
    never a duplicate row.
    """
    market_view = build_market_view(evaluation_time=end_time)
    candles = market_view.candles(
        instrument=instrument, timeframe=timeframe, start=start_time
    )
    if len(candles) == 0:
        raise ValueError(
            f"no verified candles for {instrument!r}/{timeframe!r} in "
            f"[{start_time.isoformat()}, {end_time.isoformat()}) — refusing to "
            f"register an empty snapshot"
        )
    payload = {
        "instrument": instrument,
        "timeframe": timeframe,
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat(),
        "candle_build_version": candle_build_version,
        "normalisation_version": normalisation_version,
        "feature_vector_schema_version": feature_vector_schema_version,
        "holdout_start": (
            holdout_start.isoformat() if holdout_start is not None else None
        ),
        "candle_ids": sorted(candle.candle_id for candle in candles),
    }
    content_hash = sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=content_hash,
        row_count=len(candles),
        created_by=created_by,
        start_time=start_time,
        end_time=end_time,
        candle_build_version=candle_build_version,
        normalisation_version=normalisation_version,
        feature_vector_schema_version=feature_vector_schema_version,
        holdout_start=holdout_start,
    )
