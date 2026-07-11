"""Adapter boundary for "London Strategic Edge" (task-specified vendor).

**Naming ambiguity, disclosed up front:** this repository's own
documentation already uses the exact phrase "London Strategic Edge" for
something else — `docs/01-vision-and-scope.md` PD-08: a *provisional,
unconfirmed trading-bias concept* ("any London/NY-open bias"), explicitly
marked "nothing may depend on it", and unrelated to market-data vendor
selection (B-01). Independent research for this milestone found a real,
separate entity of the same name: londonstrategicedge.com, a market-data
platform publishing a REST/WebSocket API and an MIT-licensed Python
client, `lse-data` (confirmed installable on PyPI). This module treats
*that* entity as the vendor, per this milestone's explicit instruction to
build a London-Strategic-Edge adapter — but the PD-08 collision is real
and should be resolved by whoever owns `docs/01` (confirm whether PD-08
and this vendor are the same referent, and if so, update PD-08's wording
— see the Milestone 2 completion report).

**Why this adapter cannot fetch real data (the actual blocker):**

1. B-01 ("confirmed data vendor") is unresolved, and PD-08 explicitly
   states nothing may depend on "London Strategic Edge" — so nothing
   downstream of this module may treat it as the confirmed vendor even
   once wired up.
2. The vendor's public API documentation page
   (londonstrategicedge.com/api-documentation/) is a navigation shell: it
   names capabilities ("historical candles at fourteen resolutions...")
   but discloses no base URL, no REST endpoint paths, no response JSON
   schema, no rate limits, no pagination cursor mechanics, and no error
   envelope. The `lse-data` PyPI package's own README (re-verified for
   real, Milestone 6 — live web fetch, not assumed stale) additionally
   confirms concrete method signatures: `candles(symbol, timeframe,
   start=None, end=None, limit=None, order=None)`, `history(symbol,
   timeframe=None, start=None)` (bulk Parquet/DataFrame export),
   `stream(symbols, start=None)`/`stream_async`/`subscribe`/`unsubscribe`
   (WebSocket), `catalog(category=None)` (22,000+ instrument listing),
   `LSEError` with `.status`/`.message`, a CLI (`lse auth <key>`, `lse
   stream <symbols>`), resolution strings (`1s,5s,15s,30s,1m,3m,5m,15m,
   30m,1h,4h,1d,1w,1mo`), and `LSE(api_key=...)`/`LSE_API_KEY` auth —
   but still not a single raw HTTP endpoint path or the wire-level JSON
   field types behind any of these methods.
3. Critically for ADR-0003 ("no float anywhere in a Price's construction
   path"): whether the vendor's raw JSON represents prices as decimal
   *strings* (safe to parse exactly) or the `lse-data` SDK's own parsed
   Python objects use `float` internally is **not documented anywhere
   public**. Building against the SDK's parsed objects without that
   guarantee risks silently violating ADR-0003; building raw HTTP calls
   against a guessed base URL/path would be fabricating an endpoint,
   which this milestone's instructions explicitly forbid.
4. **New finding, Milestone 6**: the README's only confirmed commodities
   symbol example is `"GC"` (gold, via the Commitment-of-Traders `cot()`
   endpoint) — never `"XAU/USD"`. This adapter's own
   `symbol_format_example` below has assumed `"XAU/USD"` since Milestone
   2, by pattern inference from confirmed forex-pair examples
   (`"BTC/USD"`, `"EUR/USD"`), not from any gold-specific example. `GC`
   -style COT positioning data is not necessarily the same product as a
   spot/candle price feed at all — this is now a *specifically*
   unconfirmed assumption, not merely "gold coverage in general is
   unconfirmed" as previously recorded.
5. No API key is available in this environment — nothing here could be
   integration-tested against the live service even if 1-4 were
   resolved, and creating a real account on a third-party service on
   the user's behalf is outside what this milestone authorizes without
   explicit confirmation.

Given 1-5, this module implements the adapter *boundary* only (satisfies
`HistoricalMarketDataAdapter`, declares real capabilities sourced from
the public docs above) and fails closed, loudly and specifically, on
every data-fetching call — never a silent fallback, never a fabricated
response (docs/02 P-11, P-08). See `VendorAdapterUnavailableError`'s
message below for the exact, user-facing reason.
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
_VENDOR_ID = "london_strategic_edge"

_BLOCKED_REASON = (
    "London Strategic Edge historical-bar ingestion is not implemented: "
    "(1) B-01 (confirmed data vendor) is unresolved and PD-08 explicitly "
    "states nothing may depend on 'London Strategic Edge' (docs/01 §4, §7); "
    "(2) the vendor's public API documentation discloses capabilities but "
    "not a base URL, endpoint paths, or response JSON schema; (3) the "
    "'lse-data' SDK's numeric precision (float vs exact decimal string) is "
    "not publicly documented and cannot be verified without live "
    "credentials, risking an ADR-0003 (no-float) violation if assumed; "
    "(4) the only confirmed commodities symbol example is 'GC' (Milestone "
    "6 re-verification), never 'XAU/USD' — this adapter's own "
    "symbol_format_example is an unconfirmed assumption, not a verified "
    "gold spot-feed convention; (5) no API key is configured/available in "
    "this environment. Building an HTTP client against a guessed endpoint "
    "or trusting unverified SDK float parsing would both violate this "
    "project's 'do not fabricate endpoints or payloads' instruction. See "
    "the Milestone 2 and Milestone 6 completion reports for the full "
    "analysis and what unblocking this requires."
)


@dataclass(frozen=True, slots=True)
class LondonStrategicEdgeConfig:
    """Configuration the adapter would need if the blocker above is ever
    resolved. Carried now so the config/wiring surface exists
    (`AURUM_MARKETDATA_LSE_API_KEY`, `common.config.Settings.
    marketdata_lse_api_key`) without pretending the adapter can use it
    yet."""

    api_key: str | None = None


class LondonStrategicEdgeAdapter:
    """Adapter boundary only — see module docstring. Structurally present
    (satisfies `HistoricalMarketDataAdapter`, declares real, publicly-
    sourced capabilities) but not reachable from any default ingestion
    path, and every data-fetching method fails closed and explicitly.
    """

    def __init__(self, config: LondonStrategicEdgeConfig | None = None) -> None:
        self._config = config or LondonStrategicEdgeConfig()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            # Confirmed by the vendor's own public docs / lse-data README
            # (see module docstring) — not fabricated, but also not
            # exercised: `supports_*` here describes the vendor's
            # advertised capability, not this adapter's ability to use it.
            supports_ticks=True,
            supports_historical_bars=True,
            supported_resolutions=(
                "1s",
                "5s",
                "15s",
                "30s",
                "1m",
                "3m",
                "5m",
                "15m",
                "30m",
                "1h",
                "4h",
                "1d",
                "1w",
                "1mo",
            ),
            # Unconfirmed (module docstring point 4): pattern-inferred
            # from confirmed forex examples, never a verified gold-
            # specific example. The vendor's only confirmed commodities
            # example is "GC" (COT positioning data, not necessarily the
            # same product as a spot/candle feed).
            symbol_format_example="XAU/USD",
            is_synthetic=False,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        raise VendorAdapterUnavailableError(_BLOCKED_REASON)
        yield  # pragma: no cover - makes this a generator function, unreachable
