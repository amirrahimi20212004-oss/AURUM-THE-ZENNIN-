"""Regime Discovery (`docs/76` §9, ADR-0060) -- notable regime states
and transitions across a sequence of windows for one instrument.

**Classification is reused entirely from `analytics.regime`
(Milestone 43), not reimplemented.** `classify_market_state` is the
already-shipped, six-way composite decision tree (trending,
range_bound, high/low volatility, momentum expansion/contraction);
this module's only new logic is *what counts as worth surfacing* --  a
single window classified with high confidence (`regime_state`), or two
consecutive windows classifying differently (`regime_transition`, the
milestone's own "changing... regime" framing applied to a discovered
sequence rather than a persisted one).

Deliberately separate from `aurum_core.analytics.regime`'s own
persisted, versioned `RegimeAnalysis` entity: that module tracks one
classification's lifecycle across supersession; this one discovers
candidate regime signals from caller-supplied windows and persists
nothing. Neither module imports the other in that direction -- this one
imports `analytics.regime` for its pure classifier only.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.analytics.regime import (
    ClassificationResult,
    RegimeClassification,
    RegimeParameters,
    classify_market_state,
)
from aurum_core.research_intelligence.identifiers import derive_regime_signal_id
from aurum_core.research_intelligence.market_inputs import (
    RegimeWindow,
    validate_regime_window,
)

RegimeSignalKind = Literal["regime_state", "regime_transition"]
ALL_REGIME_SIGNAL_KINDS: frozenset[str] = frozenset(get_args(RegimeSignalKind))

REGIME_SIGNAL_KIND_ORDER: tuple[RegimeSignalKind, ...] = (
    "regime_state",
    "regime_transition",
)

_CONFIDENCE_FLOOR = Decimal("0.5")
"""[DEFAULT -- CONFIGURABLE]. A `regime_state` signal only fires when
`classify_market_state`'s own confidence clears this floor -- a
low-confidence classification is the residual `range_bound` default,
not a discovery worth surfacing."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class RegimeSignal:
    """One discovered regime state or transition. `order=True` sorts by
    `(signal_kind, instrument, window_start)`."""

    signal_kind: RegimeSignalKind
    instrument: str
    regime_classification: RegimeClassification
    previous_classification: RegimeClassification | None
    confidence: Decimal
    window_start: datetime
    window_end: datetime
    signal_id: str
    statement: str


def _signal(
    *,
    signal_kind: RegimeSignalKind,
    window: RegimeWindow,
    result: ClassificationResult,
    previous: RegimeClassification | None,
    statement: str,
) -> RegimeSignal:
    return RegimeSignal(
        signal_kind=signal_kind,
        instrument=window.instrument,
        regime_classification=result.regime_classification,
        previous_classification=previous,
        confidence=result.confidence,
        window_start=window.window_start,
        window_end=window.window_end,
        signal_id=derive_regime_signal_id(
            instrument=window.instrument,
            regime_classification=result.regime_classification,
            window_start=window.window_start.isoformat(),
            window_end=window.window_end.isoformat(),
        ),
        statement=statement,
    )


def classify_window(
    window: RegimeWindow, *, params: RegimeParameters | None = None
) -> ClassificationResult:
    """`docs/76` §9. A thin, named wrapper over
    `analytics.regime.classify_market_state` -- exists so every caller
    in this package classifies a `RegimeWindow` the same way.
    `params` defaults to `None`, resolved to `RegimeParameters()`
    inside the function body -- the identical "no mutable default
    argument" discipline `analytics.regime.runner` itself follows,
    never a function-call default (Ruff B008)."""
    return classify_market_state(window.series, params=params or RegimeParameters())


def discover_regime_signals(
    windows: tuple[RegimeWindow, ...],
    *,
    params: RegimeParameters | None = None,
    confidence_floor: Decimal = _CONFIDENCE_FLOOR,
) -> tuple[RegimeSignal, ...]:
    """`docs/76` §9. `windows` must already be in ascending
    `window_start` order for one instrument -- the same "validate,
    never re-sort" discipline every other discovery function in this
    package follows. Transitions are detected between consecutive
    windows *of the same instrument*; windows for different instruments
    never produce a transition against each other.

    A window whose classification is undefined (`analytics.regime`
    raises `ValueError` on a zero-variance/flat window, e.g. no returns
    at all) contributes no signal and breaks the transition chain,
    exactly `relationship_discovery.find_correlation`'s identical
    "undefined statistic, no signal" handling of a zero-variance series
    -- never an unhandled exception aborting the whole batch.
    """
    resolved_params = params or RegimeParameters()
    signals: list[RegimeSignal] = []
    previous_classification: RegimeClassification | None = None
    previous_instrument: str | None = None
    for raw_window in windows:
        window = validate_regime_window(raw_window)
        if len(window.series) < resolved_params.min_observations:
            previous_classification, previous_instrument = None, window.instrument
            continue
        try:
            result = classify_window(window, params=resolved_params)
        except ValueError:
            previous_classification, previous_instrument = None, window.instrument
            continue
        if result.confidence >= confidence_floor:
            signals.append(
                _signal(
                    signal_kind="regime_state",
                    window=window,
                    result=result,
                    previous=None,
                    statement=(
                        f"{window.instrument} was observed in a {result.regime_classification} "
                        f"regime with confidence {result.confidence}."
                    ),
                )
            )
        if (
            previous_instrument == window.instrument
            and previous_classification is not None
            and previous_classification != result.regime_classification
        ):
            signals.append(
                _signal(
                    signal_kind="regime_transition",
                    window=window,
                    result=result,
                    previous=previous_classification,
                    statement=(
                        f"{window.instrument} was observed transitioning from "
                        f"{previous_classification} to {result.regime_classification}."
                    ),
                )
            )
        previous_classification, previous_instrument = (
            result.regime_classification,
            window.instrument,
        )
    return tuple(sorted(signals))


def regime_signals_of_kind(
    signals: tuple[RegimeSignal, ...], *, kind: RegimeSignalKind
) -> tuple[RegimeSignal, ...]:
    """`docs/76` §9."""
    return tuple(s for s in signals if s.signal_kind == kind)
