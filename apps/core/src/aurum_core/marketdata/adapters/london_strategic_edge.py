"""Live adapter for "London Strategic Edge" — the L0-L1-L2 pipeline's real
`HistoricalMarketDataAdapter` implementation (Milestone 65).

**History, since this module's identity has evolved across three
milestones**: Milestone 2 built this as an adapter-*boundary* only
(structurally present, satisfying `HistoricalMarketDataAdapter`, but every
data-fetching call failed closed) because the vendor's base URL, response
schema, and wire-level numeric precision were all unconfirmed. Milestone 6
re-verified the vendor was real but changed nothing about that blocker.
Milestone 23/ADR-0024 then built a **separate, sibling module**
(`dataset_vendor_lse.py`) for the dataset-certification pipeline only,
using a live, human-directed, read-only investigation to resolve exactly
those unknowns — but deliberately left *this* module (the live pipeline's
own adapter) untouched, since that milestone's own scope was the
certification pipeline, not this one. Milestone 64 formally confirmed
London Strategic Edge as Aurum's selected primary Version-1 provider
(`docs/06` §13). This milestone (65) is the first to apply that
investigation's findings to *this* module: the live pipeline's adapter is
now real.

**What this module still does not do**: implement streaming (scaffolding
only exists in `dataset_vendor_lse.open_stream`, untouched here), decide
B-08 (session/timezone — UTC remains this adapter family's own documented
assumption, not vendor-confirmed), or change anything about
`dataset_vendor_lse.py`'s own certification pipeline. The two modules
share low-level mechanics (`_lse_http.py`: HTTP retry/backoff, timestamp
parsing, the confirmed XAU/USD precision correction) but remain separate,
purpose-built ingestion paths feeding separate downstream pipelines — see
`_lse_http.py`'s own module docstring.

**Numeric safety (ADR-0003)**: every wire numeric is parsed via
`_lse_http.request_json`'s `json.loads(..., parse_float=Decimal)` — a
Python `float` is never constructed for a price, even transiently.
`HistoricalBar.open`/`high`/`low`/`close` (this Protocol's own contract)
carry the resulting value as a plain decimal *string*, never a float;
`raw_payload` preserves every field as a string too (never a `Decimal` or
`int`), matching `FixtureFileAdapter`'s own convention and keeping the L0
audit trail exactly reproducible without depending on JSONB's ability to
round-trip a `Decimal`.

**The confirmed XAU/USD correction, reused not reinvented**: `XAU/USD`
candle values on this vendor carry IEEE-754 float round-trip noise on the
wire (~13-25% of values, ADR-0024) from the vendor's own server-side
aggregation — not present in the underlying tick tape, and every noisy
value rounds unambiguously to an exact 3-decimal-place value. This module
applies the identical, already-proven `_lse_http.normalize_lse_price`
correction to the top-level `open`/`high`/`low`/`close` fields (the ones
L1 `normalisation.py` actually parses into a `Price`) before they are
handed to `ingest_historical_bars` — `raw_payload` keeps the vendor's
original, uncorrected value, preserving "vendor records exactly as
received" (docs/04 §1) for lineage/audit, while the L1-consumable fields
are never allowed to carry a known, already-diagnosed defect forward.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.common.time import require_utc
from aurum_core.marketdata._lse_http import (
    normalize_lse_price,
    parse_lse_timestamp,
    request_json,
)
from aurum_core.marketdata.adapters.base import (
    SUPPORTED_TIMEFRAMES,
    AdapterCapabilities,
    HistoricalBar,
    VendorAdapterUnavailableError,
)
from aurum_core.marketdata.instrument_registry import (
    UnknownInstrumentError,
    get_instrument_metadata,
)

_ADAPTER_VERSION = "1.0.0"
_VENDOR_ID = "london_strategic_edge"

BASE_URL = "https://api.londonstrategicedge.com/vault"
"""Confirmed directly against the live service (ADR-0024) — the identical
base URL `dataset_vendor_lse.BASE_URL` uses for the certification
pipeline. Duplicated as a constant (not imported cross-module) since the
two adapters are deliberately independent ingestion paths — see this
module's own docstring."""

_USER_AGENT = "aurum-core-marketdata-adapter-lse/1.0 (+internal, live-l0-l1-l2)"

_VENDOR_SUPPORTED_RESOLUTIONS: tuple[str, ...] = (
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
)
"""The vendor's own full, confirmed resolution vocabulary (`docs/06` §3,
§11) — kept only as documentation of what the *vendor* advertises. What
this *adapter* actually declares via `capabilities.supported_resolutions`
is narrower (`SUPPORTED_TIMEFRAMES`): the resolutions this implementation
is actually prepared to request/translate, matching docs/04 §2's
"declared, not assumed" capability rule now that this adapter is real
rather than boundary-only."""


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


@dataclass(frozen=True, slots=True, kw_only=True)
class LondonStrategicEdgeConfig:
    """Configuration for the live-pipeline adapter. `api_key=None` is a
    legal, constructible state (the adapter remains structurally present
    and declares real capabilities, docs/04 §2) — only an actual
    `fetch_historical_bars` call without a configured key fails closed,
    matching this adapter family's existing "fail at the point of use,
    not at construction" convention. Never reads an environment variable
    or config object directly (e.g. from
    `common.config.get_settings().marketdata_lse_api_key`) — that
    resolution is the caller's job, keeping this a pure, easily-mocked
    unit, the same discipline `dataset_vendor_lse.
    LondonStrategicEdgeDatasetConfig` already established."""

    api_key: str | None = None
    base_url: str = BASE_URL
    request_timeout_seconds: float = 30.0
    page_limit: int = 5000
    max_retries: int = 5
    retry_base_delay_seconds: float = 1.0
    retry_max_delay_seconds: float = 60.0

    def __post_init__(self) -> None:
        if self.api_key is not None and not self.api_key.strip():
            raise ValueError("api_key must be a non-empty string when provided")
        if not (0 < self.page_limit <= 5000):
            raise ValueError(
                "page_limit must be in (0, 5000] (the vendor's own confirmed "
                "per-call row cap, ADR-0024)"
            )
        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0")
        if self.request_timeout_seconds <= 0:
            raise ValueError("request_timeout_seconds must be > 0")


_MISSING_KEY_REASON = (
    "London Strategic Edge historical-bar ingestion requires a configured "
    "api_key (AURUM_MARKETDATA_LSE_API_KEY / LondonStrategicEdgeConfig."
    "api_key) — none was supplied. This adapter is otherwise fully "
    "implemented (Milestone 65, ADR-0024's confirmed base URL/schema/"
    "precision-correction) — the only remaining gap is a credential, "
    "supplied by the caller at fetch time, never read from the "
    "environment by this module itself."
)


class LondonStrategicEdgeAdapter:
    """Real `HistoricalMarketDataAdapter` implementation for London
    Strategic Edge (Milestone 65). See module docstring for the full
    history and scope boundary against `dataset_vendor_lse.py`."""

    def __init__(self, config: LondonStrategicEdgeConfig | None = None) -> None:
        self._config = config or LondonStrategicEdgeConfig()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            supports_ticks=False,  # this adapter fetches candles only
            supports_historical_bars=True,
            # What this implementation actually fetches/translates, not
            # the vendor's full advertised superset (see
            # `_VENDOR_SUPPORTED_RESOLUTIONS`'s own docstring).
            supported_resolutions=SUPPORTED_TIMEFRAMES,
            symbol_format_example="XAU/USD",  # confirmed, ADR-0024
            is_synthetic=False,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        if self._config.api_key is None:
            raise VendorAdapterUnavailableError(_MISSING_KEY_REASON)
        if resolution not in SUPPORTED_TIMEFRAMES:
            raise ValueError(
                f"resolution {resolution!r} is not supported "
                f"({SUPPORTED_TIMEFRAMES})"
            )
        require_utc(start, field_name="start")
        require_utc(end, field_name="end")
        if end <= start:
            raise ValueError(f"end ({end}) must be after start ({start})")

        try:
            instrument_metadata = get_instrument_metadata(instrument)
        except UnknownInstrumentError as exc:
            raise VendorAdapterUnavailableError(
                f"no registered instrument_registry metadata for "
                f"{instrument!r} — register it (with a {_VENDOR_ID!r} "
                f"provider_symbol_map entry) before fetching"
            ) from exc
        provider_symbol = instrument_metadata.provider_symbol_map.get(_VENDOR_ID)
        if provider_symbol is None:
            raise VendorAdapterUnavailableError(
                f"{instrument!r}'s registered instrument metadata has no "
                f"{_VENDOR_ID!r} provider_symbol_map entry"
            )

        yield from self._iter_pages(
            instrument=instrument,
            provider_symbol=provider_symbol,
            resolution=resolution,
            start=start,
            end=end,
        )

    def _iter_pages(
        self,
        *,
        instrument: str,
        provider_symbol: str,
        resolution: str,
        start: datetime,
        end: datetime,
    ) -> Iterator[HistoricalBar]:
        """Paginated `[start, end)` download — `end` exclusive, confirmed
        directly against the live endpoint (ADR-0024). Advancing `start`
        to one second past the last returned bar's timestamp is a
        confirmed gap-free, overlap-free page-advance rule for every
        timeframe this adapter supports (cadence >= 1 minute here)."""
        assert self._config.api_key is not None  # guarded by the caller
        cursor = start
        position = 0
        while cursor < end:
            params = {
                "symbol": provider_symbol,
                "timeframe": resolution,
                "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
                "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
                "order": "asc",
                "limit": str(self._config.page_limit),
            }
            rows = request_json(
                base_url=self._config.base_url,
                path="/candles",
                params=params,
                api_key=self._config.api_key,
                user_agent=_USER_AGENT,
                timeout_seconds=self._config.request_timeout_seconds,
                max_retries=self._config.max_retries,
                retry_base_delay_seconds=self._config.retry_base_delay_seconds,
                retry_max_delay_seconds=self._config.retry_max_delay_seconds,
                sleep_fn=_sleep,
            )
            if not rows:
                break

            last_ts_in_page: datetime | None = None
            for row in rows:
                position += 1
                bar = _build_historical_bar(
                    row,
                    instrument=instrument,
                    resolution=resolution,
                    position=position,
                )
                yield bar
                last_ts_in_page = (
                    bar.open_time
                    if last_ts_in_page is None
                    else max(last_ts_in_page, bar.open_time)
                )

            if last_ts_in_page is None or len(rows) < self._config.page_limit:
                break
            cursor = last_ts_in_page + timedelta(seconds=1)


def _build_historical_bar(
    row: dict[str, object], *, instrument: str, resolution: str, position: int
) -> HistoricalBar:
    open_time = parse_lse_timestamp(str(row["ts"]))
    open_d = Decimal(str(row["open"]))
    high_d = Decimal(str(row["high"]))
    low_d = Decimal(str(row["low"]))
    close_d = Decimal(str(row["close"]))

    open_n = normalize_lse_price(instrument, open_d)
    high_n = normalize_lse_price(instrument, high_d)
    low_n = normalize_lse_price(instrument, low_d)
    close_n = normalize_lse_price(instrument, close_d)

    volume = row.get("volume")

    # Vendor records exactly as received (docs/04 §1): every field kept as
    # a plain string, uncorrected — never a Decimal/int (JSONB round-trip
    # safety) and never the corrected price (the correction is disclosed,
    # auditable metadata on this bar's *L1-consumable* fields only, never
    # silently baked into the "as received" record).
    raw_payload = {key: str(value) for key, value in row.items()}

    return HistoricalBar(
        vendor=_VENDOR_ID,
        instrument=instrument,
        resolution=resolution,
        open_time=open_time,
        open=str(open_n),
        high=str(high_n),
        low=str(low_n),
        close=str(close_n),
        volume=str(volume) if volume is not None else None,
        raw_payload=raw_payload,
        vendor_sequence=str(position),
    )
