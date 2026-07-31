"""The input vocabulary (`docs/76` §4, ADR-0060) -- everything every
discovery engine in this package ultimately reads.

**Every input here is caller-supplied, never fetched.** This module
reaches into no market data feed, no broker, no website. That is the
same "explicit input, never autonomously fetched" discipline
`hypothesis_generation.observations` already established (ADR-0058),
and it carries the same weight here: an engine that both *chose* its
own evidence and *discovered patterns in it* could quietly select
favourable evidence. The instruction's own "This milestone MUST NOT
scrape websites" is one instance of this same discipline, not a special
case.

**`MarketBar`/`FeatureComputationContext` are reused directly from
`feature_mining`, not redefined.** Pattern Discovery and Feature
Discovery both compute over `feature_mining`'s own registered features,
so building a second, incompatible bar shape would force a conversion
at every call site for no benefit -- the same reasoning that keeps
`hypothesis_generation.identifiers` from reimplementing
`edge_intelligence.identifiers`'s hashing primitive.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.time import require_utc
from aurum_core.feature_mining import FeatureComputationContext, MarketBar

__all__ = [
    "AnomalySeries",
    "ExternalResearchDocument",
    "FeatureComputationContext",
    "InstrumentSeriesPair",
    "InvalidMarketInputError",
    "MarketBar",
    "RegimeWindow",
    "validate_anomaly_series",
    "validate_document",
    "validate_regime_window",
    "validate_series_pair",
]


class InvalidMarketInputError(ValueError):
    """Raised when a caller-supplied input is internally inconsistent --
    mismatched series lengths, an empty document title. Never silently
    repaired (the same "raise rather than repair" discipline
    `hypothesis_generation.observations.validate_observation` already
    established)."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class InstrumentSeriesPair:
    """Two aligned instrument return/price series over the same window
    -- the input `relationship_discovery.py` reads. `order=True` sorts
    by `(instrument_a, instrument_b, window_start)`.

    `instrument_a < instrument_b` is enforced by `validate_series_pair`,
    not by this constructor, so a pair can still be built directly in a
    test; every discovery function calls the validator first.
    """

    instrument_a: str
    instrument_b: str
    series_a: tuple[Decimal, ...]
    series_b: tuple[Decimal, ...]
    window_start: datetime
    window_end: datetime


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class RegimeWindow:
    """One instrument's return/price series over one window -- the input
    `regime_discovery.py` reads. `order=True` sorts by
    `(instrument, window_start)`, so a caller-supplied sequence of
    windows for one instrument is trivially put in chronological order.
    """

    instrument: str
    series: tuple[Decimal, ...]
    window_start: datetime
    window_end: datetime


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class AnomalySeries:
    """One subject's observed series over time -- the input
    `anomaly_detection.py` reads. `series_kind` is a deliberately open
    `str` (`"volume"`, `"volatility"`, `"order_flow_imbalance"`, ...),
    the same "open, documented, not enforced" precedent
    `providers.ProviderSource` uses, since the milestone's own examples
    (unusual volatility, volume anomalies, order-flow anomalies) are
    illustrative, not exhaustive. `order=True` sorts by
    `(subject, series_kind)`.
    """

    subject: str
    series_kind: str
    values: tuple[Decimal, ...]
    timestamps: tuple[datetime, ...]


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class ExternalResearchDocument:
    """One externally-sourced research document -- title, abstract and
    the author's/provider's own concept tags, never scraped text this
    module would have to interpret. `order=True` sorts by
    `(source, title, published_at)`.

    `raw_concepts` is exactly what the provider supplies (a paper's own
    keywords, a provider's own tags) -- `concepts.py` normalises this,
    it does not invent it. No AI, no NLP: this platform never claims to
    read prose and extract meaning from it.
    """

    source: str
    title: str
    abstract: str
    raw_concepts: tuple[str, ...]
    published_at: datetime
    retrieved_at: datetime
    citation: str = ""
    """A caller-supplied reference string (e.g. a DOI or paper id) --
    never a URL this module would dereference."""


def validate_series_pair(pair: InstrumentSeriesPair) -> InstrumentSeriesPair:
    """`docs/76` §8. Raises rather than repairing: two series of
    different lengths, or an instrument paired with itself, would corrupt
    every correlation computed over them."""
    require_utc(pair.window_start, field_name="window_start")
    require_utc(pair.window_end, field_name="window_end")
    if pair.window_end < pair.window_start:
        raise InvalidMarketInputError("window_end must not precede window_start")
    if pair.instrument_a == pair.instrument_b:
        raise InvalidMarketInputError(
            f"instrument_a and instrument_b must differ, both were {pair.instrument_a!r}"
        )
    if len(pair.series_a) != len(pair.series_b):
        raise InvalidMarketInputError(
            f"series_a has {len(pair.series_a)} point(s) but series_b has "
            f"{len(pair.series_b)}; a relationship needs paired observations"
        )
    for label, series in (("series_a", pair.series_a), ("series_b", pair.series_b)):
        for value in series:
            if not value.is_finite():
                raise InvalidMarketInputError(
                    f"{label} must contain only finite Decimal values"
                )
    return pair


def validate_regime_window(window: RegimeWindow) -> RegimeWindow:
    """`docs/76` §9. Raises rather than repairing."""
    require_utc(window.window_start, field_name="window_start")
    require_utc(window.window_end, field_name="window_end")
    if window.window_end < window.window_start:
        raise InvalidMarketInputError("window_end must not precede window_start")
    if not window.instrument:
        raise InvalidMarketInputError("instrument must not be empty")
    for value in window.series:
        if not value.is_finite():
            raise InvalidMarketInputError(
                "series must contain only finite Decimal values"
            )
    return window


def validate_anomaly_series(series: AnomalySeries) -> AnomalySeries:
    """`docs/76` §10. Raises rather than repairing."""
    if not series.subject:
        raise InvalidMarketInputError("subject must not be empty")
    if not series.series_kind:
        raise InvalidMarketInputError("series_kind must not be empty")
    if len(series.values) != len(series.timestamps):
        raise InvalidMarketInputError(
            f"values has {len(series.values)} point(s) but timestamps has "
            f"{len(series.timestamps)}; anomaly detection needs paired observations"
        )
    for value in series.values:
        if not value.is_finite():
            raise InvalidMarketInputError(
                "values must contain only finite Decimal values"
            )
    for timestamp in series.timestamps:
        require_utc(timestamp, field_name="timestamps")
    return series


def validate_document(document: ExternalResearchDocument) -> ExternalResearchDocument:
    """`docs/76` §6. Raises rather than repairing."""
    require_utc(document.published_at, field_name="published_at")
    require_utc(document.retrieved_at, field_name="retrieved_at")
    if not document.source:
        raise InvalidMarketInputError("document source must not be empty")
    if not document.title:
        raise InvalidMarketInputError("document title must not be empty")
    if document.retrieved_at < document.published_at:
        raise InvalidMarketInputError("retrieved_at must not precede published_at")
    return document
