"""London Strategic Edge: the first genuinely functional historical
market-data vendor source for Milestone 23's dataset import/certification
pipeline (docs/36-40; ADR-0024).

**Deliberately separate from `adapters/london_strategic_edge.py`** — the
Milestone 2/6 adapter-boundary-only stub for the *live* L0/L1/L2
ingestion path (`HistoricalMarketDataAdapter`). That path's own blockers
(B-08/B-09 session/daily-boundary conventions, PD-08's naming collision
with docs/01's unrelated trading-bias concept) remain exactly as
unresolved as before this milestone — this module does not touch, does
not import, and does not resolve anything about that path. This module
feeds Milestone 23's `dataset_certification` pipeline only, and produces
a dataset with `source_origin="real_market"` for the first time in this
platform's history.

**Why this adapter can now be real, and exactly what is/isn't confirmed**
(ADR-0024 records the full investigation this docstring summarises):

A live API key was supplied by the user directly in conversation and
used, with explicit direction at every step, in a read-only, human-
directed investigation. The key was never written to any tracked file
and never committed. That investigation empirically established:

- the vendor (`londonstrategicedge.com`) is a real, independently-
  verified company (a live web search found its own site, API docs,
  GitHub org, and PyPI listing — independent of this project's own
  prior documentation, which could not itself have verified this);
- the `lse-data` PyPI SDK's own source is clean (no `exec`/`eval`/
  obfuscation, every network call goes to this vendor's own documented
  hosts) but parses numeric fields into Python `float` internally —
  **this module never uses that SDK**. It makes its own minimal, direct
  HTTP calls (stdlib `urllib.request` only, no new dependency) and
  parses every numeric wire value with
  `json.loads(..., parse_float=Decimal)`, so a Python `float` is never
  constructed for a price, even transiently;
- gold (`XAU/USD`) is a real spot commodity candle dataset on this
  vendor — not the Commitment-of-Traders-only `GC` product the
  Milestone 6 stub worried about;
- `XAU/USD` candle values intermittently (~13-25% of bars, at every
  timeframe tested: 1m/5m/1h/1d) carry visible IEEE-754 float round-trip
  noise on the wire (e.g. `4692.0599999999995`), introduced by this
  vendor's own server-side OHLC aggregation step — confirmed **not**
  present in the underlying raw tick tape (a live Parquet export pull
  showed every raw tick at a clean, exact value) — and confirmed to
  always round unambiguously (within ~1e-12, zero observed boundary
  ambiguity across ~1750 affected samples and ~6500 clean samples) to
  one specific **3-decimal-place** value;
- every other Version-1 instrument tested on this vendor (`EUR/USD`,
  `NAS100/USD`, and — outside Version-1 scope, checked only for
  contrast — `BTC/USD`, `US30/USD`) was completely clean (0% suspicious
  values) at every timeframe tested;
- pagination via `start`/`end`/`limit` on `/candles` is confirmed to
  work exactly as the vendor's own SDK documents: `end` is exclusive,
  and advancing `start` to one second past the last returned bar's
  timestamp is a safe, gap-free, overlap-free page-advance rule for
  every timeframe this milestone supports (cadence >= 1 second).

Given this, **only** `XAU/USD` candle values are deterministically
normalised (`ROUND_HALF_UP` to 3 decimal places) before ever becoming an
`aurum_contracts.Price` — every other instrument passes through this
module completely unchanged, per this milestone's own explicit
instruction: "FX, indices, crypto and every other instrument must pass
through unchanged unless future evidence proves another vendor-specific
normalization is required." The applied normalization is recorded as
explicit, versioned, auditable metadata
(`LSE_XAU_USD_NORMALIZATION_VERSION`, folded into
`dataset_certification.compute_dataset_fingerprint` and persisted on
every `DatasetManifest`/`DatasetCertificationRecord` this module
produces) — never silently applied.

**What is explicitly NOT confirmed, disclosed here rather than guessed
at**: the vendor's raw candle timestamps carry no explicit timezone
marker at all on the wire (`"ts": "2026-04-27 00:00:00.000000"`, no `Z`,
no offset) — `_parse_vendor_timestamp` below assumes UTC, matching the
`lse-data` SDK's own identical behaviour and the near-universal
convention for this class of vendor, but this is **this adapter's own
documented assumption, not vendor-published, confirmed documentation**
(B-08 remains open). Volume semantics (tick count vs. real traded
volume) are entirely undocumented by this vendor — every bar this
module produces carries `volume_type="unknown"`, `volume_value=None`,
never a guessed classification (`dataset_contract`'s own "do not
silently treat tick volume as real traded volume" rule). No bid/ask
fields exist on this vendor's `/candles` response at all — every bar's
`bid`/`ask` are `None`.

**Scope limit of the investigation itself, disclosed plainly**: the
underlying investigation sampled roughly 2,000 XAU/USD bars over one
~3-month window (2026-04 to 2026-07) — strong, direct, reproducible
evidence, not an exhaustive, all-history guarantee. Importing a
materially different date range should be spot-checked again before
assuming this finding transfers unchanged (see ADR-0024's
Consequences).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from aurum_contracts import Price

from aurum_core.common.eventbus import EventBus
from aurum_core.common.time import require_utc
from aurum_core.marketdata.dataset_certification import (
    DatasetCertificationReport,
    certify_dataset,
)
from aurum_core.marketdata.dataset_contract import (
    DATASET_TIMEFRAME_SECONDS,
    AssetClass,
    BarQualityStatus,
    ImportedBar,
    PriceQuad,
    SourceOrigin,
)
from aurum_core.marketdata.dataset_import import (
    ImportResult,
    RejectedRow,
    accumulate_bars,
    is_session_boundary_misaligned,
    is_weekend_anomaly,
)
from aurum_core.marketdata.instrument_registry import (
    UnknownInstrumentError,
    get_instrument_metadata,
    resolve_canonical_symbol,
)

VENDOR_ID = "london_strategic_edge"
BASE_URL = "https://api.londonstrategicedge.com/vault"
STREAMING_WS_URL = "wss://data-ws.londonstrategicedge.com"
_USER_AGENT = "aurum-core-dataset-vendor-lse/1.0 (+internal, historical-only)"

LSE_XAU_USD_NORMALIZATION_VERSION = "LSE_XAU_USD_ROUND_HALF_UP_3DP_v1"
"""Recorded verbatim on every dataset manifest/certification report this
module produces for XAU/USD (`dataset_certification.certify_dataset`'s
`vendor_normalization` parameter) — `None` for every other instrument.
See the module docstring for the full empirical basis. Bumping this
version (a genuinely new investigation changing the normalization rule
itself) automatically changes every subsequently computed
`dataset_fingerprint` — never a silent behaviour change."""

_XAU_USD_PRECISION = Decimal("0.001")
_GOLD_CANONICAL_INSTRUMENT = "XAU/USD"

MALFORMED_VENDOR_ROW = "MALFORMED_VENDOR_ROW"
INSTRUMENT_MISMATCH = "INSTRUMENT_MISMATCH"


class LSERateLimitError(RuntimeError):
    """The vendor responded 429 (rate limited) more times than
    `LondonStrategicEdgeDatasetConfig.max_retries` allows. Never silently
    swallowed or retried past that bound — a caller must see this and
    decide whether to try again later."""


class LSERequestError(RuntimeError):
    """A non-2xx, non-429 HTTP response, or a transport failure that
    persisted past every retry."""


class LondonStrategicEdgeStreamingNotImplementedError(NotImplementedError):
    """Raised unconditionally by `open_stream` below — no websocket
    implementation exists this milestone (scaffolding only, per this
    milestone's own explicit instruction). A future real implementation
    would satisfy `aurum_core.marketdata.providers.streaming.
    StreamingProviderInterface` (`open_stream`/`close_stream`) — the
    existing, provider-agnostic streaming contract this platform already
    has (Milestone 7) — reused, never a second, redundant Protocol
    invented here."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LondonStrategicEdgeDatasetConfig:
    """Everything `fetch_candles`/`import_from_london_strategic_edge`
    need. `api_key` is always caller-supplied (e.g. from
    `common.config.get_settings().marketdata_lse_api_key`, itself read
    from `AURUM_MARKETDATA_LSE_API_KEY`) — this module never reads an
    environment variable or config object directly, keeping it a pure,
    easily-mocked unit."""

    api_key: str
    base_url: str = BASE_URL
    request_timeout_seconds: float = 30.0
    page_limit: int = 5000
    max_retries: int = 5
    retry_base_delay_seconds: float = 1.0
    retry_max_delay_seconds: float = 60.0

    def __post_init__(self) -> None:
        if not self.api_key.strip():
            raise ValueError("api_key must be a non-empty string")
        if not (0 < self.page_limit <= 5000):
            raise ValueError(
                "page_limit must be in (0, 5000] (the vendor's own confirmed "
                "per-call row cap)"
            )
        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0")
        if self.request_timeout_seconds <= 0:
            raise ValueError("request_timeout_seconds must be > 0")


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _backoff_delay(
    config: LondonStrategicEdgeDatasetConfig, attempt: int, *, retry_after: str | None
) -> float:
    if retry_after is not None:
        try:
            return min(float(retry_after), config.retry_max_delay_seconds)
        except ValueError:
            pass
    delay = config.retry_base_delay_seconds * (2**attempt)
    return float(min(delay, config.retry_max_delay_seconds))


def _request_json(
    *, config: LondonStrategicEdgeDatasetConfig, path: str, params: dict[str, str]
) -> list[dict[str, object]]:
    """One retried, rate-limit-aware GET against the vault. Every numeric
    wire value is parsed directly to `Decimal` — a Python `float` is
    never constructed for a price, even transiently (this milestone's
    "never use float internally" requirement, enforced at the exact
    point a float could otherwise be born: `json.loads` itself)."""
    query = urllib.parse.urlencode(params)
    url = f"{config.base_url}{path}?{query}"
    attempt = 0
    while True:
        request = urllib.request.Request(
            url, headers={"x-api-key": config.api_key, "User-Agent": _USER_AGENT}
        )
        try:
            with urllib.request.urlopen(
                request, timeout=config.request_timeout_seconds
            ) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or exc.code >= 500
            if retryable and attempt < config.max_retries:
                delay = _backoff_delay(
                    config, attempt, retry_after=exc.headers.get("Retry-After")
                )
                _sleep(delay)
                attempt += 1
                continue
            body = exc.read().decode("utf-8", "replace")[:500]
            if exc.code == 429:
                raise LSERateLimitError(
                    f"rate limited after {attempt} retr"
                    f"{'y' if attempt == 1 else 'ies'}: {body}"
                ) from exc
            raise LSERequestError(f"HTTP {exc.code}: {body}") from exc
        except OSError as exc:
            if attempt < config.max_retries:
                delay = _backoff_delay(config, attempt, retry_after=None)
                _sleep(delay)
                attempt += 1
                continue
            raise LSERequestError(
                f"request failed after {attempt} retries: {exc}"
            ) from exc
        result = json.loads(raw.decode("utf-8"), parse_float=Decimal)
        if not isinstance(result, list):
            raise LSERequestError(
                f"expected a JSON array from {path}, got {type(result).__name__}"
            )
        return result


def _parse_vendor_timestamp(text: str) -> datetime:
    """The vendor's raw candle timestamp carries no explicit timezone
    marker at all (confirmed directly against the raw wire bytes during
    this module's own investigation). This function's UTC assumption is
    this **adapter's own documented assumption** — not vendor-published,
    confirmed documentation — matching the `lse-data` SDK's own identical
    assumption. See the module docstring."""
    naive = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M:%S.%f")
    return naive.replace(tzinfo=UTC)


def _normalize_price(canonical_instrument: str, value: Decimal) -> Decimal:
    """The one, explicitly-scoped normalisation this module ever applies:
    `XAU/USD` candle prices only, `ROUND_HALF_UP` to 3 decimal places —
    empirically confirmed (module docstring) to recover this vendor's own
    exact intended tick, never to alter genuine market information.
    Every other instrument passes through completely unchanged."""
    if canonical_instrument != _GOLD_CANONICAL_INSTRUMENT:
        return value
    return value.quantize(_XAU_USD_PRECISION, rounding=ROUND_HALF_UP)


def _price_from_decimal(value: Decimal) -> Price:
    return Price.from_str(str(value))


def _build_bar(
    row: dict[str, object],
    *,
    canonical_instrument: str,
    provider_symbol: str,
    asset_class: AssetClass,
    timeframe: str,
    source_dataset_id: str,
    source_revision: str,
    ingestion_timestamp: datetime,
) -> ImportedBar:
    try:
        raw_ts = str(row["ts"])
        event_timestamp = _parse_vendor_timestamp(raw_ts)
        row_symbol = str(row["symbol"])
        open_d = Decimal(str(row["open"]))
        high_d = Decimal(str(row["high"]))
        low_d = Decimal(str(row["low"]))
        close_d = Decimal(str(row["close"]))
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise ValueError(f"malformed vendor candle row {row!r}: {exc}") from exc

    resolved = resolve_canonical_symbol(
        source_provider=VENDOR_ID, provider_symbol=row_symbol
    )
    if resolved != canonical_instrument:
        raise ValueError(
            f"vendor row symbol {row_symbol!r} resolves to {resolved!r}, not "
            f"the declared canonical_instrument {canonical_instrument!r}"
        )

    open_n = _normalize_price(canonical_instrument, open_d)
    high_n = _normalize_price(canonical_instrument, high_d)
    low_n = _normalize_price(canonical_instrument, low_d)
    close_n = _normalize_price(canonical_instrument, close_d)
    try:
        mid = PriceQuad(
            open=_price_from_decimal(open_n),
            high=_price_from_decimal(high_n),
            low=_price_from_decimal(low_n),
            close=_price_from_decimal(close_n),
        )
    except ValueError as exc:
        raise ValueError(
            f"invalid OHLC after normalisation for {row!r}: {exc}"
        ) from exc

    flags: list[str] = []
    if is_weekend_anomaly(event_timestamp):
        flags.append("WEEKEND_ANOMALY")
    if is_session_boundary_misaligned(event_timestamp, timeframe):
        flags.append("SESSION_BOUNDARY_MISALIGNED")
    quality_status: BarQualityStatus = "flagged" if flags else "ok"

    return ImportedBar(
        canonical_instrument=canonical_instrument,
        provider_instrument=provider_symbol,
        asset_class=asset_class,
        timeframe=timeframe,
        event_timestamp=event_timestamp,
        source_timestamp_text=raw_ts,
        source_timezone_label="UTC",
        mid=mid,
        bid=None,
        ask=None,
        volume_type="unknown",
        volume_value=None,
        source_provider=VENDOR_ID,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        ingestion_timestamp=ingestion_timestamp,
        quality_status=quality_status,
        quality_flags=tuple(flags),
    )


def _vendor_normalization_for(canonical_instrument: str) -> str | None:
    return (
        LSE_XAU_USD_NORMALIZATION_VERSION
        if canonical_instrument == _GOLD_CANONICAL_INSTRUMENT
        else None
    )


def fetch_candles(
    config: LondonStrategicEdgeDatasetConfig,
    *,
    canonical_instrument: str,
    asset_class: AssetClass,
    timeframe: str,
    start: datetime,
    end: datetime,
    source_dataset_id: str,
    source_revision: str,
) -> ImportResult:
    """Paginated historical-candle download (deliverable: "historical
    candle download", "pagination"). `[start, end)` — `end` is exclusive,
    confirmed directly against the live endpoint. Returns the exact same
    `ImportResult` shape `dataset_import.import_dataset_file` (CSV)
    returns, computed by the same shared, reused
    `dataset_import.accumulate_bars` — every duplicate/out-of-order/
    anomaly/precision-consistency/zero-volume detection rule is applied
    identically regardless of source, never reimplemented here.
    """
    if timeframe not in DATASET_TIMEFRAME_SECONDS:
        raise ValueError(
            f"timeframe {timeframe!r} not supported "
            f"({sorted(DATASET_TIMEFRAME_SECONDS)})"
        )
    require_utc(start, field_name="start")
    require_utc(end, field_name="end")
    if end <= start:
        raise ValueError(f"end ({end}) must be after start ({start})")

    try:
        instrument_metadata = get_instrument_metadata(canonical_instrument)
    except UnknownInstrumentError as exc:
        raise ValueError(
            f"no registered instrument_registry metadata for "
            f"{canonical_instrument!r} — register it (with a "
            f"'{VENDOR_ID}' provider_symbol_map entry) before fetching"
        ) from exc
    provider_symbol = instrument_metadata.provider_symbol_map.get(VENDOR_ID)
    if provider_symbol is None:
        raise ValueError(
            f"{canonical_instrument!r}'s registered instrument metadata has "
            f"no {VENDOR_ID!r} provider_symbol_map entry"
        )

    ingestion_timestamp = datetime.now(UTC)
    rejected: list[RejectedRow] = []
    candidates: list[tuple[int, ImportedBar]] = []
    rows_read = 0
    position = 0
    cursor = start

    while cursor < end:
        params = {
            "symbol": provider_symbol,
            "timeframe": timeframe,
            "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
            "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
            "order": "asc",
            "limit": str(config.page_limit),
        }
        rows = _request_json(config=config, path="/candles", params=params)
        if not rows:
            break

        last_ts_in_page: datetime | None = None
        for row in rows:
            rows_read += 1
            position += 1
            try:
                bar = _build_bar(
                    row,
                    canonical_instrument=canonical_instrument,
                    provider_symbol=provider_symbol,
                    asset_class=asset_class,
                    timeframe=timeframe,
                    source_dataset_id=source_dataset_id,
                    source_revision=source_revision,
                    ingestion_timestamp=ingestion_timestamp,
                )
            except ValueError as exc:
                rejected.append(
                    RejectedRow(
                        line_number=position,
                        reason_code=MALFORMED_VENDOR_ROW,
                        detail=str(exc),
                    )
                )
                continue
            candidates.append((position, bar))
            last_ts_in_page = (
                bar.event_timestamp
                if last_ts_in_page is None
                else max(last_ts_in_page, bar.event_timestamp)
            )

        if last_ts_in_page is None or len(rows) < config.page_limit:
            break
        cursor = last_ts_in_page + timedelta(seconds=1)

    return accumulate_bars(
        parsed_candidates=candidates, initial_rejected=rejected, rows_read=rows_read
    )


def import_from_london_strategic_edge(
    config: LondonStrategicEdgeDatasetConfig,
    *,
    canonical_instrument: str,
    asset_class: AssetClass,
    timeframe: str,
    start: datetime,
    end: datetime,
    source_dataset_id: str,
    source_revision: str,
    source_origin: SourceOrigin = "real_market",
    bus: EventBus | None = None,
    dry_run: bool = False,
) -> DatasetCertificationReport:
    """The single official ingestion path for London Strategic Edge
    (Milestone 23 brief) — fetches, then certifies, in one call: `fetch_
    candles` followed directly by `dataset_certification.certify_dataset`,
    with this instrument's confirmed `vendor_normalization` (`XAU/USD`
    only) carried through automatically. Reuses every existing
    certification/import component; duplicates none of their logic.
    """
    import_result = fetch_candles(
        config,
        canonical_instrument=canonical_instrument,
        asset_class=asset_class,
        timeframe=timeframe,
        start=start,
        end=end,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
    )
    try:
        instrument_metadata_version: str | None = get_instrument_metadata(
            canonical_instrument
        ).metadata_version
    except UnknownInstrumentError:
        instrument_metadata_version = None

    return certify_dataset(
        import_result,
        canonical_instrument=canonical_instrument,
        timeframe=timeframe,
        source_provider=VENDOR_ID,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        source_origin=source_origin,
        instrument_metadata_version=instrument_metadata_version,
        bus=bus,
        dry_run=dry_run,
        vendor_normalization=_vendor_normalization_for(canonical_instrument),
    )


def open_stream(
    config: LondonStrategicEdgeDatasetConfig, *, instruments: tuple[str, ...]
) -> None:
    """Streaming scaffolding only (Milestone 23 brief: "streaming
    interface scaffolding for future websocket integration"). Raises
    unconditionally — see `LondonStrategicEdgeStreamingNotImplementedError`.
    The real vault WebSocket host (`STREAMING_WS_URL`, confirmed reachable
    during this module's own investigation) is recorded above for
    whenever a future milestone actually implements this; this function
    never connects to it.
    """
    raise LondonStrategicEdgeStreamingNotImplementedError(
        f"streaming is not implemented for {VENDOR_ID} this milestone "
        f"(scaffolding only) — a real implementation would satisfy "
        f"aurum_core.marketdata.providers.streaming."
        f"StreamingProviderInterface against {STREAMING_WS_URL}, "
        f"confirmed reachable during this module's own investigation but "
        f"never connected to here"
    )
