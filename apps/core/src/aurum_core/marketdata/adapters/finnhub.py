"""Adapter boundary for Finnhub (Milestone 7 Part A/B — `docs/28` §6).

**Why this candidate is not `docs/28`'s recommended primary or failover,
and why it still cannot fetch real data today:**

1. B-01 ("confirmed data vendor") is unresolved; `docs/28` §11 does not
   recommend Finnhub ahead of OANDA or Twelve Data — its own wire-level
   numeric precision (JSON string vs. number) could not be confirmed in
   this milestone's research pass (`docs/28` §6), the same open-question
   profile as London Strategic Edge.
2. Finnhub's Forex Candles endpoint is confirmed to exist
   (`finnhub.io/docs/api/forex-candles`, resolution values
   `1, 5, 15, 30, 60, D, W, M`, UNIX-timestamp `from`/`to` parameters),
   but Finnhub is itself a **redistributor**: forex data is addressed as
   `<VENUE>:<SYMBOL>`, proxying upstream venues including OANDA and IC
   Markets (confirmed by a live `OANDA:XAU_GBP` example and a public
   GitHub issue documenting OANDA/IC Markets response quirks on this very
   endpoint, `finnhubio/Finnhub-API#100`). No directly confirmed
   `OANDA:XAU_USD` example was found — only the analogous
   `OANDA:XAU_GBP` pairing — so the exact gold/USD symbol is a pattern
   inference, not a confirmed example (`docs/28` §6).
3. Free tier is confirmed at 60 calls/minute with a free key (2/minute
   without one); whether forex/commodity candles specifically are gated
   to a paid tier was not confirmed either way.
4. No API key is configured/available in this environment.

Given 1-4, this module implements the adapter *boundary* only (satisfies
`HistoricalMarketDataAdapter`, declares real capabilities sourced from
`docs/28` §6) and fails closed, loudly and specifically, on every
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
_VENDOR_ID = "finnhub"

_BLOCKED_REASON = (
    "Finnhub historical-bar ingestion is not implemented: (1) B-01 "
    "(confirmed data vendor) is unresolved -- docs/28 does not recommend "
    "this candidate ahead of OANDA or Twelve Data (docs/28 §11); (2) "
    "Finnhub is a redistributor whose forex data proxies upstream venues "
    "(confirmed OANDA/IC Markets, docs/28 §6) -- the gold/USD symbol "
    "('OANDA:XAU_USD'-style) is a pattern inference from the confirmed "
    "'OANDA:XAU_GBP' example, not a shown example, and wire-level numeric "
    "precision (string vs. number) could not be confirmed at all in this "
    "research pass; (3) whether forex/commodity candles are gated to a "
    "paid tier is unconfirmed; (4) no API key is configured/available in "
    "this environment. See docs/28 §6 and §11 for the full analysis and "
    "the exact acceptance steps (mirroring docs/06 §8) that would unblock "
    "this."
)


@dataclass(frozen=True, slots=True)
class FinnhubConfig:
    """Configuration this adapter would need if the blocker above is ever
    resolved. Carried now so the config/wiring surface exists without
    pretending the adapter can use it yet."""

    api_key: str | None = None


class FinnhubAdapter:
    """Adapter boundary only — see module docstring. Structurally present
    (satisfies `HistoricalMarketDataAdapter`, declares real, publicly-
    sourced capabilities) but not reachable from any default ingestion
    path, and every data-fetching method fails closed and explicitly.
    """

    def __init__(self, config: FinnhubConfig | None = None) -> None:
        self._config = config or FinnhubConfig()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            # Finnhub advertises real-time websocket trades separately
            # from the REST candles endpoint this adapter targets --
            # advertised capability, not this adapter's ability to use it.
            supports_ticks=True,
            supports_historical_bars=True,
            # Finnhub's own Forex Candles endpoint documentation, quoted
            # exactly (docs/28 §6): resolution values 1, 5, 15, 30, 60
            # (minutes), D, W, M.
            supported_resolutions=("1", "5", "15", "30", "60", "D", "W", "M"),
            # Unconfirmed for gold/USD specifically: pattern-inferred from
            # the confirmed "OANDA:XAU_GBP" example (docs/28 §6), never a
            # shown XAU_USD example.
            symbol_format_example="OANDA:XAU_USD",
            is_synthetic=False,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        raise VendorAdapterUnavailableError(_BLOCKED_REASON)
        yield  # pragma: no cover - makes this a generator function, unreachable
