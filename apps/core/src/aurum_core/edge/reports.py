"""Deterministic edge observation reports (Milestone 16 "EDGE REPORTS").

Every function here answers exactly one of the task brief's named
questions ("How strong is the edge? How stable is the edge? How large
is the sample? Is calibration improving? Is confidence justified? Is
the edge regime/session/weekday dependent? Does edge decay over time?")
with **structured data only** — no verdict, no recommendation, no
pass/fail judgement anywhere in this module (task brief: "No
recommendations. Only observations."). Any conclusion drawn from a
report is a human researcher's job, exactly the same "descriptive, not
a verdict" discipline `research.metrics.ResearchMetrics` and `challenger.
comparison.ComparisonReport` already established for their own output
shapes.

"Robustness Score" and "Edge Stability Score" live here, not in `edge.
metrics`, because both require more than one flat observation list to
mean anything: Robustness Score needs the regime/session/weekday
breakdowns this module already builds; Edge Stability Score needs the
chronological folds this module's decay report already builds.
Computing either in `edge.metrics` would mean duplicating this module's
own grouping logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge.calibration import (
    CalibrationReport,
    ProbabilityDrift,
    compute_probability_drift,
    generate_calibration_report,
)
from aurum_core.edge.metrics import (
    EdgeMetrics,
    compute_expectancy,
    generate_edge_metrics,
)
from aurum_core.edge.observations import EdgeObservation

MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY = 5
"""[RESEARCH DEFAULT — UNVALIDATED]. A regime/session/weekday/fold
group with fewer resolved trades than this is still reported (every
group is; see `GroupedEdgeMetrics`/`FoldMetrics` below), but is excluded
from `Robustness Score`/`Edge Stability Score`'s own aggregate
denominator — a two-trade group's sign is not meaningful evidence of
anything, and including it would let a single lucky/unlucky pair swing
an aggregate score. A small, disclosed, deliberately looser threshold
than `edge.metrics.MIN_SAMPLE_SIZE_FOR_EDGE_METRICS` (30): this gate
only needs enough trades for a directional sign to be worth counting at
all, not enough for the metric values themselves to be trusted —
`GroupedEdgeMetrics.metrics`/`FoldMetrics.metrics` still report `None`
for anything below their own proper minimums regardless."""


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupedEdgeMetrics:
    group_label: str
    metrics: EdgeMetrics


def _grouped_metrics(
    groups: dict[str, list[EdgeObservation]],
) -> tuple[GroupedEdgeMetrics, ...]:
    return tuple(
        GroupedEdgeMetrics(group_label=label, metrics=generate_edge_metrics(group))
        for label, group in sorted(groups.items())
    )


def compute_regime_dependency_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedEdgeMetrics, ...]:
    """ "Is the edge regime dependent?" — `EdgeMetrics` computed
    independently per `market_regime` label. A trade with no recorded
    regime is grouped under `"unknown"`, never silently dropped — the
    identical "unknown, not discarded" rule `research.metrics.
    compute_regime_breakdown` already established."""
    groups: dict[str, list[EdgeObservation]] = {}
    for o in observations:
        groups.setdefault(o.market_regime or "unknown", []).append(o)
    return _grouped_metrics(groups)


def compute_session_dependency_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedEdgeMetrics, ...]:
    """ "Is the edge session dependent?" — `EdgeMetrics` computed
    independently per `session` label (always present, per
    `EdgeObservation`'s own required field)."""
    groups: dict[str, list[EdgeObservation]] = {}
    for o in observations:
        groups.setdefault(o.session, []).append(o)
    return _grouped_metrics(groups)


def compute_weekday_dependency_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedEdgeMetrics, ...]:
    """ "Is the edge weekday dependent?" — `EdgeMetrics` computed
    independently per ISO weekday (`"1"`=Monday ... `"7"`=Sunday, UTC —
    matching `EdgeObservation.day_of_week`'s own documented convention).
    Label is the weekday number as a string, not a name: stable, and
    sorts correctly as text (`_grouped_metrics` sorts by label)."""
    groups: dict[str, list[EdgeObservation]] = {}
    for o in observations:
        groups.setdefault(str(o.day_of_week), []).append(o)
    return _grouped_metrics(groups)


def compute_robustness_score(
    observations: list[EdgeObservation],
) -> Decimal | None:
    """This module's own definition: across the regime, session, and
    weekday dependency reports, the fraction of *qualifying* groups
    (at least `MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY` resolved trades)
    whose expectancy is positive, averaged across the dimensions that
    have at least one qualifying group. A score near `1` means the edge
    holds up positive almost everywhere it has been sliced; a score
    near `0` means it is concentrated in a narrow slice (or absent
    everywhere). `None` when no dimension has any qualifying group."""
    dimension_scores: list[Decimal] = []
    for dependency_report in (
        compute_regime_dependency_report(observations),
        compute_session_dependency_report(observations),
        compute_weekday_dependency_report(observations),
    ):
        qualifying = [
            g
            for g in dependency_report
            if g.metrics.resolved_count >= MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
        ]
        if not qualifying:
            continue
        positive = sum(
            1
            for g in qualifying
            if g.metrics.expectancy is not None and g.metrics.expectancy > 0
        )
        dimension_scores.append(Decimal(positive) / Decimal(len(qualifying)))
    if not dimension_scores:
        return None
    return sum(dimension_scores, Decimal(0)) / Decimal(len(dimension_scores))


@dataclass(frozen=True, slots=True, kw_only=True)
class FoldMetrics:
    fold_index: int
    """`0` is the earliest chronological fold."""
    metrics: EdgeMetrics


def compute_edge_decay_report(
    observations: list[EdgeObservation],
    *,
    fold_count: int = 4,
) -> tuple[FoldMetrics, ...]:
    """ "Does edge decay over time?" — splits `observations` (already in
    `recorded_at`/insertion order per `edge.observations.
    list_edge_observations`) into `fold_count` equal-length chronological
    folds and computes `EdgeMetrics` independently per fold. **No trend
    line is fitted** — that would be a predictive model, prohibited by
    the task brief's "No probabilistic randomness... No machine
    learning"; a researcher reads the fold sequence and judges decay
    themselves ("No recommendations. Only observations.")."""
    if fold_count < 1:
        raise ValueError("fold_count must be >= 1")
    if not observations:
        return tuple(
            FoldMetrics(fold_index=i, metrics=generate_edge_metrics([]))
            for i in range(fold_count)
        )
    fold_size = len(observations) / fold_count
    folds: list[FoldMetrics] = []
    for i in range(fold_count):
        start = int(i * fold_size)
        end = int((i + 1) * fold_size) if i < fold_count - 1 else len(observations)
        folds.append(
            FoldMetrics(
                fold_index=i, metrics=generate_edge_metrics(observations[start:end])
            )
        )
    return tuple(folds)


def compute_edge_stability_score(
    observations: list[EdgeObservation],
    *,
    fold_count: int = 4,
) -> Decimal | None:
    """This module's own definition: across `compute_edge_decay_report`'s
    folds, the fraction of *qualifying* folds (at least
    `MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY` resolved trades) whose
    expectancy sign matches the whole-sample expectancy's sign. A score
    of `1` means the edge's direction never flips across time; a lower
    score means it does. `None` when the whole-sample expectancy itself
    is `None`, or when no fold qualifies."""
    overall_expectancy = compute_expectancy(observations)
    if overall_expectancy is None or overall_expectancy == 0:
        return None
    overall_positive = overall_expectancy > 0
    folds = compute_edge_decay_report(observations, fold_count=fold_count)
    qualifying = [
        f
        for f in folds
        if f.metrics.resolved_count >= MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    ]
    if not qualifying:
        return None
    matching = sum(
        1
        for f in qualifying
        if f.metrics.expectancy is not None
        and (f.metrics.expectancy > 0) == overall_positive
    )
    return Decimal(matching) / Decimal(len(qualifying))


def generate_calibration_trend_report(
    observations: list[EdgeObservation],
) -> ProbabilityDrift:
    """ "Is calibration improving?" — splits `observations` chronologically
    in half (earlier/later) and reports `edge.calibration.
    compute_probability_drift` between them. The caller reads the
    resulting delta; this function draws no conclusion about whether
    the direction of drift is "improving" or "worsening" (that framing
    itself would be a judgement, not an observation)."""
    midpoint = len(observations) // 2
    return compute_probability_drift(
        earlier_observations=observations[:midpoint],
        later_observations=observations[midpoint:],
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeReport:
    sample_count: int
    metrics: EdgeMetrics
    calibration: CalibrationReport
    regime_dependency: tuple[GroupedEdgeMetrics, ...]
    session_dependency: tuple[GroupedEdgeMetrics, ...]
    weekday_dependency: tuple[GroupedEdgeMetrics, ...]
    decay: tuple[FoldMetrics, ...]
    calibration_trend: ProbabilityDrift
    robustness_score: Decimal | None
    edge_stability_score: Decimal | None


def generate_edge_report(
    observations: list[EdgeObservation],
    *,
    decay_fold_count: int = 4,
) -> EdgeReport:
    """Assembles every report this module produces into one immutable
    document — the single entry point a research script or a future
    dashboard consumer needs, mirroring `research.reports.
    generate_family_validation_report`'s own "one call assembles
    everything already computed elsewhere in this package" shape."""
    return EdgeReport(
        sample_count=len(observations),
        metrics=generate_edge_metrics(observations),
        calibration=generate_calibration_report(observations),
        regime_dependency=compute_regime_dependency_report(observations),
        session_dependency=compute_session_dependency_report(observations),
        weekday_dependency=compute_weekday_dependency_report(observations),
        decay=compute_edge_decay_report(observations, fold_count=decay_fold_count),
        calibration_trend=generate_calibration_trend_report(observations),
        robustness_score=compute_robustness_score(observations),
        edge_stability_score=compute_edge_stability_score(
            observations, fold_count=decay_fold_count
        ),
    )
