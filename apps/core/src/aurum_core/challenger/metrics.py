"""Session breakdown (task brief "Comparison Reports": "Session
Breakdown") — `research.metrics` has `compute_strategy_breakdown`/
`compute_regime_breakdown` but no session-grouped equivalent (backtest
`TradeResult` carries `entry_time`, not a session label). This module
adds exactly that one missing grouping, reusing `research.metrics.compute_metrics`
itself for the per-group computation (never a second metrics
implementation) and `intelligence.sessions.classify_session` (docs/07,
unchanged) for the label — the same "reuse an existing pure classifier,
add only the grouping" shape `research.compute_regime_breakdown` already
established for regime labels.
"""

from collections.abc import Sequence

from aurum_core.intelligence.sessions import classify_session
from aurum_core.research.execution import TradeResult
from aurum_core.research.metrics import ResearchMetrics, compute_metrics


def compute_session_breakdown(
    trades: Sequence[TradeResult],
) -> dict[str, ResearchMetrics]:
    """Groups `trades` by the market session active at each trade's own
    `entry_time` (`"london"`/`"new_york"`/`"asia"`/`"london_ny_overlap"`/
    `"none"`, `intelligence.sessions.classify_session`). A trade with no
    `entry_time` (never actually filled — e.g. `EXPIRED_UNFILLED`) is
    grouped under `"unknown"`, never silently dropped — mirrors
    `compute_regime_breakdown`'s identical "unknown, not discarded" rule
    for a missing reference."""
    by_session: dict[str, list[TradeResult]] = {}
    for trade in trades:
        label = (
            "unknown"
            if trade.entry_time is None
            else classify_session(trade.entry_time)
        )
        by_session.setdefault(label, []).append(trade)
    return {label: compute_metrics(group) for label, group in by_session.items()}
