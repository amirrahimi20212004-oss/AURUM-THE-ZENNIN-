"""Deterministic execution-attribution reports (Milestone 19
`reports.py`). Every function is a pure reduction over an already-
supplied `TradeExecutionRecord` list — no recommendation, no
AI-generated opinion, structured data only, mirroring `edge.reports`/
`probability.reports`'s own "No recommendations. Only observations."
discipline exactly.

**Conditional reports** (`compute_*_execution_report`) group records
via `execution_analysis.filters` and call `quality.
compute_execution_quality_stats` once per group — the task brief's own
eight named dimensions: Strategy, Regime, Session, Weekday, Instrument,
Confidence Bucket, Risk Profile, Time Window.

**Ranking reports** (`find_*`) answer the task brief's nine named
questions by sorting already-computed statistics — never a second,
independent computation of the same figure. Six rank *groups*
(`RankedExecutionGroup`); three ("largest slippage/commission/spread
events") rank *individual trades* (`RankedTrade`), since an "event" is
one trade, not an aggregate.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.execution_analysis.filters import (
    DEFAULT_CONFIDENCE_BUCKET_COUNT,
    DEFAULT_TIME_WINDOW_COUNT,
    group_by_confidence_bucket,
    group_by_instrument,
    group_by_regime,
    group_by_risk_profile,
    group_by_session,
    group_by_strategy,
    group_by_time_window,
    group_by_weekday,
)
from aurum_core.execution_analysis.models import (
    ExecutionQualityStats,
    GroupedExecutionAttribution,
    RankedExecutionGroup,
    RankedTrade,
    TradeExecutionRecord,
)
from aurum_core.execution_analysis.quality import compute_execution_quality_stats

DEFAULT_TOP_N = 5
"""[RESEARCH DEFAULT — UNVALIDATED]. Mirrors `probability.reports.
DEFAULT_TOP_N`'s own disclosed, deliberately conservative default."""


def _grouped(
    groups: dict[str, list[TradeExecutionRecord]],
) -> tuple[GroupedExecutionAttribution, ...]:
    return tuple(
        GroupedExecutionAttribution(
            group_label=label, stats=compute_execution_quality_stats(group)
        )
        for label, group in sorted(groups.items())
    )


def compute_strategy_execution_report(
    records: list[TradeExecutionRecord],
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_strategy(records))


def compute_regime_execution_report(
    records: list[TradeExecutionRecord],
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_regime(records))


def compute_session_execution_report(
    records: list[TradeExecutionRecord],
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_session(records))


def compute_weekday_execution_report(
    records: list[TradeExecutionRecord],
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_weekday(records))


def compute_instrument_execution_report(
    records: list[TradeExecutionRecord],
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_instrument(records))


def compute_confidence_bucket_execution_report(
    records: list[TradeExecutionRecord],
    *,
    bucket_count: int = DEFAULT_CONFIDENCE_BUCKET_COUNT,
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_confidence_bucket(records, bucket_count=bucket_count))


def compute_risk_profile_execution_report(
    records: list[TradeExecutionRecord],
    *,
    risk_profile_of: Callable[[TradeExecutionRecord], str | None] | None = None,
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_risk_profile(records, risk_profile_of=risk_profile_of))


def compute_time_window_execution_report(
    records: list[TradeExecutionRecord],
    *,
    window_count: int = DEFAULT_TIME_WINDOW_COUNT,
) -> tuple[GroupedExecutionAttribution, ...]:
    return _grouped(group_by_time_window(records, window_count=window_count))


def _rank_groups(
    grouped: tuple[GroupedExecutionAttribution, ...],
    *,
    key: Callable[[ExecutionQualityStats], Decimal | None],
    top_n: int,
    descending: bool,
) -> tuple[RankedExecutionGroup, ...]:
    """The one generic group-ranking sort every `find_*_strategies`/
    `find_*_execution_quality`/`find_*_edge_retention` function calls —
    `None` rank values (an ungraded/insufficient-sample group) are
    always excluded, never sorted as if they were an extreme value."""
    ranked = [
        RankedExecutionGroup(
            group_label=g.group_label, stats=g.stats, rank_value=key(g.stats)
        )
        for g in grouped
        if key(g.stats) is not None
    ]
    ranked.sort(key=lambda r: r.rank_value, reverse=descending)  # type: ignore[arg-type,return-value]
    return tuple(ranked[:top_n])


def find_highest_execution_quality(
    grouped: tuple[GroupedExecutionAttribution, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedExecutionGroup, ...]:
    """Ranked by `execution_stability` (descending) — see `models.
    ExecutionQualityStats`'s own docstring for why stability, not
    magnitude, is this module's definition of "quality.\" """
    return _rank_groups(
        grouped, key=lambda s: s.execution_stability, top_n=top_n, descending=True
    )


def find_lowest_execution_quality(
    grouped: tuple[GroupedExecutionAttribution, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedExecutionGroup, ...]:
    return _rank_groups(
        grouped, key=lambda s: s.execution_stability, top_n=top_n, descending=False
    )


def find_highest_cost_strategies(
    grouped: tuple[GroupedExecutionAttribution, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedExecutionGroup, ...]:
    return _rank_groups(
        grouped,
        key=lambda s: s.average_total_execution_cost_r,
        top_n=top_n,
        descending=True,
    )


def find_lowest_cost_strategies(
    grouped: tuple[GroupedExecutionAttribution, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedExecutionGroup, ...]:
    return _rank_groups(
        grouped,
        key=lambda s: s.average_total_execution_cost_r,
        top_n=top_n,
        descending=False,
    )


def find_best_edge_retention(
    grouped: tuple[GroupedExecutionAttribution, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedExecutionGroup, ...]:
    return _rank_groups(
        grouped, key=lambda s: s.average_edge_retained_pct, top_n=top_n, descending=True
    )


def find_worst_edge_retention(
    grouped: tuple[GroupedExecutionAttribution, ...], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedExecutionGroup, ...]:
    return _rank_groups(
        grouped,
        key=lambda s: s.average_edge_retained_pct,
        top_n=top_n,
        descending=False,
    )


def _rank_trades(
    records: list[TradeExecutionRecord],
    *,
    key: Callable[[TradeExecutionRecord], Decimal | None],
    top_n: int,
) -> tuple[RankedTrade, ...]:
    ranked = [
        RankedTrade(trade_reference=r.trade_reference, rank_value=value)
        for r in records
        if (value := key(r)) is not None
    ]
    ranked.sort(key=lambda r: r.rank_value, reverse=True)
    return tuple(ranked[:top_n])


def find_largest_slippage_events(
    records: list[TradeExecutionRecord], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedTrade, ...]:
    """The individual trades with the largest `slippage_cost_r` —
    ranked by raw magnitude (`abs`), since a large *favourable*
    slippage figure (a caller-supplied negative value, §`quality.
    compute_slippage_stats`) is exactly as notable an event as a large
    adverse one."""
    return _rank_trades(
        records,
        key=lambda r: abs(r.slippage_cost_r) if r.slippage_cost_r is not None else None,
        top_n=top_n,
    )


def find_largest_commission_impact(
    records: list[TradeExecutionRecord], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedTrade, ...]:
    return _rank_trades(
        records,
        key=lambda r: (
            abs(r.commission_cost_r) if r.commission_cost_r is not None else None
        ),
        top_n=top_n,
    )


def find_largest_spread_impact(
    records: list[TradeExecutionRecord], *, top_n: int = DEFAULT_TOP_N
) -> tuple[RankedTrade, ...]:
    return _rank_trades(
        records,
        key=lambda r: abs(r.spread_cost_r) if r.spread_cost_r is not None else None,
        top_n=top_n,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionAttributionReport:
    """Assembles every report this module produces into one immutable
    document — mirrors `edge.reports.EdgeReport`/`probability.reports.
    ProbabilityReport`'s own "one call assembles everything" shape."""

    overall: ExecutionQualityStats
    strategy_dependency: tuple[GroupedExecutionAttribution, ...]
    regime_dependency: tuple[GroupedExecutionAttribution, ...]
    session_dependency: tuple[GroupedExecutionAttribution, ...]
    weekday_dependency: tuple[GroupedExecutionAttribution, ...]
    instrument_dependency: tuple[GroupedExecutionAttribution, ...]
    confidence_bucket_dependency: tuple[GroupedExecutionAttribution, ...]
    risk_profile_dependency: tuple[GroupedExecutionAttribution, ...]
    time_window_dependency: tuple[GroupedExecutionAttribution, ...]
    highest_execution_quality: tuple[RankedExecutionGroup, ...]
    lowest_execution_quality: tuple[RankedExecutionGroup, ...]
    highest_cost_strategies: tuple[RankedExecutionGroup, ...]
    lowest_cost_strategies: tuple[RankedExecutionGroup, ...]
    best_edge_retention: tuple[RankedExecutionGroup, ...]
    worst_edge_retention: tuple[RankedExecutionGroup, ...]
    largest_slippage_events: tuple[RankedTrade, ...]
    largest_commission_impact: tuple[RankedTrade, ...]
    largest_spread_impact: tuple[RankedTrade, ...]


def generate_execution_attribution_report(
    records: list[TradeExecutionRecord],
    *,
    top_n: int = DEFAULT_TOP_N,
    risk_profile_of: Callable[[TradeExecutionRecord], str | None] | None = None,
) -> ExecutionAttributionReport:
    """ "Highest/lowest cost strategies" and the execution-quality/
    edge-retention rankings are computed over `strategy_dependency` —
    the task brief's own "strategy" ranking axis — mirroring
    `probability.reports.generate_probability_report`'s identical,
    disclosed convention."""
    strategy_dependency = compute_strategy_execution_report(records)
    return ExecutionAttributionReport(
        overall=compute_execution_quality_stats(records),
        strategy_dependency=strategy_dependency,
        regime_dependency=compute_regime_execution_report(records),
        session_dependency=compute_session_execution_report(records),
        weekday_dependency=compute_weekday_execution_report(records),
        instrument_dependency=compute_instrument_execution_report(records),
        confidence_bucket_dependency=compute_confidence_bucket_execution_report(
            records
        ),
        risk_profile_dependency=compute_risk_profile_execution_report(
            records, risk_profile_of=risk_profile_of
        ),
        time_window_dependency=compute_time_window_execution_report(records),
        highest_execution_quality=find_highest_execution_quality(
            strategy_dependency, top_n=top_n
        ),
        lowest_execution_quality=find_lowest_execution_quality(
            strategy_dependency, top_n=top_n
        ),
        highest_cost_strategies=find_highest_cost_strategies(
            strategy_dependency, top_n=top_n
        ),
        lowest_cost_strategies=find_lowest_cost_strategies(
            strategy_dependency, top_n=top_n
        ),
        best_edge_retention=find_best_edge_retention(strategy_dependency, top_n=top_n),
        worst_edge_retention=find_worst_edge_retention(
            strategy_dependency, top_n=top_n
        ),
        largest_slippage_events=find_largest_slippage_events(records, top_n=top_n),
        largest_commission_impact=find_largest_commission_impact(records, top_n=top_n),
        largest_spread_impact=find_largest_spread_impact(records, top_n=top_n),
    )
