"""Core data shapes for the Feature Mining Engine (Milestone 21):
`MarketBar` (the one input shape every feature consumes),
`FeatureComputationContext` (a bar series plus the scope it was computed
for), `FeatureStatus` (the closed outcome vocabulary), and `FeatureResult`
(the immutable object every computation returns).

**Plain `Decimal`, not `aurum_contracts.DecimalValue`.** Mirrors
`edge`/`probability`/`execution_analysis`/`discovery`'s own precedent
exactly: none of those analytical layers uses `DecimalValue`'s
mantissa+scale shape or `FEATURE_DECIMAL_CONTEXT`, because neither
exists to solve a problem those modules have — that shape exists for
`intelligence.features`'s own persisted, cross-process-reproducible L3
rows (ADR-0010). This module persists nothing (no `db.py`, no
`models.py` — every `FeatureResult` lives only as long as its caller
holds it), so plain `Decimal` under Python's default context is the
same, already-established, disclosed choice.

**`FeatureStatus` mirrors, never imports, `docs/18` §7/§12's own
vocabulary** (`OK`/`WARMUP`/`UNAVAILABLE`/`CORRUPT`, plus
`LOOKAHEAD_VIOLATION` for a look-ahead breach specifically) — no import
path from this module to `intelligence` exists (§ import boundary,
`docs/35`), so the vocabulary is independently defined here, not reused
by reference. The concepts are deliberately the same: a value is never
present without an `OK`-compatible status, and a missing/invalid input
degrades the *status*, never gets silently repaired or imputed
(P-11/P-14; the same "never fabricate" discipline this platform's other
analytical layers already follow).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Literal

from aurum_core.common.time import require_utc

if TYPE_CHECKING:
    from aurum_core.feature_mining.quality import FeatureQuality

FeatureStatus = Literal["OK", "WARMUP", "UNAVAILABLE", "CORRUPT", "LOOKAHEAD_VIOLATION"]

ALL_FEATURE_STATUSES: frozenset[str] = frozenset(
    {"OK", "WARMUP", "UNAVAILABLE", "CORRUPT", "LOOKAHEAD_VIOLATION"}
)

RequiredInput = Literal[
    "open",
    "high",
    "low",
    "close",
    "volume",
    "spread",
    "session_open",
    "session_close",
]

ALL_REQUIRED_INPUTS: frozenset[str] = frozenset(
    {
        "open",
        "high",
        "low",
        "close",
        "volume",
        "spread",
        "session_open",
        "session_close",
    }
)
"""The closed set of input names a `FeatureMetadata.required_inputs`
entry may name — four are always present on every `MarketBar`
(open/high/low/close, mandatory fields), two are per-bar optional
(volume/spread), and two are context-level, not per-bar
(session_open/session_close). `validation.py` checks all eight
uniformly."""


class FeatureError(ValueError):
    """A `MarketBar`/`FeatureComputationContext` construction violated
    this module's own structural rules (never a data-quality condition —
    those become a `FeatureStatus`, not an exception; see module
    docstring)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class MarketBar:
    """One already-closed price bar — the one input shape every feature
    in this module consumes. Deliberately self-contained: no import from
    `marketdata`/`aurum_contracts` (this module's own leaf-import
    boundary, `docs/35` §import-boundary) — a caller already holding a
    `ServedCandle`/`CandleClosed` converts it to a `MarketBar` itself,
    exactly the same "explicit, caller-assembled input" discipline
    `execution_analysis.models.TradeExecutionRecord` already established
    for a different domain.

    `volume`/`spread` are optional and honestly so: `docs/03` §5.2's own
    `CandleClosed` event carries no `volume` field at all ("not
    documented anywhere in docs/03 §5.2's own payload for this event —
    adding one would be exactly the speculative field this project's
    conventions forbid"), and no confirmed bid/ask spread feed exists
    for this platform either (the same gap `execution_analysis`'s own
    module docstring discloses for cost data). Volume/Liquidity features
    report `UNAVAILABLE` when these are `None`, never a fabricated
    value."""

    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = None
    spread: Decimal | None = None

    def __post_init__(self) -> None:
        require_utc(self.timestamp, field_name="timestamp")
        for field_name, value in (
            ("open", self.open),
            ("high", self.high),
            ("low", self.low),
            ("close", self.close),
        ):
            if not value.is_finite():
                raise FeatureError(
                    f"MarketBar.{field_name} must be a finite Decimal, got {value!r}"
                )
        if self.volume is not None and not self.volume.is_finite():
            raise FeatureError(
                f"MarketBar.volume must be a finite Decimal or None, got {self.volume!r}"
            )
        if self.spread is not None and not self.spread.is_finite():
            raise FeatureError(
                f"MarketBar.spread must be a finite Decimal or None, got {self.spread!r}"
            )
        if self.high < self.low:
            raise FeatureError("MarketBar.high must be >= low")


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureComputationContext:
    """A bar series plus the scope one feature computation concerns.
    `bars` must already be in strictly increasing chronological order —
    `validation.py` checks this, this class does not re-sort or repair
    it (never silently repair data, task brief's own rule)."""

    bars: tuple[MarketBar, ...]
    instrument: str
    timeframe: str
    evaluation_time: datetime
    session_open: datetime | None = None
    session_close: datetime | None = None
    dataset_fingerprint: str | None = None

    def __post_init__(self) -> None:
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if not self.instrument.strip():
            raise FeatureError("instrument must be a non-empty string")
        if not self.timeframe.strip():
            raise FeatureError("timeframe must be a non-empty string")
        if self.session_open is not None:
            require_utc(self.session_open, field_name="session_open")
        if self.session_close is not None:
            require_utc(self.session_close, field_name="session_close")
        if (
            self.session_open is not None
            and self.session_close is not None
            and self.session_open >= self.session_close
        ):
            raise FeatureError("session_open must precede session_close")


RawFeatureOutcome = tuple[Decimal | None, FeatureStatus, tuple[str, ...]]
"""`(value, status, reasons)` — what an individual feature's own
`compute` callable returns. Never wrapped into a full `FeatureResult`
itself; `engine.py` owns that assembly (quality, fingerprint, caching)
uniformly for every feature, so no compute function duplicates it."""


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureResult:
    """The immutable output of one feature computation — task brief's
    own "return immutable FeatureResult objects." Never mutated after
    construction; a re-computation (even an identical one) always
    produces a new, equal-by-value instance, never an in-place update."""

    feature_id: str
    version: str
    instrument: str
    timeframe: str
    evaluation_time: datetime
    value: Decimal | None
    status: FeatureStatus
    reasons: tuple[str, ...]
    reproducibility_fingerprint: str
    computed_at: datetime
    quality: FeatureQuality
