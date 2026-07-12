"""Adapter boundary for Massive.com, formerly Polygon.io (Milestone 7
Part A/B — `docs/28` §4).

**A previously-unrecorded finding this adapter exists to capture:**
Polygon.io rebranded to Massive.com effective 2025-10-30 (confirmed via
the vendor's own announcement and independent trade press, `docs/28`
§4). Nothing in Aurum's prior documentation (Milestones 1-6) mentions
either name; this module is the first place either enters the codebase.
`api.polygon.io` reportedly continues to work for a transition period,
but this adapter targets the vendor's current identity and documentation
domain (`massive.com`), not the deprecated one.

**Why this candidate is not `docs/28`'s recommended primary or failover,
and why it still cannot fetch real data today:**

1. B-01 ("confirmed data vendor") is unresolved; `docs/28` §11 does not
   recommend Massive.com ahead of OANDA or Twelve Data — its own
   documented example response returns OHLC fields as JSON **numbers**
   (e.g. `"c": 1.17721`), not strings, which is unfavorable for ADR-0003
   (no float anywhere in a `Price`'s construction path) unless a future
   integration intercepts and re-parses the raw response bytes before any
   JSON-number-to-float conversion occurs — an engineering question
   `docs/28` §4 raises but does not resolve.
2. The forex aggregates endpoint path is confirmed
   (`GET /v2/aggs/ticker/{forexTicker}/range/{multiplier}/{timespan}/{from}/{to}`)
   and the `C:<PAIR>` ticker convention is confirmed by a live `C:EURUSD`
   example, but no gold-specific example (`C:XAUUSD`) was found — the
   gold ticker is a pattern inference, not a confirmed example
   (`docs/28` §4). The `timespan` path parameter's full enumerated value
   set was not itself found documented; only `minute` is confirmed by
   the documentation's own worked example.
3. The free tier is confirmed at 5 API requests/minute — real, but
   restrictive; whether commodities/forex data specifically requires a
   paid tier was not confirmed.
4. No API key is configured/available in this environment.

Given 1-4, this module implements the adapter *boundary* only (satisfies
`HistoricalMarketDataAdapter`, declares real capabilities sourced from
`docs/28` §4) and fails closed, loudly and specifically, on every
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
_VENDOR_ID = "massive"

_BLOCKED_REASON = (
    "Massive.com (formerly Polygon.io) historical-bar ingestion is not "
    "implemented: (1) B-01 (confirmed data vendor) is unresolved -- docs/28 "
    "does not recommend this candidate ahead of OANDA or Twelve Data "
    "(docs/28 §11); (2) the vendor's own documented example response "
    "returns OHLC as JSON numbers, not strings (docs/28 §4) -- an "
    "ADR-0003-unfavorable precision shape that would require raw-byte "
    "interception before any float parsing, which this adapter does not "
    "implement; (3) the gold-specific ticker ('C:XAUUSD') is a pattern "
    "inference from the confirmed 'C:EURUSD' convention, not a shown "
    "example, and the 'timespan' path parameter's full enumerated value "
    "set is unconfirmed (docs/28 §4); (4) no API key is configured/"
    "available in this environment. See docs/28 §4 and §11 for the full "
    "analysis and the exact acceptance steps (mirroring docs/06 §8) that "
    "would unblock this."
)


@dataclass(frozen=True, slots=True)
class MassiveConfig:
    """Configuration this adapter would need if the blocker above is ever
    resolved. Carried now so the config/wiring surface exists without
    pretending the adapter can use it yet."""

    api_key: str | None = None


class MassiveAdapter:
    """Adapter boundary only — see module docstring. Structurally present
    (satisfies `HistoricalMarketDataAdapter`, declares real, publicly-
    sourced capabilities) but not reachable from any default ingestion
    path, and every data-fetching method fails closed and explicitly.
    """

    def __init__(self, config: MassiveConfig | None = None) -> None:
        self._config = config or MassiveConfig()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            # Tick-level trades/quotes are a separate, confirmed product
            # line (docs/28 §4's WebSocket note) -- advertised capability,
            # not this adapter's ability to use it.
            supports_ticks=True,
            supports_historical_bars=True,
            # Only "minute" is confirmed by the vendor's own worked
            # example for the "timespan" path parameter (docs/28 §4); the
            # full enum was not found documented, so only the confirmed
            # value is declared rather than a guessed full set.
            supported_resolutions=("minute",),
            # Unconfirmed for gold specifically: pattern-inferred from the
            # confirmed "C:EURUSD" convention (docs/28 §4), never a shown
            # gold example.
            symbol_format_example="C:XAUUSD",
            is_synthetic=False,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        raise VendorAdapterUnavailableError(_BLOCKED_REASON)
        yield  # pragma: no cover - makes this a generator function, unreachable
