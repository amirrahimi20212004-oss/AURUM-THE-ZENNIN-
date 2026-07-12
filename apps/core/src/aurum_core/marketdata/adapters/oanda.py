"""Adapter boundary for OANDA (Milestone 7 Part A/B — `docs/28` §3).

**Why this is the strongest candidate researched, and why it still cannot
fetch real data today:**

1. B-01 ("confirmed data vendor") is unresolved; `docs/28` recommends
   OANDA as the *primary* candidate but explicitly does not resolve B-01
   — no credential exists in this environment (`docs/28` §2, §11).
2. Unlike London Strategic Edge, OANDA's own public documentation
   confirms a base URL (`api-fxpractice.oanda.com` / `api-fxtrade.oanda.com`),
   a concrete historical-candles endpoint
   (`GET /v3/instruments/{instrument}/candles`), a `Candlestick` response
   schema (`time`, `volume`, `complete`, `bid`/`ask`/`mid` sub-objects of
   `o`/`h`/`l`/`c`), and — the ADR-0003-critical fact every other
   candidate in `docs/28` leaves unconfirmed — that its `DecimalNumber`/
   `PriceValue` types are **string-encoded, never floats**
   (`docs/28` §3).
3. What remains unconfirmed even with the above: exact XAU/USD historical
   depth, per-second/per-minute rate limits, and the gold-specific
   instrument-name example (`"XAU_USD"` is a pattern inference from the
   confirmed `"EUR_USD"`-style underscore convention, not itself a shown
   example — `docs/28` §3). Building a live HTTP client against the
   confirmed base URL and endpoint path without first inspecting a real
   raw response for these unknowns risks silently mis-parsing a field
   this project has not actually observed on the wire — building it
   "blind" would still be a form of guessing the parts genuinely
   unverified, which this project's conventions prohibit.
4. No API key/account token is available in this environment. Creating a
   real (even free/demo) third-party account on the user's behalf is
   outside what this milestone authorizes without explicit confirmation.

Given 1-4, this module implements the adapter *boundary* only (satisfies
`HistoricalMarketDataAdapter`, declares real capabilities sourced from
`docs/28` §3) and fails closed, loudly and specifically, on every
data-fetching call — never a silent fallback, never a fabricated response
(docs/02 P-11, P-08) — the same pattern `london_strategic_edge.py`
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
_VENDOR_ID = "oanda"

_BLOCKED_REASON = (
    "OANDA historical-bar ingestion is not implemented: (1) B-01 (confirmed "
    "data vendor) is unresolved — docs/28 recommends OANDA as the primary "
    "research candidate but does not resolve B-01 (docs/28 §11); (2) while "
    "the base URL (api-fxpractice.oanda.com / api-fxtrade.oanda.com), the "
    "candles endpoint (GET /v3/instruments/{instrument}/candles), and the "
    "string-encoded DecimalNumber/PriceValue wire type are all confirmed "
    "from OANDA's own documentation (docs/28 §3) -- unlike London Strategic "
    "Edge -- XAU/USD-specific historical depth, rate limits, and the "
    "gold-specific instrument-name example ('XAU_USD' is a pattern "
    "inference from the confirmed 'EUR_USD' convention, not a shown "
    "example) remain unconfirmed; (3) no API account token is configured/"
    "available in this environment, and creating a real third-party "
    "account (even a free demo account) on the user's behalf is outside "
    "what this milestone authorizes without explicit confirmation. "
    "Building live HTTP calls against the confirmed endpoint while guessing "
    "the still-unconfirmed parts would still be fabrication. See docs/28 "
    "§3 and §11 for the full analysis and the exact acceptance steps "
    "(mirroring docs/06 §8) that would unblock this."
)


@dataclass(frozen=True, slots=True)
class OandaConfig:
    """Configuration this adapter would need if the blocker above is ever
    resolved. Carried now so the config/wiring surface exists without
    pretending the adapter can use it yet. `practice` selects
    `api-fxpractice.oanda.com` (demo account) vs. `api-fxtrade.oanda.com`
    (live account) — both documented as valid v20 API hosts (docs/28 §3)."""

    account_token: str | None = None
    practice: bool = True


class OandaAdapter:
    """Adapter boundary only — see module docstring. Structurally present
    (satisfies `HistoricalMarketDataAdapter`, declares real, publicly-
    sourced capabilities) but not reachable from any default ingestion
    path, and every data-fetching method fails closed and explicitly.
    """

    def __init__(self, config: OandaConfig | None = None) -> None:
        self._config = config or OandaConfig()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            # Confirmed by OANDA's own public v20 API reference (docs/28
            # §3) -- not fabricated, but also not exercised: `supports_*`
            # describes the vendor's advertised capability, not this
            # adapter's ability to use it.
            supports_ticks=True,
            supports_historical_bars=True,
            # OANDA's own CandlestickGranularity enum, quoted exactly
            # (docs/28 §3) -- the vendor's native resolution strings, not
            # remapped to Aurum's SUPPORTED_TIMEFRAMES convention (that
            # remapping is L0/L1 ingestion's job, not a capability
            # declaration's).
            supported_resolutions=(
                "S5",
                "S10",
                "S15",
                "S30",
                "M1",
                "M2",
                "M4",
                "M5",
                "M10",
                "M15",
                "M30",
                "H1",
                "H2",
                "H3",
                "H4",
                "H6",
                "H8",
                "H12",
                "D",
                "W",
                "M",
            ),
            # Unconfirmed for gold specifically: pattern-inferred from the
            # confirmed "EUR_USD"-style underscore convention (docs/28
            # §3), never a shown gold example.
            symbol_format_example="XAU_USD",
            is_synthetic=False,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        raise VendorAdapterUnavailableError(_BLOCKED_REASON)
        yield  # pragma: no cover - makes this a generator function, unreachable
