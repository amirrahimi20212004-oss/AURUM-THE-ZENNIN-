"""Provider-neutral historical dataset import contract (Milestone 23,
deliverable 1).

`ImportedBar` is the one shape every format-specific reader in
`dataset_import` (CSV today — Parquet is explicitly out of scope this
milestone; this project's dependency policy, `apps/core/pyproject.toml`,
does not include a Parquet library, and adding one unilaterally would be
exactly the kind of unrequested dependency this milestone's operating
rules prohibit) must produce before a bar is considered "imported".
Downstream code (`dataset_certification`, `dataset_resampling`) depends
on this shape only, never a source-file-specific structure — the same
"the adapter is the only thing aware of vendor specifics" discipline
`marketdata.adapters.base.HistoricalMarketDataAdapter` already applies to
the live/replay ingestion path (docs/04 §2), applied here to historical,
file-based import instead.

Every price leg reuses `aurum_contracts.Price` (mantissa+scale,
ADR-0003) — never a float, at any stage.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, get_args

from aurum_contracts import Price

from aurum_core.common.time import require_utc

AssetClass = Literal["forex", "metal", "index"]
"""Version-1 scope only (Milestone 23 brief): Forex, Metals, Indices.
Stocks/options/futures/crypto have no value here — adding one without an
accompanying instrument-registry entry and vendor confirmation would be
exactly the kind of premature asset-class support this milestone
forbids."""

_ASSET_CLASS_VALUES = frozenset(get_args(AssetClass))

VolumeType = Literal["tick_volume", "real_volume", "unknown"]
"""Never defaulted to `"real_volume"`: a source that does not explicitly
document its volume semantics is `"unknown"`, not silently assumed to be
real traded volume (Milestone 23 brief, deliverable 1: "Do not silently
treat tick volume as real traded volume")."""

_VOLUME_TYPE_VALUES = frozenset(get_args(VolumeType))

SourceOrigin = Literal["real_market", "sample", "synthetic"]
"""Orthogonal to certification status (`dataset_certification.
CertificationStatus`): a dataset can be perfectly clean (`CERTIFIED`) and
still be `"sample"` or `"synthetic"` — cleanliness says nothing about
provenance. `dataset_certification.assert_dataset_promotable_for_research`
is the one place this distinction becomes a hard gate: only
`"real_market"` datasets may ever be promoted as research evidence
(Milestone 23 brief, deliverable 11)."""

_SOURCE_ORIGIN_VALUES = frozenset(get_args(SourceOrigin))

DATASET_TIMEFRAME_SECONDS: dict[str, int] = {
    "5m": 300,
    "15m": 900,
    "1h": 3600,
    "1d": 86400,
}
"""Timeframes this milestone's historical import/certification/resampling
code understands, independent of `marketdata.adapters.base.
SUPPORTED_TIMEFRAMES` (the live/vendor-adapter pipeline's constant, which
deliberately excludes daily pending the unresolved boundary convention —
docs/04 §5, B-01/B-09). "1d" here uses a separate, explicitly disclosed,
*provisional* UTC-midnight boundary convention scoped only to this
milestone's historical-dataset code — it is not a claim that B-01/B-09
are resolved, and it must not be read back onto the live pipeline (see
docs/39, the unresolved-blockers register, for the full disclosure)."""

BarQualityStatus = Literal["ok", "flagged"]
"""Per-bar annotation, distinct from the dataset-level certification
status computed over a whole dataset (`dataset_certification.
DatasetCertificationReport`). A bar that fails a *structural* check
(unparseable price, invalid OHLC, ambiguous/unparseable timestamp) is
never turned into an `ImportedBar` at all — it is recorded as an import
rejection instead (mirroring `marketdata.models.ImportRejection`) and
excluded from the dataset entirely (never silently repaired, Milestone 23
brief). A bar that only trips a *soft* anomaly check (e.g. a suspicious
zero-volume run) is still included, marked `"flagged"` with its reason
codes recorded in `quality_flags` — this is what can push a dataset to
`CERTIFIED_WITH_WARNINGS` rather than `CERTIFIED` (deliverable 4)."""


def _require_nonempty(value: str, *, field_name: str) -> str:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


@dataclass(frozen=True, slots=True, kw_only=True)
class PriceQuad:
    """One OHLC quartet. Used for the mid-price leg (always present) and,
    where a source reports them, the bid and ask legs (deliverable 1:
    "bid values where available, ask values where available")."""

    open: Price
    high: Price
    low: Price
    close: Price

    def __post_init__(self) -> None:
        common_scale = max(
            self.open.scale, self.high.scale, self.low.scale, self.close.scale
        )
        open_i = self.open.rescaled_mantissa(common_scale)
        high_i = self.high.rescaled_mantissa(common_scale)
        low_i = self.low.rescaled_mantissa(common_scale)
        close_i = self.close.rescaled_mantissa(common_scale)
        if not (high_i >= open_i and high_i >= close_i and high_i >= low_i):
            raise ValueError("high must be >= open, close, and low")
        if not (low_i <= open_i and low_i <= close_i and low_i <= high_i):
            raise ValueError("low must be <= open, close, and high")


@dataclass(frozen=True, slots=True, kw_only=True)
class ImportedBar:
    """One historical bar, fully resolved to Aurum's provider-neutral
    import contract (Milestone 23 brief, deliverable 1) — the one shape
    every `dataset_import` reader must produce, and the only shape
    `dataset_certification`/`dataset_resampling` depend on.

    `source_timestamp_text`/`source_timezone_label` preserve the source
    file's own timestamp exactly as written, alongside the resolved,
    unambiguous UTC `event_timestamp` — "normalize to UTC while
    preserving original" (deliverable 3), so a certification reviewer can
    always see what the source actually said, not only Aurum's
    interpretation of it.
    """

    canonical_instrument: str
    provider_instrument: str
    asset_class: AssetClass
    timeframe: str
    event_timestamp: datetime
    source_timestamp_text: str
    source_timezone_label: str
    mid: PriceQuad
    bid: PriceQuad | None
    ask: PriceQuad | None
    volume_type: VolumeType
    volume_value: int | None
    source_provider: str
    source_dataset_id: str
    source_revision: str
    ingestion_timestamp: datetime
    quality_status: BarQualityStatus
    quality_flags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_nonempty(self.canonical_instrument, field_name="canonical_instrument")
        _require_nonempty(self.provider_instrument, field_name="provider_instrument")
        if self.asset_class not in _ASSET_CLASS_VALUES:
            raise ValueError(
                f"asset_class must be one of {sorted(_ASSET_CLASS_VALUES)}, "
                f"got {self.asset_class!r}"
            )
        _require_nonempty(self.timeframe, field_name="timeframe")
        require_utc(self.event_timestamp, field_name="event_timestamp")
        _require_nonempty(
            self.source_timestamp_text, field_name="source_timestamp_text"
        )
        _require_nonempty(
            self.source_timezone_label, field_name="source_timezone_label"
        )
        if self.volume_type not in _VOLUME_TYPE_VALUES:
            raise ValueError(
                f"volume_type must be one of {sorted(_VOLUME_TYPE_VALUES)}, "
                f"got {self.volume_type!r}"
            )
        if self.volume_type == "unknown" and self.volume_value is not None:
            raise ValueError(
                "volume_value must be None when volume_type is 'unknown' — "
                "a value with no known semantics must never be carried as "
                "if it meant something"
            )
        if self.volume_value is not None and self.volume_value < 0:
            raise ValueError("volume_value must be >= 0")
        _require_nonempty(self.source_provider, field_name="source_provider")
        _require_nonempty(self.source_dataset_id, field_name="source_dataset_id")
        _require_nonempty(self.source_revision, field_name="source_revision")
        require_utc(self.ingestion_timestamp, field_name="ingestion_timestamp")
        if self.quality_status not in ("ok", "flagged"):
            raise ValueError(
                f"quality_status must be 'ok' or 'flagged', got "
                f"{self.quality_status!r}"
            )
        if self.quality_status == "ok" and self.quality_flags:
            raise ValueError("quality_flags must be empty when quality_status is 'ok'")
        if self.quality_status == "flagged" and not self.quality_flags:
            raise ValueError(
                "quality_flags must be non-empty when quality_status is 'flagged'"
            )
