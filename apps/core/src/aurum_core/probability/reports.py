"""Deterministic probability reports (Milestone 18 "REPORTS" and
"CONDITIONAL PROBABILITIES"). Every function here is a pure reduction
over an already-supplied `EdgeObservation` list — no recommendation, no
AI-generated opinion, structured data only, mirroring `edge.reports`'
own "No recommendations. Only observations." discipline exactly.

**Conditional-probability reports** (`compute_*_probability_report`)
group observations via `probability.filters` and call `probability.
engine.estimate_probability` once per group — the task brief's own
list, exactly eight dimensions: Strategy, Regime, Session, Weekday,
ORB Type, Confidence Bucket, Risk Profile, Time Window.

**Ranking reports** (`find_*`) answer the task brief's eight named
questions ("highest/lowest probability setups", "strongest/weakest
statistical edge", "largest calibration errors", "largest confidence
changes", "most/least stable strategies") by sorting already-computed
estimates — never a second, independent computation of the same
figure.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge import (
    DEFAULT_BUCKET_COUNT,
    EdgeObservation,
    compute_confidence_drift,
    compute_edge_stability_score,
)
from aurum_core.probability.engine import estimate_probability
from aurum_core.probability.filters import (
    DEFAULT_TIME_WINDOW_COUNT,
    group_by_confidence_bucket,
    group_by_orb_variant,
    group_by_regime,
    group_by_risk_profile,
    group_by_session,
    group_by_strategy,
    group_by_time_window,
    group_by_weekday,
)
from aurum_core.probability.models import (
    GroupedProbability,
    ProbabilityEstimate,
    RankedGroup,
)

DEFAULT_TOP_N = 5
"""[RESEARCH DEFAULT — UNVALIDATED]. A small, round, disclosed default
for every `find_*` ranking function's `top_n` — mirrors `edge.
reports.MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY`'s own "disclosed,
deliberately conservative" convention, not a value derived from any
observed distribution."""


def _grouped(
    groups: dict[str, list[EdgeObservation]],
) -> tuple[GroupedProbability, ...]:
    return tuple(
        GroupedProbability(group_label=label, estimate=estimate_probability(group))
        for label, group in sorted(groups.items())
    )


def compute_strategy_probability_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_strategy(observations))


def compute_regime_probability_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_regime(observations))


def compute_session_probability_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_session(observations))


def compute_weekday_probability_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_weekday(observations))


def compute_orb_type_probability_report(
    observations: list[EdgeObservation],
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_orb_variant(observations))


def compute_confidence_bucket_probability_report(
    observations: list[EdgeObservation],
    *,
    bucket_count: int = DEFAULT_BUCKET_COUNT,
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_confidence_bucket(observations, bucket_count=bucket_count))


def compute_risk_profile_probability_report(
    observations: list[EdgeObservation],
    *,
    risk_profile_of: Callable[[EdgeObservation], str | None] | None = None,
) -> tuple[GroupedProbability, ...]:
    """See `probability.filters.group_by_risk_profile`'s own honesty
    note: without a caller-supplied `risk_profile_of` resolver, every
    observation groups under `"unknown"` — this dimension has no real
    conditioning data on `EdgeObservation` today."""
    return _grouped(
        group_by_risk_profile(observations, risk_profile_of=risk_profile_of)
    )


def compute_time_window_probability_report(
    observations: list[EdgeObservation],
    *,
    window_count: int = DEFAULT_TIME_WINDOW_COUNT,
) -> tuple[GroupedProbability, ...]:
    return _grouped(group_by_time_window(observations, window_count=window_count))


def _rank(
    grouped: tuple[GroupedProbability, ...],
    *,
    key: Callable[[ProbabilityEstimate], Decimal | None],
    top_n: int,
    descending: bool,
) -> tuple[RankedGroup, ...]:
    """The one generic sort every `find_*` ranking function below
    calls — never a second, independently-written sort comparator that
    could silently diverge in tie-breaking or `None` handling. `None`
    rank values (an ungraded/insufficient-sample estimate) are always
    excluded, never sorted as if they were zero or negative infinity —
    a missing value is not evidence of a low or high rank."""
    ranked = [
        RankedGroup(
            group_label=g.group_label, estimate=g.estimate, rank_value=key(g.estimate)
        )
        for g in grouped
        if key(g.estimate) is not None
    ]
    ranked.sort(key=lambda r: r.rank_value, reverse=descending)  # type: ignore[arg-type,return-value]
    return tuple(ranked[:top_n])


def find_highest_probability_setups(
    grouped: tuple[GroupedProbability, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedGroup, ...]:
    return _rank(grouped, key=lambda e: e.win_probability, top_n=top_n, descending=True)


def find_lowest_probability_setups(
    grouped: tuple[GroupedProbability, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedGroup, ...]:
    return _rank(
        grouped, key=lambda e: e.win_probability, top_n=top_n, descending=False
    )


def find_strongest_edge(
    grouped: tuple[GroupedProbability, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedGroup, ...]:
    return _rank(
        grouped, key=lambda e: e.expected_r_multiple, top_n=top_n, descending=True
    )


def find_weakest_edge(
    grouped: tuple[GroupedProbability, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedGroup, ...]:
    return _rank(
        grouped, key=lambda e: e.expected_r_multiple, top_n=top_n, descending=False
    )


def find_largest_calibration_errors(
    grouped: tuple[GroupedProbability, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedGroup, ...]:
    return _rank(
        grouped, key=lambda e: e.calibration_error, top_n=top_n, descending=True
    )


def _chronological_halves(
    observations: list[EdgeObservation],
) -> tuple[list[EdgeObservation], list[EdgeObservation]]:
    """Identical midpoint split to `edge.reports.
    generate_calibration_trend_report` — `observations` are already in
    `recorded_at`/insertion order (`edge.observations.
    list_edge_observations`'s own guarantee)."""
    midpoint = len(observations) // 2
    return observations[:midpoint], observations[midpoint:]


def find_largest_confidence_changes(
    observations: list[EdgeObservation], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedGroup, ...]:
    """ "Largest confidence changes" — per `strategy_id`, the
    chronological-half-split change in stated-confidence dispersion
    (`edge.compute_confidence_drift`, unchanged, reused directly), not
    a new drift statistic. Ranked by the drift's absolute magnitude —
    a large *narrowing* of confidence is exactly as notable as a large
    *widening*."""
    groups = group_by_strategy(observations)
    ranked: list[RankedGroup] = []
    for label, group in sorted(groups.items()):
        earlier, later = _chronological_halves(group)
        drift = compute_confidence_drift(
            earlier_observations=earlier, later_observations=later
        )
        if drift.delta is None:
            continue
        ranked.append(
            RankedGroup(
                group_label=label,
                estimate=estimate_probability(group),
                rank_value=abs(drift.delta),
            )
        )
    ranked.sort(key=lambda r: r.rank_value, reverse=True)  # type: ignore[arg-type,return-value]
    return tuple(ranked[:top_n])


def _stability_ranking(
    observations: list[EdgeObservation],
    *,
    top_n: int,
    fold_count: int,
    descending: bool,
) -> tuple[RankedGroup, ...]:
    groups = group_by_strategy(observations)
    ranked: list[RankedGroup] = []
    for label, group in sorted(groups.items()):
        score = compute_edge_stability_score(group, fold_count=fold_count)
        if score is None:
            continue
        ranked.append(
            RankedGroup(
                group_label=label,
                estimate=estimate_probability(group),
                rank_value=score,
            )
        )
    ranked.sort(key=lambda r: r.rank_value, reverse=descending)  # type: ignore[arg-type,return-value]
    return tuple(ranked[:top_n])


def find_most_stable_strategies(
    observations: list[EdgeObservation],
    *,
    top_n: int = DEFAULT_TOP_N,
    fold_count: int = 4,
) -> tuple[RankedGroup, ...]:
    """ "Most stable strategies" — per `strategy_id`, `edge.
    compute_edge_stability_score` (unchanged, reused directly), ranked
    descending."""
    return _stability_ranking(
        observations, top_n=top_n, fold_count=fold_count, descending=True
    )


def find_least_stable_strategies(
    observations: list[EdgeObservation],
    *,
    top_n: int = DEFAULT_TOP_N,
    fold_count: int = 4,
) -> tuple[RankedGroup, ...]:
    return _stability_ranking(
        observations, top_n=top_n, fold_count=fold_count, descending=False
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProbabilityReport:
    """Assembles every report this module produces into one immutable
    document — mirrors `edge.reports.EdgeReport`'s own "one call
    assembles everything already computed elsewhere in this package"
    shape."""

    overall: ProbabilityEstimate
    strategy_dependency: tuple[GroupedProbability, ...]
    regime_dependency: tuple[GroupedProbability, ...]
    session_dependency: tuple[GroupedProbability, ...]
    weekday_dependency: tuple[GroupedProbability, ...]
    orb_type_dependency: tuple[GroupedProbability, ...]
    confidence_bucket_dependency: tuple[GroupedProbability, ...]
    risk_profile_dependency: tuple[GroupedProbability, ...]
    time_window_dependency: tuple[GroupedProbability, ...]
    highest_probability_setups: tuple[RankedGroup, ...]
    lowest_probability_setups: tuple[RankedGroup, ...]
    strongest_edge: tuple[RankedGroup, ...]
    weakest_edge: tuple[RankedGroup, ...]
    largest_calibration_errors: tuple[RankedGroup, ...]
    largest_confidence_changes: tuple[RankedGroup, ...]
    most_stable_strategies: tuple[RankedGroup, ...]
    least_stable_strategies: tuple[RankedGroup, ...]


def generate_probability_report(
    observations: list[EdgeObservation],
    *,
    top_n: int = DEFAULT_TOP_N,
    decay_fold_count: int = 4,
    risk_profile_of: Callable[[EdgeObservation], str | None] | None = None,
) -> ProbabilityReport:
    """The task brief's "setups" ranking questions (highest/lowest
    probability, strongest/weakest edge, largest calibration errors)
    are computed over `strategy_dependency` — this module's own,
    disclosed reading of "setup" as "one strategy's aggregate
    configuration," consistent with how `edge`/`research`/`paper`
    already use `strategy_id` as their own primary grouping unit
    everywhere a single ranking axis is needed. A caller wanting a
    `setup_type`-scoped ranking instead builds their own
    `tuple[GroupedProbability, ...]` from `probability.filters.
    group_by_setup_type` the same way `compute_strategy_probability_
    report` builds its own, then passes it to any `find_*` function
    directly."""
    strategy_dependency = compute_strategy_probability_report(observations)
    return ProbabilityReport(
        overall=estimate_probability(observations),
        strategy_dependency=strategy_dependency,
        regime_dependency=compute_regime_probability_report(observations),
        session_dependency=compute_session_probability_report(observations),
        weekday_dependency=compute_weekday_probability_report(observations),
        orb_type_dependency=compute_orb_type_probability_report(observations),
        confidence_bucket_dependency=compute_confidence_bucket_probability_report(
            observations
        ),
        risk_profile_dependency=compute_risk_profile_probability_report(
            observations, risk_profile_of=risk_profile_of
        ),
        time_window_dependency=compute_time_window_probability_report(observations),
        highest_probability_setups=find_highest_probability_setups(
            strategy_dependency, top_n=top_n
        ),
        lowest_probability_setups=find_lowest_probability_setups(
            strategy_dependency, top_n=top_n
        ),
        strongest_edge=find_strongest_edge(strategy_dependency, top_n=top_n),
        weakest_edge=find_weakest_edge(strategy_dependency, top_n=top_n),
        largest_calibration_errors=find_largest_calibration_errors(
            strategy_dependency, top_n=top_n
        ),
        largest_confidence_changes=find_largest_confidence_changes(
            observations, top_n=top_n
        ),
        most_stable_strategies=find_most_stable_strategies(
            observations, top_n=top_n, fold_count=decay_fold_count
        ),
        least_stable_strategies=find_least_stable_strategies(
            observations, top_n=top_n, fold_count=decay_fold_count
        ),
    )
