"""Pattern Discovery (`docs/76` §7, ADR-0060) -- statistically notable
runs in an already-computed `feature_mining` feature series.

**Every computation is reused from `feature_mining`, never
reimplemented.** A pattern here is a run of `feature_mining.statistics
.zscore`-classified values that stays on one side of a fixed threshold
for at least `MIN_SUPPORT` consecutive, chronologically ordered
evaluation points -- the milestone's own six examples (momentum
clusters, mean reversion clusters, liquidity events, auction behaviour,
volatility transitions, volume profile behaviour) map onto
`feature_mining`'s own five categories almost one-to-one (`momentum`,
`liquidity`, `market_structure`, `volatility`, `volume`); `momentum`
alone produces two pattern kinds (a persistent run, and the reversal
immediately following one), since "mean reversion" is a claim about
what happens *after* a momentum cluster, not a separate feature
category.

**"Do not determine profitability. Only discover"** is enforced the
same way `hypothesis_generation.patterns` enforces "never claim
causation": no `statement` this module renders contains a trading verb
("buy", "sell", "enter", "signal") -- a regression test greps every
statement this module can produce for a banned vocabulary.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import pairwise
from typing import Literal, get_args

from aurum_core.feature_mining import (
    Feature,
    FeatureCategory,
    FeatureComputationContext,
    compute_feature,
    get_registry,
)
from aurum_core.feature_mining.statistics import rolling_mean, rolling_stdev, zscore
from aurum_core.research_intelligence.identifiers import derive_pattern_signal_id

PatternKind = Literal[
    "momentum_cluster",
    "mean_reversion_cluster",
    "volatility_transition",
    "liquidity_event",
    "volume_profile_signal",
    "auction_behaviour",
]
ALL_PATTERN_KINDS: frozenset[str] = frozenset(get_args(PatternKind))

PATTERN_KIND_ORDER: tuple[PatternKind, ...] = (
    "momentum_cluster",
    "mean_reversion_cluster",
    "volatility_transition",
    "liquidity_event",
    "volume_profile_signal",
    "auction_behaviour",
)

_RUN_KIND_BY_CATEGORY: dict[FeatureCategory, PatternKind] = {
    "momentum": "momentum_cluster",
    "volatility": "volatility_transition",
    "liquidity": "liquidity_event",
    "volume": "volume_profile_signal",
    "market_structure": "auction_behaviour",
}
"""The one run-kind each category produces directly. `momentum` also
produces `mean_reversion_cluster` via `_find_reversals`, layered on top
of its own runs rather than listed here."""

MIN_SUPPORT = 3
"""A run needs at least three consecutive same-direction points. Two
points on the same side of a threshold is exactly what a threshold
being crossed once looks like; three is the smallest run that could not
be a single crossing (module docstring)."""

_Z_THRESHOLD = Decimal("1")
"""[DEFAULT -- CONFIGURABLE]. A point classifies as `high`/`low` when
its z-score against the clean series magnitude is at least this large.
Every discovery function accepts `z_threshold` explicitly; this is only
the value callers get if they do not override it."""

Direction = Literal["high", "low"]


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class PatternSignal:
    """One discovered run. `order=True` sorts by
    `(pattern_kind, instrument, feature_id, window_start)`."""

    pattern_kind: PatternKind
    category: FeatureCategory
    feature_id: str
    instrument: str
    direction: Direction
    support_count: int
    window_start: datetime
    window_end: datetime
    signal_id: str
    statement: str


@dataclass(frozen=True, slots=True)
class _ClassifiedPoint:
    evaluation_time: datetime
    value: Decimal
    label: Direction | None


def _classify_series(
    contexts: tuple[FeatureComputationContext, ...],
    *,
    feature: Feature,
    z_threshold: Decimal,
) -> tuple[_ClassifiedPoint, ...]:
    """One `(evaluation_time, value, label)` per context with a
    non-`None` feature value, in the order `contexts` was given.
    `label` is `None` when the point's z-score cannot be classified
    (fewer than two clean points, or a constant series)."""
    raw: list[tuple[datetime, Decimal]] = []
    for context in contexts:
        result = compute_feature(
            feature_id=feature.metadata.feature_id,
            version=feature.metadata.version,
            context=context,
        )
        if result.value is not None:
            raw.append((context.evaluation_time, result.value))
    values = tuple(value for _time, value in raw)
    mean = rolling_mean(values)
    stdev = rolling_stdev(values)
    points: list[_ClassifiedPoint] = []
    for evaluation_time, value in raw:
        label: Direction | None = None
        if mean is not None and stdev is not None:
            score = zscore(value, mean=mean, stdev=stdev)
            if score is not None:
                if score >= z_threshold:
                    label = "high"
                elif score <= -z_threshold:
                    label = "low"
        points.append(
            _ClassifiedPoint(evaluation_time=evaluation_time, value=value, label=label)
        )
    return tuple(points)


def _find_runs(
    points: tuple[_ClassifiedPoint, ...], *, min_support: int
) -> list[tuple[Direction, list[_ClassifiedPoint]]]:
    """Maximal consecutive runs of one non-`None` label, each at least
    `min_support` long, in the order they occur."""
    runs: list[tuple[Direction, list[_ClassifiedPoint]]] = []
    current_label: Direction | None = None
    current_run: list[_ClassifiedPoint] = []
    for point in points:
        if point.label is not None and point.label == current_label:
            current_run.append(point)
            continue
        if current_label is not None and len(current_run) >= min_support:
            runs.append((current_label, current_run))
        current_label = point.label
        current_run = [point] if point.label is not None else []
    if current_label is not None and len(current_run) >= min_support:
        runs.append((current_label, current_run))
    return runs


def _pattern(
    *,
    pattern_kind: PatternKind,
    category: FeatureCategory,
    feature_id: str,
    instrument: str,
    direction: Direction,
    run: list[_ClassifiedPoint],
    statement: str,
) -> PatternSignal:
    return PatternSignal(
        pattern_kind=pattern_kind,
        category=category,
        feature_id=feature_id,
        instrument=instrument,
        direction=direction,
        support_count=len(run),
        window_start=run[0].evaluation_time,
        window_end=run[-1].evaluation_time,
        signal_id=derive_pattern_signal_id(
            pattern_kind=pattern_kind,
            category=category,
            instrument=instrument,
            window_start=run[0].evaluation_time.isoformat(),
            window_end=run[-1].evaluation_time.isoformat(),
        ),
        statement=statement,
    )


def discover_patterns(
    contexts: tuple[FeatureComputationContext, ...],
    *,
    category: FeatureCategory,
    instrument: str,
    min_support: int = MIN_SUPPORT,
    z_threshold: Decimal = _Z_THRESHOLD,
) -> tuple[PatternSignal, ...]:
    """`docs/76` §7. `contexts` must already be in ascending
    `evaluation_time` order -- this function does not re-sort them, the
    same "validate, never repair" discipline `feature_mining
    .FeatureComputationContext` itself documents for `bars`.

    Every registered feature in `category` is evaluated independently;
    the result is every run found across every one of them, sorted.
    """
    if category not in _RUN_KIND_BY_CATEGORY:
        return ()
    run_kind = _RUN_KIND_BY_CATEGORY[category]
    signals: list[PatternSignal] = []
    for feature in get_registry().list_features(category=category):
        points = _classify_series(contexts, feature=feature, z_threshold=z_threshold)
        for direction, run in _find_runs(points, min_support=min_support):
            signals.append(
                _pattern(
                    pattern_kind=run_kind,
                    category=category,
                    feature_id=feature.metadata.feature_id,
                    instrument=instrument,
                    direction=direction,
                    run=run,
                    statement=(
                        f"{feature.metadata.feature_id} was observed {direction} "
                        f"relative to its own recent distribution for {len(run)} "
                        f"consecutive evaluation(s) on {instrument}."
                    ),
                )
            )
        if category == "momentum":
            signals.extend(
                _find_reversals(
                    points,
                    feature_id=feature.metadata.feature_id,
                    instrument=instrument,
                    min_support=min_support,
                )
            )
    return tuple(sorted(signals))


def _find_reversals(
    points: tuple[_ClassifiedPoint, ...],
    *,
    feature_id: str,
    instrument: str,
    min_support: int,
) -> tuple[PatternSignal, ...]:
    """`docs/76` §7. A mean-reversion cluster is a momentum run
    immediately followed by at least `min_support` points of the
    opposite label -- the reversal itself, not the run that preceded it.
    Never claims the reversal was *caused by* the run (module
    docstring)."""
    runs = _find_runs(points, min_support=min_support)
    if len(runs) < 2:
        return ()
    signals: list[PatternSignal] = []
    for (label_a, _run_a), (label_b, run_b) in pairwise(runs):
        if label_a != label_b:
            signals.append(
                _pattern(
                    pattern_kind="mean_reversion_cluster",
                    category="momentum",
                    feature_id=feature_id,
                    instrument=instrument,
                    direction=label_b,
                    run=run_b,
                    statement=(
                        f"{feature_id} reversed to {label_b} for {len(run_b)} "
                        f"consecutive evaluation(s) on {instrument}, following an "
                        f"opposite-direction run."
                    ),
                )
            )
    return tuple(signals)


def patterns_of_kind(
    patterns: tuple[PatternSignal, ...], *, kind: PatternKind
) -> tuple[PatternSignal, ...]:
    """`docs/76` §7."""
    return tuple(p for p in patterns if p.pattern_kind == kind)
