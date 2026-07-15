"""execution_analysis — the Execution Attribution and Realised Edge
Decomposition engine (Milestone 19, ADR-0020). See README.md for full
status.

**This is an analytical layer only.** It never alters execution
behaviour, never changes a broker/paper-trading fill, never changes a
research/backtest result, and never changes strategy logic — it
explains, deterministically, where a completed trade's realised R came
from and where it was lost (spread, slippage, commission, financing,
execution timing). No AI, no LLM, no machine learning, no optimisation,
no probabilistic randomness anywhere in this package — every
calculation is exact `Decimal` arithmetic over an already-supplied
`TradeExecutionRecord`.

**No database of its own.** Like `probability` (Milestone 18), this
module owns no schema, no table, no migration — every function is a
pure reduction over a `TradeExecutionRecord` list a caller already has.
See ADR-0020 for the schema-less design rationale in full.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.execution_analysis.attribution import decompose_trade, decompose_trades
from aurum_core.execution_analysis.execution_costs import (
    compute_edge_retained_pct,
    compute_execution_attribution,
    compute_execution_efficiency_pct,
    compute_expected_edge_r,
    compute_gross_r,
    compute_total_execution_cost_r,
)
from aurum_core.execution_analysis.filters import (
    DEFAULT_CONFIDENCE_BUCKET_COUNT,
    DEFAULT_TIME_WINDOW_COUNT,
    day_of_week,
    group_by_confidence_bucket,
    group_by_instrument,
    group_by_regime,
    group_by_risk_profile,
    group_by_session,
    group_by_strategy,
    group_by_time_window,
    group_by_weekday,
    time_of_day_seconds,
)
from aurum_core.execution_analysis.models import (
    AttributionWaterfall,
    ExecutionAttribution,
    ExecutionQualityStats,
    GroupedExecutionAttribution,
    RankedExecutionGroup,
    RankedTrade,
    TradeExecutionRecord,
)
from aurum_core.execution_analysis.quality import (
    DEFAULT_COST_BUCKET_COUNT,
    compute_average_commission_r,
    compute_average_edge_retained_pct,
    compute_average_total_execution_cost_r,
    compute_cost_distribution,
    compute_execution_quality_stats,
    compute_execution_stability,
    compute_fill_consistency,
    compute_slippage_stats,
    compute_spread_stats,
)
from aurum_core.execution_analysis.reports import (
    DEFAULT_TOP_N,
    ExecutionAttributionReport,
    compute_confidence_bucket_execution_report,
    compute_instrument_execution_report,
    compute_regime_execution_report,
    compute_risk_profile_execution_report,
    compute_session_execution_report,
    compute_strategy_execution_report,
    compute_time_window_execution_report,
    compute_weekday_execution_report,
    find_best_edge_retention,
    find_highest_cost_strategies,
    find_highest_execution_quality,
    find_largest_commission_impact,
    find_largest_slippage_events,
    find_largest_spread_impact,
    find_lowest_cost_strategies,
    find_lowest_execution_quality,
    find_worst_edge_retention,
    generate_execution_attribution_report,
)
from aurum_core.execution_analysis.validation import (
    MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS,
    evaluate_execution_evidence_grade,
    meets_minimum_sample,
)

__all__ = [
    "DEFAULT_CONFIDENCE_BUCKET_COUNT",
    "DEFAULT_COST_BUCKET_COUNT",
    "DEFAULT_TIME_WINDOW_COUNT",
    "DEFAULT_TOP_N",
    "MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS",
    "AttributionWaterfall",
    "ExecutionAttribution",
    "ExecutionAttributionReport",
    "ExecutionQualityStats",
    "GroupedExecutionAttribution",
    "RankedExecutionGroup",
    "RankedTrade",
    "TradeExecutionRecord",
    "compute_average_commission_r",
    "compute_average_edge_retained_pct",
    "compute_average_total_execution_cost_r",
    "compute_confidence_bucket_execution_report",
    "compute_cost_distribution",
    "compute_edge_retained_pct",
    "compute_execution_attribution",
    "compute_execution_efficiency_pct",
    "compute_execution_quality_stats",
    "compute_execution_stability",
    "compute_expected_edge_r",
    "compute_fill_consistency",
    "compute_gross_r",
    "compute_instrument_execution_report",
    "compute_regime_execution_report",
    "compute_risk_profile_execution_report",
    "compute_session_execution_report",
    "compute_slippage_stats",
    "compute_spread_stats",
    "compute_strategy_execution_report",
    "compute_time_window_execution_report",
    "compute_total_execution_cost_r",
    "compute_weekday_execution_report",
    "day_of_week",
    "decompose_trade",
    "decompose_trades",
    "evaluate_execution_evidence_grade",
    "find_best_edge_retention",
    "find_highest_cost_strategies",
    "find_highest_execution_quality",
    "find_largest_commission_impact",
    "find_largest_slippage_events",
    "find_largest_spread_impact",
    "find_lowest_cost_strategies",
    "find_lowest_execution_quality",
    "find_worst_edge_retention",
    "generate_execution_attribution_report",
    "group_by_confidence_bucket",
    "group_by_instrument",
    "group_by_regime",
    "group_by_risk_profile",
    "group_by_session",
    "group_by_strategy",
    "group_by_time_window",
    "group_by_weekday",
    "meets_minimum_sample",
    "time_of_day_seconds",
]
