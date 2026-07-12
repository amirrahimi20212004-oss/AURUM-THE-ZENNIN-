"""Historical research dataset snapshots, at the provider layer
(Milestone 7 Part F).

Distinct from `intelligence.snapshots.create_feature_regime_snapshot`
(DOC-04 §6): that function snapshots already-`verified`, already-
ingested L2 candles for feature/regime research. This module snapshots
raw provider bars *before* ingestion — the immutable record of exactly
what a provider served, for a given instrument/resolution/range, at the
moment it was fetched. `snapshot_hash` fingerprints the bar identity set
(what candles exist); `raw_payload_hash` separately fingerprints the
vendor's own raw JSON payloads (`HistoricalBar.raw_payload`) — two
different hashes because two runs could have the same candles but a
vendor could have changed its payload shape (e.g. added a field)
between them, which `snapshot_hash` alone would not catch.

**If a provider cannot serve data at all** (every real, non-fixture
provider registered this milestone — B-01 remains open), `build_
provider_snapshot` returns `None` rather than raising or fabricating a
result — the external blocker is reported honestly by the caller, not
papered over here.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from json import dumps

from aurum_core import audit
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.providers.base import (
    RegisteredProvider,
    fetch_historical_bars_safely,
)
from aurum_core.marketdata.providers.quality import detect_gaps


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderSnapshotManifest:
    provider_id: str
    instrument: str
    resolution: str
    start: datetime
    end: datetime
    bar_count: int
    snapshot_hash: str
    raw_payload_hash: str
    observed_precision_scales: tuple[int, ...]
    gap_count: int
    timezone: str
    vendor_metadata_note: str
    created_at: datetime
    created_by: str


def _decimal_scale(value: str) -> int:
    exponent = Decimal(value).as_tuple().exponent
    return -exponent if isinstance(exponent, int) and exponent < 0 else 0


def build_provider_snapshot(
    *,
    provider: RegisteredProvider,
    instrument: str,
    resolution: str,
    start: datetime,
    end: datetime,
    created_by: str,
) -> ProviderSnapshotManifest | None:
    bars_iter = fetch_historical_bars_safely(
        provider, instrument=instrument, resolution=resolution, start=start, end=end
    )
    if bars_iter is None:
        return None
    bars: list[HistoricalBar] = list(bars_iter)
    if not bars:
        return None

    identity_payload = {
        "provider_id": provider.metadata.provider_id,
        "instrument": instrument,
        "resolution": resolution,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "bar_open_times": sorted(b.open_time.isoformat() for b in bars),
    }
    snapshot_hash = sha256(
        dumps(identity_payload, sort_keys=True).encode("utf-8")
    ).hexdigest()

    raw_payload_hash = sha256(
        dumps(
            [b.raw_payload for b in sorted(bars, key=lambda b: b.open_time)],
            sort_keys=True,
            default=str,
        ).encode("utf-8")
    ).hexdigest()

    scales = tuple(sorted({_decimal_scale(b.close) for b in bars}))
    gap_report = detect_gaps(
        provider_id=provider.metadata.provider_id,
        bars=bars,
        resolution=resolution,
        start=start,
        end=end,
    )
    created_at = datetime.now(UTC)
    manifest = ProviderSnapshotManifest(
        provider_id=provider.metadata.provider_id,
        instrument=instrument,
        resolution=resolution,
        start=start,
        end=end,
        bar_count=len(bars),
        snapshot_hash=snapshot_hash,
        raw_payload_hash=raw_payload_hash,
        observed_precision_scales=scales,
        gap_count=len(gap_report.missing_open_times),
        timezone="UTC",
        vendor_metadata_note=provider.metadata.verification_notes,
        created_at=created_at,
        created_by=created_by,
    )
    audit.record_event(
        correlation_id=None,
        event_type="ProviderSnapshotCreated",
        payload={
            "provider_id": manifest.provider_id,
            "instrument": manifest.instrument,
            "resolution": manifest.resolution,
            "start": manifest.start.isoformat(),
            "end": manifest.end.isoformat(),
            "bar_count": manifest.bar_count,
            "snapshot_hash": manifest.snapshot_hash,
            "raw_payload_hash": manifest.raw_payload_hash,
            "observed_precision_scales": list(manifest.observed_precision_scales),
            "gap_count": manifest.gap_count,
            "created_by": manifest.created_by,
        },
    )
    return manifest
