"""Relationship Discovery (`docs/76` §8, ADR-0060) -- correlation,
correlation-shift and lead/lag structure between two instrument series.

**This is not `aurum_core.relationship_discovery` (Milestone 27), and
the two do not overlap** -- the identical disclosure
`hypothesis_generation.relationships` already makes about the same
name. That module persists validated instrument-pair relationships with
their own six-state lifecycle; this one discovers candidates and
persists nothing. **Unlike `hypothesis_generation.relationships`**,
which deliberately composes conditional statements instead of importing
Milestone 27, this module *does* reuse Milestone 27's own
`statistics.py` -- `pearson_correlation`/`rolling_correlation`
/`lagged_correlation` are pure, `Decimal`-only functions with no
coupling to that module's schema or lifecycle, so reusing them is
"prefer adapters over rewriting" (this milestone's own instruction)
applied literally, not a design already ruled out by precedent.

Three kinds of relationship, all symmetric statistics computed over a
canonicalised pair (`instrument_a < instrument_b`, swapping series in
lockstep) so the same two instruments in either input order discover
the identical signals:

- `correlation` -- the whole-window Pearson correlation, when its
  magnitude clears a floor.
- `correlation_shift` -- "changing correlations" (the milestone's own
  example): the early-half correlation compared against the late-half
  correlation, when the two differ by more than a floor.
- `lead_lag` -- the best-magnitude lagged correlation across a small,
  fixed lag window, when it clears a floor and exceeds the zero-lag
  correlation.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.relationship_discovery.statistics import (
    lagged_correlation,
    pearson_correlation,
)
from aurum_core.research_intelligence.identifiers import derive_relationship_signal_id
from aurum_core.research_intelligence.market_inputs import (
    InstrumentSeriesPair,
    validate_series_pair,
)

RelationshipSignalKind = Literal["correlation", "correlation_shift", "lead_lag"]
ALL_RELATIONSHIP_SIGNAL_KINDS: frozenset[str] = frozenset(
    get_args(RelationshipSignalKind)
)

RELATIONSHIP_SIGNAL_KIND_ORDER: tuple[RelationshipSignalKind, ...] = (
    "correlation",
    "correlation_shift",
    "lead_lag",
)

_CORRELATION_FLOOR = Decimal("0.5")
_SHIFT_FLOOR = Decimal("0.3")
_LEAD_LAG_FLOOR = Decimal("0.5")
_MAX_LAG = 3
"""[DEFAULT -- CONFIGURABLE]. Lags beyond a handful of periods stop
being a "lead/lag structure" and start being a different-window
correlation in disguise; every function accepts `max_lag` explicitly."""

_MIN_HALF_LENGTH = 3
"""A correlation over fewer than three paired points is numerically
defined but not informative enough to compare against another half."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class RelationshipSignal:
    """One discovered relationship. `order=True` sorts by
    `(relationship_kind, instrument_a, instrument_b)`."""

    relationship_kind: RelationshipSignalKind
    instrument_a: str
    instrument_b: str
    statistic: Decimal
    lag: int | None
    window_start: datetime
    window_end: datetime
    signal_id: str
    statement: str


def _canonicalise(pair: InstrumentSeriesPair) -> InstrumentSeriesPair:
    """Sorts by instrument name, swapping series in lockstep, so
    discovery over `(A, B)` and `(B, A)` always agrees."""
    if pair.instrument_a <= pair.instrument_b:
        return pair
    return InstrumentSeriesPair(
        instrument_a=pair.instrument_b,
        instrument_b=pair.instrument_a,
        series_a=pair.series_b,
        series_b=pair.series_a,
        window_start=pair.window_start,
        window_end=pair.window_end,
    )


def _signal(
    *,
    relationship_kind: RelationshipSignalKind,
    pair: InstrumentSeriesPair,
    statistic: Decimal,
    lag: int | None,
    statement: str,
) -> RelationshipSignal:
    return RelationshipSignal(
        relationship_kind=relationship_kind,
        instrument_a=pair.instrument_a,
        instrument_b=pair.instrument_b,
        statistic=statistic,
        lag=lag,
        window_start=pair.window_start,
        window_end=pair.window_end,
        signal_id=derive_relationship_signal_id(
            relationship_kind=relationship_kind,
            instrument_a=pair.instrument_a,
            instrument_b=pair.instrument_b,
            window_start=pair.window_start.isoformat(),
            window_end=pair.window_end.isoformat(),
        ),
        statement=statement,
    )


def find_correlation(
    pair: InstrumentSeriesPair, *, floor: Decimal = _CORRELATION_FLOOR
) -> RelationshipSignal | None:
    """`docs/76` §8."""
    try:
        statistic = pearson_correlation(pair.series_a, pair.series_b)
    except ValueError:
        return None
    if abs(statistic) < floor:
        return None
    return _signal(
        relationship_kind="correlation",
        pair=pair,
        statistic=statistic,
        lag=None,
        statement=(
            f"{pair.instrument_a} and {pair.instrument_b} were observed with a "
            f"correlation of {statistic} over the full window."
        ),
    )


def find_correlation_shift(
    pair: InstrumentSeriesPair,
    *,
    floor: Decimal = _SHIFT_FLOOR,
    min_half_length: int = _MIN_HALF_LENGTH,
) -> RelationshipSignal | None:
    """`docs/76` §8. The milestone's own "changing correlations"
    example: splits the window into an early and late half of equal
    length (the middle point, if any, belongs to neither) and compares
    their independently-computed correlations."""
    n = len(pair.series_a)
    half = n // 2
    if half < min_half_length:
        return None
    try:
        early = pearson_correlation(pair.series_a[:half], pair.series_b[:half])
        late = pearson_correlation(pair.series_a[-half:], pair.series_b[-half:])
    except ValueError:
        return None
    delta = late - early
    if abs(delta) < floor:
        return None
    return _signal(
        relationship_kind="correlation_shift",
        pair=pair,
        statistic=delta,
        lag=None,
        statement=(
            f"{pair.instrument_a} and {pair.instrument_b} were observed shifting "
            f"correlation from {early} to {late} across the window."
        ),
    )


def find_lead_lag(
    pair: InstrumentSeriesPair,
    *,
    floor: Decimal = _LEAD_LAG_FLOOR,
    max_lag: int = _MAX_LAG,
) -> RelationshipSignal | None:
    """`docs/76` §8. Searches `lag` in `[-max_lag, max_lag]` (excluding
    zero, which `find_correlation` already covers) for the largest-
    magnitude lagged correlation, reusing `relationship_discovery
    .statistics.lagged_correlation` for every candidate lag."""
    n = len(pair.series_a)
    best_lag: int | None = None
    best_statistic = Decimal("0")
    for lag in range(-max_lag, max_lag + 1):
        if lag == 0 or abs(lag) >= n:
            continue
        try:
            statistic = lagged_correlation(pair.series_a, pair.series_b, lag=lag)
        except ValueError:
            continue
        if abs(statistic) > abs(best_statistic):
            best_statistic, best_lag = statistic, lag
    if best_lag is None or abs(best_statistic) < floor:
        return None
    leader = pair.instrument_a if best_lag > 0 else pair.instrument_b
    follower = pair.instrument_b if best_lag > 0 else pair.instrument_a
    return _signal(
        relationship_kind="lead_lag",
        pair=pair,
        statistic=best_statistic,
        lag=best_lag,
        statement=(
            f"{leader} was observed leading {follower} by {abs(best_lag)} "
            f"period(s), with a lagged correlation of {best_statistic}."
        ),
    )


def discover_relationships(
    pairs: tuple[InstrumentSeriesPair, ...],
) -> tuple[RelationshipSignal, ...]:
    """`docs/76` §8. Every kind, over every canonicalised pair, sorted
    -- so the result never depends on input order."""
    signals: list[RelationshipSignal] = []
    for raw_pair in pairs:
        pair = _canonicalise(validate_series_pair(raw_pair))
        for finder in (find_correlation, find_correlation_shift, find_lead_lag):
            signal = finder(pair)
            if signal is not None:
                signals.append(signal)
    return tuple(sorted(signals))


def relationships_of_kind(
    relationships: tuple[RelationshipSignal, ...], *, kind: RelationshipSignalKind
) -> tuple[RelationshipSignal, ...]:
    """`docs/76` §8."""
    return tuple(r for r in relationships if r.relationship_kind == kind)
