"""Vendor-neutral historical market-data adapter interface (docs/04 §2).

The vendor adapter is "the only component aware of vendor specifics"
(docs/04 §2) — everything downstream of `fetch_historical_bars` (L0
ingestion onward, `marketdata.ingestion`) works against this interface
only, never a concrete vendor SDK/HTTP client. Two implementations exist
as of Milestone 2: `FixtureFileAdapter` (fully functional; the
replaceability test seam docs/04 §2 requires) and
`LondonStrategicEdgeAdapter` (adapter boundary only — see its module
docstring for why it cannot fetch real data yet).

Bar-shaped, not tick-shaped: docs/03 §5.2's `TickReceived` is not
implemented this milestone (see packages/contracts' events.py module
docstring) — FR-DATA-03 explicitly sanctions building candles "from
stored ticks/lower-timeframe data"; every adapter here supplies the
latter (OHLC bars at some resolution), never raw ticks.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

SUPPORTED_TIMEFRAMES: tuple[str, ...] = ("1m", "5m", "15m", "1h", "4h")
"""Timeframes this milestone actually ingests/builds/stores. "D" (daily)
is deliberately excluded: docs/04 §5 flags the daily-candle boundary
convention (00:00 UTC vs 22:00 UTC/NY-5pm vs London-midnight) as an open
sub-decision "folded into B-01/B-09 ... It must be decided in the vendor
decision record" — which does not exist (`docs/06` unwritten, B-01
unresolved, PD-08 explicitly states nothing may depend on "London
Strategic Edge"). Inventing a boundary here would be exactly the kind of
vendor/session assumption this milestone's instructions prohibit
guessing at. `CandleClosed.timeframe`'s type still includes "D" (an
already-approved contract, left unmodified) for whenever this is
resolved — see the Milestone 2 completion report."""


@dataclass(frozen=True, slots=True)
class HistoricalBar:
    """One vendor-supplied OHLC bar, exactly as received — the payload an
    adapter yields for L0 ingestion. Every price field is a plain decimal
    *string*, never a float, preserved verbatim from the vendor's own
    text/JSON representation (ADR-0003) — `marketdata.normalisation`
    parses it into a `Price` at L1, never this layer.
    """

    vendor: str
    instrument: str
    resolution: str
    open_time: datetime
    open: str
    high: str
    low: str
    close: str
    volume: str | None
    raw_payload: dict[str, Any]
    vendor_sequence: str | None = None


@dataclass(frozen=True, slots=True)
class AdapterCapabilities:
    """What an adapter can actually do — declared, not assumed (docs/04
    §2: "declare its `adapter_version`; declare capabilities").

    `is_synthetic` implements docs/02 P-11 / docs/04 §1: data from a
    synthetic-tagged vendor is "structurally excluded from `verified`
    datasets" — `marketdata.integrity` reads this flag (denormalised
    onto `import_batches`) and refuses to assign `verified` to any
    region whose raw bars came from a synthetic adapter, no matter how
    clean the data looks.
    """

    vendor_id: str
    adapter_version: str
    supports_ticks: bool
    supports_historical_bars: bool
    supported_resolutions: tuple[str, ...]
    symbol_format_example: str
    is_synthetic: bool


@runtime_checkable
class HistoricalMarketDataAdapter(Protocol):
    """The one interface `marketdata.ingestion` depends on. Contract
    obligations (docs/04 §2): emit L0 records verbatim with dual
    timestamps (`open_time` here is the vendor timestamp; ingestion
    stamps `received_at` itself), declare capabilities, support
    historical backfill through this one record shape, be swappable
    without touching L1+ code (proven by the adapter-contract tests
    running the identical test body against both implementations).
    """

    @property
    def capabilities(self) -> AdapterCapabilities: ...

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        """Yield bars for `[start, end)`, `open_time` ascending,
        deterministic for a fixed (instrument, resolution, start, end) —
        required for deterministic replay (docs/02 P-01) and idempotent
        re-ingestion (docs/04 §3)."""
        ...


class VendorAdapterUnavailableError(RuntimeError):
    """Raised by an adapter that structurally exists (satisfies the
    Protocol, declares real capabilities) but cannot actually serve data
    — e.g. missing vendor documentation or credentials (see
    `london_strategic_edge.py`). Never raised as a fallback that then
    silently returns fabricated data instead — that would violate docs/02
    P-11; here it always propagates and stops ingestion (fail-closed,
    P-08)."""
