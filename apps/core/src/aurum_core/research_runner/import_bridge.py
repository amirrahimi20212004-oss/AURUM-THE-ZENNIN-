"""The LSE import bridge: fetches real vendor data exactly once, then
feeds the *same* bars into both the real candle-persisting path
(`marketdata.ingestion.ingest_historical_bars`) and the real dataset-
certification path (`marketdata.dataset_certification.certify_dataset`)
-- never a second vendor fetch, never a second implementation of "did
this data come out clean."

**Why this exists -- a real architectural finding, not a design
preference.** `marketdata.adapters.london_strategic_edge` (the real
live-pipeline adapter, Milestone 65) and `marketdata.dataset_vendor_lse`
(the certification pipeline's own, separate vendor integration,
Milestone 23/ADR-0024) are explicitly, deliberately two non-composable
ingestion paths -- confirmed by `adapters.london_strategic_edge`'s own
module docstring ("remain separate, purpose-built ingestion paths
feeding separate downstream pipelines") and by their genuinely
incompatible return types (`ImportBatchSummary`, plain counts, vs
`ImportResult`, bars-in-hand). Neither Milestone 65 nor Milestone 68's
own prior work in this codebase ever composed them; `research_runner`'s
own first attempt at this (calling `dataset_vendor_lse.
import_from_london_strategic_edge` directly) was found, via test-
writing, to certify a dataset without ever persisting a single candle
for it. This module is the bridge: fetch through the real adapter once,
persist through the real ingestion path, and separately convert the
same already-fetched bars into the `ImportedBar` shape `certify_dataset`/
`accumulate_bars` already expect -- the identical, real conversion
`dataset_vendor_lse._build_bar` performs from LSE's own raw JSON, just
starting one layer later, from `adapters.base.HistoricalBar` instead of
a raw wire dict. Certification is therefore genuinely real, over
genuinely the same data, with no duplicated vendor call and no
duplicated certification logic.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime

from aurum_contracts import Price

from aurum_core.marketdata.adapters.base import AdapterCapabilities, HistoricalBar
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
    LondonStrategicEdgeConfig,
)
from aurum_core.marketdata.dataset_certification import (
    DatasetCertificationReport,
    assert_dataset_promotable_for_research,
    certify_dataset,
)
from aurum_core.marketdata.dataset_contract import (
    AssetClass,
    BarQualityStatus,
    ImportedBar,
    PriceQuad,
)
from aurum_core.marketdata.dataset_import import (
    accumulate_bars,
    is_session_boundary_misaligned,
    is_weekend_anomaly,
)
from aurum_core.marketdata.ingestion import ingest_historical_bars
from aurum_core.marketdata.instrument_registry import (
    UnknownInstrumentError,
    get_instrument_metadata,
)
from aurum_core.marketdata.normalisation import normalise_raw_bars


@dataclass(frozen=True, slots=True)
class _PrefetchedAdapter:
    """Wraps an already-fetched, in-memory bar list behind the same
    `HistoricalMarketDataAdapter` Protocol `ingestion.
    ingest_historical_bars` depends on -- exists solely so one real
    vendor fetch can persist through the real ingestion path without a
    second network call. `capabilities` is the real adapter's own
    declared capabilities, verbatim -- never fabricated. No behavioural
    change versus calling the real adapter directly: `ingest_historical_
    bars` only ever calls `.capabilities` and iterates `.fetch_
    historical_bars(...)`, both satisfied identically here."""

    bars: tuple[HistoricalBar, ...]
    real_capabilities: AdapterCapabilities

    @property
    def capabilities(self) -> AdapterCapabilities:
        return self.real_capabilities

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        yield from self.bars


def _historical_bar_to_imported_bar(
    bar: HistoricalBar,
    *,
    canonical_instrument: str,
    asset_class: AssetClass,
    timeframe: str,
    source_provider: str,
    source_dataset_id: str,
    source_revision: str,
    ingestion_timestamp: datetime,
) -> ImportedBar:
    """The same real conversion `dataset_vendor_lse._build_bar` performs
    from LSE's own raw JSON row, starting one layer later -- from the
    already-parsed `HistoricalBar` the real adapter produced, not a
    second parse of the wire payload. `bid`/`ask`/`volume_type`=
    `"unknown"`/`volume_value`=`None` matches `_build_bar`'s own
    established convention for this exact vendor (LSE does not supply
    bid/ask or a confirmed volume semantic either)."""
    mid = PriceQuad(
        open=Price.from_str(bar.open),
        high=Price.from_str(bar.high),
        low=Price.from_str(bar.low),
        close=Price.from_str(bar.close),
    )
    flags: list[str] = []
    if is_weekend_anomaly(bar.open_time):
        flags.append("WEEKEND_ANOMALY")
    if is_session_boundary_misaligned(bar.open_time, timeframe):
        flags.append("SESSION_BOUNDARY_MISALIGNED")
    quality_status: BarQualityStatus = "flagged" if flags else "ok"

    return ImportedBar(
        canonical_instrument=canonical_instrument,
        provider_instrument=bar.instrument,
        asset_class=asset_class,
        timeframe=timeframe,
        event_timestamp=bar.open_time,
        source_timestamp_text=bar.open_time.isoformat(),
        source_timezone_label="UTC",
        mid=mid,
        bid=None,
        ask=None,
        volume_type="unknown",
        volume_value=None,
        source_provider=source_provider,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        ingestion_timestamp=ingestion_timestamp,
        quality_status=quality_status,
        quality_flags=tuple(flags),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ImportAndCertifyResult:
    certification: DatasetCertificationReport
    bars_fetched: int


def import_and_certify_via_live_adapter(
    *,
    api_key: str,
    canonical_instrument: str,
    asset_class: AssetClass,
    timeframe: str,
    start: datetime,
    end: datetime,
    source_dataset_id: str,
    source_revision: str,
) -> ImportAndCertifyResult:
    """One real vendor fetch (`marketdata.adapters.london_strategic_
    edge.LondonStrategicEdgeAdapter`, the same adapter Milestone 65's
    live pipeline uses), feeding both the real candle-persisting path
    and a real certification decision over the identical data.
    Fail-closed: raises `DatasetNotPromotableError` (via `assert_
    dataset_promotable_for_research`) if the certified data is not
    promotable -- `research_runner.runner` treats this as a stage
    failure, exactly as it already expected from `dataset_vendor_lse.
    import_from_london_strategic_edge`."""
    adapter = LondonStrategicEdgeAdapter(LondonStrategicEdgeConfig(api_key=api_key))
    bars = tuple(
        adapter.fetch_historical_bars(
            instrument=canonical_instrument, resolution=timeframe, start=start, end=end
        )
    )

    prefetched = _PrefetchedAdapter(bars=bars, real_capabilities=adapter.capabilities)
    ingest_historical_bars(
        prefetched,
        instrument=canonical_instrument,
        resolution=timeframe,
        start=start,
        end=end,
    )
    normalise_raw_bars(
        instrument=canonical_instrument, resolution=timeframe, start=start, end=end
    )

    try:
        instrument_metadata_version: str | None = get_instrument_metadata(
            canonical_instrument
        ).metadata_version
    except UnknownInstrumentError:
        instrument_metadata_version = None

    ingestion_timestamp = datetime.now(UTC)
    imported_bars = [
        (
            position,
            _historical_bar_to_imported_bar(
                bar,
                canonical_instrument=canonical_instrument,
                asset_class=asset_class,
                timeframe=timeframe,
                source_provider=adapter.capabilities.vendor_id,
                source_dataset_id=source_dataset_id,
                source_revision=source_revision,
                ingestion_timestamp=ingestion_timestamp,
            ),
        )
        for position, bar in enumerate(bars)
    ]
    import_result = accumulate_bars(
        parsed_candidates=imported_bars, initial_rejected=(), rows_read=len(bars)
    )

    certification = certify_dataset(
        import_result,
        canonical_instrument=canonical_instrument,
        timeframe=timeframe,
        source_provider=adapter.capabilities.vendor_id,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        source_origin="real_market",
        instrument_metadata_version=instrument_metadata_version,
    )
    assert_dataset_promotable_for_research(
        certification_status=certification.certification_status,
        source_origin="real_market",
    )
    return ImportAndCertifyResult(certification=certification, bars_fetched=len(bars))
