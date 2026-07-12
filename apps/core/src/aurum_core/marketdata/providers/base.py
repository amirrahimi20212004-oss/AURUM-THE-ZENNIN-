"""Provider-agnostic foundations (Milestone 7 Part B).

`ProviderInterface` is **not a new, competing protocol** — it is
`marketdata.adapters.base.HistoricalMarketDataAdapter`, re-exported
under this milestone's naming. Milestone 2 already built the "rest of
Aurum never depends on a specific vendor" contract (docs/04 §2);
inventing a second, parallel interface here would fragment that
contract rather than extend it. Every concrete provider this milestone
registers (`FixtureFileAdapter`, `LondonStrategicEdgeAdapter`, and the
new boundary-only adapters for the Part A research subjects) already
satisfies — or is made to satisfy — this one shape.

`ProviderMetadata` is a provider's *identity card*: static, descriptive
facts that do not change from one call to the next (who the vendor is,
what kind of provider it is, where its documentation lives, when it was
last verified against real documentation). `ProviderCapabilities` is a
strict superset of `marketdata.adapters.base.AdapterCapabilities` —
the Milestone 2 dataclass remains unchanged and is still what
`HistoricalMarketDataAdapter.capabilities` returns; this richer
dataclass is what the *provider-management* layer (this package) needs
to make health/selection/failover/precision decisions, built from the
Part A research fact categories (bid/ask, spread, precision, licensing,
rate limits) that `AdapterCapabilities` was never meant to carry.

Every field on `ProviderCapabilities` that Part A's research could not
verify for a given provider must be recorded as `None` (unknown) —
never a guessed value. `verified_at`/`verification_source` make every
capability traceable back to where it was confirmed, exactly as
`docs/06`'s vendor-decision record already does in prose.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from aurum_core.marketdata.adapters.base import (
    AdapterCapabilities,
    HistoricalBar,
    HistoricalMarketDataAdapter,
    VendorAdapterUnavailableError,
)

ProviderInterface = HistoricalMarketDataAdapter
"""Alias, not a new protocol — see module docstring."""

ProviderKind = Literal[
    "broker_feed",
    "data_vendor",
    "exchange_direct",
    "exchange_redistributor",
    "synthetic_fixture",
]


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderMetadata:
    provider_id: str
    display_name: str
    kind: ProviderKind
    documentation_url: str
    verified_at: datetime | None
    """When Part A's research last confirmed facts about this provider
    against its own official documentation — `None` for a provider that
    has never been independently verified (a fixture, or a name
    mentioned but not yet researched)."""
    verification_notes: str

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id must be a non-empty string")
        if not self.display_name.strip():
            raise ValueError("display_name must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderCapabilities:
    """A strict superset of `AdapterCapabilities` — see module
    docstring. Every field is `None` (not a guessed default) when Part
    A's research could not confirm it from the provider's own
    documentation."""

    adapter_capabilities: AdapterCapabilities
    bid_ask_available: bool | None
    spread_available: bool | None
    tick_data_available: bool | None
    websocket_available: bool | None
    rest_available: bool | None
    authentication_method: str | None
    wire_precision_documented: bool | None
    """Whether the vendor's own documentation states, explicitly,
    whether prices arrive as decimal strings or floats on the wire —
    the ADR-0003-critical fact `docs/06` flagged for London Strategic
    Edge and this milestone's research re-confirms is usually simply
    not published for most providers."""
    timestamp_format: str | None
    timezone_documented: str | None
    historical_depth_note: str | None
    smallest_timeframe: str | None
    rate_limit_note: str | None
    redistribution_allowed: bool | None
    local_storage_allowed: bool | None
    pricing_note: str | None

    @property
    def vendor_id(self) -> str:
        return self.adapter_capabilities.vendor_id


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisteredProvider:
    """One entry in a `ProviderRegistry` (`registry.py`): the pairing of
    an actual `ProviderInterface` implementation with its descriptive
    metadata and capabilities — everything the provider-management
    layer (health, selection, failover, synchronization, quality,
    latency) needs, without any of those modules importing a concrete
    vendor module directly."""

    metadata: ProviderMetadata
    capabilities: ProviderCapabilities
    adapter: ProviderInterface


def fetch_historical_bars_safely(
    provider: RegisteredProvider,
    *,
    instrument: str,
    resolution: str,
    start: datetime,
    end: datetime,
) -> list[HistoricalBar] | None:
    """Calls `provider.adapter.fetch_historical_bars` and returns `None`
    (never raises) if the provider is boundary-only and refuses
    (`VendorAdapterUnavailableError`) — the single place provider-
    management code should call an adapter, so "this provider cannot
    serve data right now" is always a normal, checkable outcome rather
    than an exception every caller must remember to catch.

    Returns a materialized `list`, not a lazy `Iterator`, deliberately:
    every boundary-only adapter (`LondonStrategicEdgeAdapter`, `OandaAdapter`,
    etc.) raises from inside a generator function (a `yield` after the
    `raise` keeps it a generator, docs/04 §2's `Iterator[HistoricalBar]`
    return type) — calling it never executes the function body at all,
    so the exception only fires once the result is actually iterated.
    Materializing eagerly here, inside the `try`, is what makes this
    function's own "never raises" contract true for those adapters
    rather than merely true for the call expression."""
    try:
        return list(
            provider.adapter.fetch_historical_bars(
                instrument=instrument, resolution=resolution, start=start, end=end
            )
        )
    except VendorAdapterUnavailableError:
        return None
