"""Milestone 68 — Regime Threshold Validation: a purely descriptive
report over already-persisted `RegimeRecord`s (docs/10 §9 step 2's
"run the docs/17 §12 campaign") and, optionally, already-persisted
`TradeResult`s for the same window.

**This is a validation report, not an optimisation tool.** Every
statistic here describes what the existing, unmodified regime
classifier (`intelligence.RegimeEngine`, docs/10) actually produced
against real history — none of it is a verdict, a recommendation, or a
threshold-tuning signal. In particular: a skewed frequency distribution,
a high flip rate, a large `INSUFFICIENT_DATA` fraction, or poor
strategy performance in some regime are all *observations*, not
evidence that any `RP-xx` threshold (docs/10 §4) should change. Reading
this report as "these numbers say regime X's threshold should move" is
a misuse of it — docs/10 §9 step 4 (tightening/replacing a threshold)
is explicitly a separate, later, human decision this module does not
make and is not designed to support.

Reuses `research.metrics.compute_regime_breakdown` (already the correct
per-regime trade-performance primitive) for the strategy-by-regime
section rather than reimplementing it -- this module's only new logic
is regime-history aggregation (frequency, episodes, duration, time
spent, transition matrix, flip rate, confidence/ambiguity), none of
which existed anywhere else in the codebase before Milestone 68 (the
similarly-named `research.opportunity_ranking.monitoring.
compute_regime_distribution` is unrelated: it counts `regime_context`
across current *opportunity rankings*, not raw `RegimeRecord` history).
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import pairwise
from typing import Any

from aurum_contracts import RegimeRecord

from aurum_core.intelligence import list_regime_records
from aurum_core.research.execution import TradeResult
from aurum_core.research.metrics import (
    ResearchMetrics,
    compute_regime_breakdown,
    serialise_metrics,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeEpisode:
    """One maximal run of consecutive evaluations sharing the same
    `regime` label. `start_time`/`end_time` are the first/last
    *evaluation* timestamps in the run (not candle open/close) — a
    single-evaluation episode therefore has `end_time == start_time`
    and a measured span of zero seconds, by definition, not an
    approximation error."""

    regime: str
    start_time: datetime
    end_time: datetime
    evaluation_count: int

    @property
    def duration_seconds(self) -> Decimal:
        return Decimal(str((self.end_time - self.start_time).total_seconds()))


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeValidationReport:
    instrument: str
    window_start: datetime
    window_end: datetime
    evaluation_count: int

    regime_frequency: Mapping[str, int]
    """Count of evaluations classified into each regime label."""
    regime_frequency_fraction: Mapping[str, Decimal]
    """`regime_frequency` normalised to fractions of `evaluation_count`."""

    episodes: tuple[RegimeEpisode, ...]
    episode_count_by_regime: Mapping[str, int]
    average_episode_evaluation_count_by_regime: Mapping[str, Decimal]
    """Mean episode length, in evaluation-count units (cadence-agnostic
    — comparable across instruments/timeframes with different candle
    spacing)."""
    average_episode_duration_seconds_by_regime: Mapping[str, Decimal]
    """Mean episode length, in wall-clock seconds between an episode's
    first and last evaluation. A regime dominated by single-evaluation
    episodes averages towards zero here by construction (see
    `RegimeEpisode.duration_seconds`) even though
    `average_episode_evaluation_count_by_regime` for it is 1 — both
    figures are meaningful together, neither alone."""

    time_spent_seconds_by_regime: Mapping[str, Decimal]
    """Sum of `duration_seconds` across all of a regime's episodes."""
    time_spent_fraction_by_regime: Mapping[str, Decimal]
    """`time_spent_seconds_by_regime` normalised to fractions of the
    sum across all regimes. `{}` when every episode has zero measured
    span (e.g. every evaluation is its own single-evaluation episode)."""

    transition_matrix: Mapping[str, Mapping[str, int]]
    """`transition_matrix[from][to]` = count of consecutive evaluation
    pairs going from regime `from` to regime `to`, over *every*
    consecutive pair (including `from == to`, i.e. "stayed put") — the
    diagonal is what makes this a genuine persistence/stability matrix,
    not just a change log."""
    flip_count: int
    """Count of consecutive evaluation pairs where the regime changed
    (`from != to`) — the off-diagonal sum of `transition_matrix`."""
    flip_rate: Decimal | None
    """`flip_count / (evaluation_count - 1)` — `None` when fewer than 2
    evaluations exist (no consecutive pair to compare)."""

    marginal_fraction: Decimal | None
    """Fraction of evaluations whose `condition_trace` contains
    `"MARGINAL"` (docs/10 §8: the decisive ratio cleared its threshold
    by less than 20%) — `None` when `evaluation_count == 0`."""
    insufficient_data_fraction: Decimal | None
    """Fraction of evaluations classified `uncertain` via a data-
    insufficiency reason (`condition_trace` containing an
    `INSUFFICIENT_DATA:...` entry, docs/10 §6/§7 step 1) — `None` when
    `evaluation_count == 0`. Distinct from `marginal_fraction`: this is
    "we could not evaluate the rules at all," not "we evaluated them
    and the result was close.\""""

    strategy_performance_by_regime: Mapping[str, ResearchMetrics]
    """`research.metrics.compute_regime_breakdown` over whatever trades
    were supplied to `build_regime_validation_report` — `{}` if none
    were. Purely descriptive (see that function's own docstring); never
    a promotion/validation verdict."""


def _build_episodes(records: Sequence[RegimeRecord]) -> tuple[RegimeEpisode, ...]:
    if not records:
        return ()
    episodes: list[RegimeEpisode] = []
    regime = records[0].regime
    start_time = records[0].evaluation_time
    end_time = records[0].evaluation_time
    count = 1
    for record in records[1:]:
        if record.regime == regime:
            end_time = record.evaluation_time
            count += 1
            continue
        episodes.append(
            RegimeEpisode(
                regime=regime,
                start_time=start_time,
                end_time=end_time,
                evaluation_count=count,
            )
        )
        regime = record.regime
        start_time = record.evaluation_time
        end_time = record.evaluation_time
        count = 1
    episodes.append(
        RegimeEpisode(
            regime=regime,
            start_time=start_time,
            end_time=end_time,
            evaluation_count=count,
        )
    )
    return tuple(episodes)


def _build_transition_matrix(
    records: Sequence[RegimeRecord],
) -> tuple[dict[str, dict[str, int]], int]:
    matrix: dict[str, dict[str, int]] = {}
    flip_count = 0
    for previous, current in pairwise(records):
        row = matrix.setdefault(str(previous.regime), {})
        row[str(current.regime)] = row.get(str(current.regime), 0) + 1
        if previous.regime != current.regime:
            flip_count += 1
    return matrix, flip_count


def _fractions(counts: Mapping[str, int], total: int) -> dict[str, Decimal]:
    if total <= 0:
        return {}
    return {label: Decimal(count) / Decimal(total) for label, count in counts.items()}


def _fraction_of_sum(values: Mapping[str, Decimal]) -> dict[str, Decimal]:
    total = sum(values.values(), Decimal(0))
    if total == 0:
        return {}
    return {label: value / total for label, value in values.items()}


def build_regime_validation_report(
    *,
    instrument: str,
    window_start: datetime,
    window_end: datetime,
    trades: Sequence[TradeResult] = (),
) -> RegimeValidationReport:
    """Reads every `RegimeRecord` already persisted for `instrument` in
    `[window_start, window_end)` (`intelligence.list_regime_records`,
    Milestone 68) and aggregates it descriptively. `trades` is optional
    and orthogonal: supply the `TradeResult`s from the same window (e.g.
    `research.backtest.run_backtest(...).trades`) to also populate
    `strategy_performance_by_regime`; omit it to get a pure regime-only
    report (e.g. when no strategy was enabled for the run that produced
    these records)."""
    records = list_regime_records(
        instrument=instrument, start=window_start, end=window_end
    )
    evaluation_count = len(records)

    regime_frequency: Counter[str] = Counter(str(r.regime) for r in records)
    regime_frequency_fraction = _fractions(regime_frequency, evaluation_count)

    episodes = _build_episodes(records)
    episode_count_by_regime: Counter[str] = Counter(e.regime for e in episodes)

    episodes_by_regime: dict[str, list[RegimeEpisode]] = {}
    for episode in episodes:
        episodes_by_regime.setdefault(episode.regime, []).append(episode)

    average_episode_evaluation_count: dict[str, Decimal] = {}
    average_episode_duration_seconds: dict[str, Decimal] = {}
    time_spent_seconds: dict[str, Decimal] = {}
    for regime, group in episodes_by_regime.items():
        n = Decimal(len(group))
        average_episode_evaluation_count[regime] = (
            sum((Decimal(e.evaluation_count) for e in group), Decimal(0)) / n
        )
        total_duration = sum((e.duration_seconds for e in group), Decimal(0))
        average_episode_duration_seconds[regime] = total_duration / n
        time_spent_seconds[regime] = total_duration
    time_spent_fraction = _fraction_of_sum(time_spent_seconds)

    transition_matrix, flip_count = _build_transition_matrix(records)
    flip_rate = (
        Decimal(flip_count) / Decimal(evaluation_count - 1)
        if evaluation_count > 1
        else None
    )

    marginal_fraction: Decimal | None = None
    insufficient_data_fraction: Decimal | None = None
    if evaluation_count > 0:
        marginal_count = sum(1 for r in records if "MARGINAL" in r.condition_trace)
        insufficient_count = sum(
            1
            for r in records
            if any(c.startswith("INSUFFICIENT_DATA") for c in r.condition_trace)
        )
        marginal_fraction = Decimal(marginal_count) / Decimal(evaluation_count)
        insufficient_data_fraction = Decimal(insufficient_count) / Decimal(
            evaluation_count
        )

    strategy_performance_by_regime: Mapping[str, ResearchMetrics] = {}
    if trades:
        regime_by_ref = {str(r.classification_ref): str(r.regime) for r in records}
        strategy_performance_by_regime = compute_regime_breakdown(
            trades, regime_by_ref=regime_by_ref
        )

    return RegimeValidationReport(
        instrument=instrument,
        window_start=window_start,
        window_end=window_end,
        evaluation_count=evaluation_count,
        regime_frequency=dict(regime_frequency),
        regime_frequency_fraction=regime_frequency_fraction,
        episodes=episodes,
        episode_count_by_regime=dict(episode_count_by_regime),
        average_episode_evaluation_count_by_regime=average_episode_evaluation_count,
        average_episode_duration_seconds_by_regime=average_episode_duration_seconds,
        time_spent_seconds_by_regime=time_spent_seconds,
        time_spent_fraction_by_regime=time_spent_fraction,
        transition_matrix=transition_matrix,
        flip_count=flip_count,
        flip_rate=flip_rate,
        marginal_fraction=marginal_fraction,
        insufficient_data_fraction=insufficient_data_fraction,
        strategy_performance_by_regime=strategy_performance_by_regime,
    )


def _decimal_map(values: Mapping[str, Decimal]) -> dict[str, str]:
    return {label: str(value) for label, value in values.items()}


def serialise_regime_validation_report(
    report: RegimeValidationReport,
) -> dict[str, Any]:
    """JSON-safe serialisation — every `Decimal` as its exact string
    form, mirroring `research.metrics.serialise_metrics`'s convention
    (never a `float` round-trip)."""
    return {
        "instrument": report.instrument,
        "window_start": report.window_start.isoformat(),
        "window_end": report.window_end.isoformat(),
        "evaluation_count": report.evaluation_count,
        "regime_frequency": dict(report.regime_frequency),
        "regime_frequency_fraction": _decimal_map(report.regime_frequency_fraction),
        "episode_count_by_regime": dict(report.episode_count_by_regime),
        "average_episode_evaluation_count_by_regime": _decimal_map(
            report.average_episode_evaluation_count_by_regime
        ),
        "average_episode_duration_seconds_by_regime": _decimal_map(
            report.average_episode_duration_seconds_by_regime
        ),
        "time_spent_seconds_by_regime": _decimal_map(
            report.time_spent_seconds_by_regime
        ),
        "time_spent_fraction_by_regime": _decimal_map(
            report.time_spent_fraction_by_regime
        ),
        "transition_matrix": {
            from_regime: dict(row)
            for from_regime, row in report.transition_matrix.items()
        },
        "flip_count": report.flip_count,
        "flip_rate": str(report.flip_rate) if report.flip_rate is not None else None,
        "marginal_fraction": (
            str(report.marginal_fraction)
            if report.marginal_fraction is not None
            else None
        ),
        "insufficient_data_fraction": (
            str(report.insufficient_data_fraction)
            if report.insufficient_data_fraction is not None
            else None
        ),
        "strategy_performance_by_regime": {
            regime: serialise_metrics(metrics)
            for regime, metrics in report.strategy_performance_by_regime.items()
        },
        "observational_disclaimer": (
            "This report is descriptive only. None of these statistics "
            "are evidence that any regime threshold (docs/10 §4) should "
            "change -- see docs/10's Milestone 68 addendum."
        ),
    }
