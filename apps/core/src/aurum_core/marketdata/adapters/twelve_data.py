"""Adapter boundary for Twelve Data (Milestone 7 Part A/B — `docs/28` §5).

**Why this is `docs/28`'s recommended failover candidate, and why it
still cannot fetch real data today:**

1. B-01 ("confirmed data vendor") is unresolved; `docs/28` §11
   recommends Twelve Data as the *failover* candidate (behind OANDA) but
   explicitly does not resolve B-01 — no credential exists in this
   environment.
2. Twelve Data's own `/time_series` documentation confirms OHLC price
   fields are returned as JSON **strings** (e.g. `"close": "148.85001"`),
   not numbers — the ADR-0003-favorable precision shape `docs/28` §5
   records — and confirms `XAU/USD` ("Gold Spot / US Dollar") as a listed
   commodity instrument.
3. What remains unconfirmed even with the above: the exact base
   request/response envelope beyond the single `close` field example
   quoted in `docs/28` §5, whether XAU/USD specifically is included on
   the free tier or requires a paid plan, free-tier historical depth for
   commodities, and WebSocket schema (`docs/28` §5). A public `apikey=demo`
   key exists for trying the API, but this milestone's instructions do
   not authorize live-testing even a demo key without inspecting what
   that call would actually do first — and doing so productively still
   requires the unconfirmed items above.
4. No API key is configured in this environment beyond the publicly
   documented `demo` key, which this adapter deliberately does not call
   automatically — an adapter silently defaulting to a shared public demo
   credential would blur the line between "boundary only" and "quietly
   live," which this project's conventions do not permit.

Given 1-4, this module implements the adapter *boundary* only (satisfies
`HistoricalMarketDataAdapter`, declares real capabilities sourced from
`docs/28` §5) and fails closed, loudly and specifically, on every
data-fetching call — the same pattern `london_strategic_edge.py`
established.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from aurum_core.marketdata.adapters.base import (
    AdapterCapabilities,
    HistoricalBar,
    VendorAdapterUnavailableError,
)

_ADAPTER_VERSION = "0.0.0-unverified"
_VENDOR_ID = "twelve_data"

_BLOCKED_REASON = (
    "Twelve Data historical-bar ingestion is not implemented: (1) B-01 "
    "(confirmed data vendor) is unresolved -- docs/28 recommends Twelve "
    "Data as the failover research candidate (behind OANDA) but does not "
    "resolve B-01 (docs/28 §11); (2) Twelve Data's own documentation "
    "confirms XAU/USD is a listed commodity instrument and that "
    "/time_series returns OHLC as JSON strings, not numbers (docs/28 §5) "
    "-- an ADR-0003-favorable precision shape; (3) whether XAU/USD "
    "specifically is available on the free tier, actual free-tier "
    "historical depth for commodities, and the full response envelope "
    "beyond the single documented example field remain unconfirmed "
    "(docs/28 §5); (4) no API key beyond the public 'demo' key is "
    "configured, and this adapter deliberately does not call that shared "
    "public credential automatically. See docs/28 §5 and §11 for the full "
    "analysis and the exact acceptance steps (mirroring docs/06 §8) that "
    "would unblock this."
)


@dataclass(frozen=True, slots=True)
class TwelveDataConfig:
    """Configuration this adapter would need if the blocker above is ever
    resolved. Carried now so the config/wiring surface exists without
    pretending the adapter can use it yet."""

    api_key: str | None = None


class TwelveDataAdapter:
    """Adapter boundary only — see module docstring. Structurally present
    (satisfies `HistoricalMarketDataAdapter`, declares real, publicly-
    sourced capabilities) but not reachable from any default ingestion
    path, and every data-fetching method fails closed and explicitly.
    """

    def __init__(self, config: TwelveDataConfig | None = None) -> None:
        self._config = config or TwelveDataConfig()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            # Confirmed: Twelve Data's own documentation describes tick-
            # level/real-time WebSocket pricing separately from
            # /time_series (docs/28 §5) -- advertised capability, not this
            # adapter's ability to use it (same convention as
            # london_strategic_edge.py / oanda.py).
            supports_ticks=True,
            supports_historical_bars=True,
            # Twelve Data's own documented "interval" parameter enum
            # (docs/28 §5): 1min, 5min, 15min, 30min, 45min, 1h, 2h, 4h,
            # 8h, 1day, 1week, 1month -- the vendor's native resolution
            # strings, not remapped to Aurum's SUPPORTED_TIMEFRAMES
            # convention (that remapping is L0/L1 ingestion's job).
            supported_resolutions=(
                "1min",
                "5min",
                "15min",
                "30min",
                "45min",
                "1h",
                "2h",
                "4h",
                "8h",
                "1day",
                "1week",
                "1month",
            ),
            # Confirmed listed commodity instrument (docs/28 §5), slash
            # convention matching the confirmed "Gold Spot / US Dollar"
            # catalog entry -- unlike OANDA/Massive.com, this is a shown
            # example, not a pattern inference.
            symbol_format_example="XAU/USD",
            is_synthetic=False,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        raise VendorAdapterUnavailableError(_BLOCKED_REASON)
        yield  # pragma: no cover - makes this a generator function, unreachable
