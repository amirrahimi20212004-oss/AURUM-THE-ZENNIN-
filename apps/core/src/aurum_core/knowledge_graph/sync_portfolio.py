"""Portfolio sync (`docs/43` §5/§6, KG-NODE-12, KG-EDGE-05/08).
`portfolio.get_portfolio_snapshot()` exposes only the latest allocation/
health event, no history (`docs/43` §8 disclosed gap) -- the
`PortfolioDecision` node is therefore keyed `"latest"`, mirroring the
"current = latest row" pattern this graph already applies everywhere
else, one level up. `correlated_with` **reuses** `portfolio.
compute_strategy_correlation` directly rather than reimplementing
Pearson correlation a third time (P-11: no duplicated calculations) --
`portfolio` already computes this exact statistic the exact right way.
Both `correlated_with` and `allocated_to` target the `strategy` node
type, not `strategy_version` -- `portfolio`'s own records are keyed by
bare `strategy_id` only, and this graph never invents a precision the
source data does not have.
"""

from datetime import UTC, datetime

from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.scope import SyncCounts
from aurum_core.portfolio import compute_strategy_correlation, get_portfolio_snapshot

PORTFOLIO_DECISION_KEY = "latest"
_MIN_STRATEGIES_FOR_CORRELATION = 2


def sync_portfolio_decision(*, sync_run_id: str, synced_at: datetime) -> SyncCounts:
    snapshot = get_portfolio_snapshot()
    if snapshot.latest_allocation is None:
        return SyncCounts()

    allocation = snapshot.latest_allocation
    record_node(
        node_type="portfolio_decision",
        node_key=PORTFOLIO_DECISION_KEY,
        payload={
            "trigger": allocation.get("trigger"),
            "eligible_strategy_ids": allocation.get("eligible_strategy_ids", []),
            "ineligible_strategy_ids": allocation.get("ineligible_strategy_ids", []),
            "weights": allocation.get("weights", {}),
            "budgets": allocation.get("budgets", {}),
            "herfindahl_index": allocation.get("herfindahl_index"),
            "concentration_breached": allocation.get("concentration_breached"),
            "health": snapshot.latest_health_report,
        },
        source_module="portfolio",
        source_ref="portfolio.get_portfolio_snapshot().latest_allocation",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    nodes = 1
    edges = 0

    eligible_ids: list[str] = allocation.get("eligible_strategy_ids", [])
    budgets: dict[str, str] = allocation.get("budgets", {})
    for strategy_id in eligible_ids:
        record_edge(
            edge_type="allocated_to",
            from_node_type="portfolio_decision",
            from_node_key=PORTFOLIO_DECISION_KEY,
            to_node_type="strategy",
            to_node_key=strategy_id,
            payload={"budget": budgets.get(strategy_id)},
            source_module="portfolio",
            source_ref="portfolio.get_portfolio_snapshot().latest_allocation['budgets']",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1

    if len(eligible_ids) >= _MIN_STRATEGIES_FOR_CORRELATION:
        correlations = compute_strategy_correlation(
            tuple(eligible_ids),
            as_of=(
                synced_at
                if synced_at.tzinfo is not None
                else synced_at.replace(tzinfo=UTC)
            ),
            lookback_days=90,
            min_observations=2,
        )
        for (left, right), value in correlations.items():
            if value is None:
                continue
            record_edge(
                edge_type="correlated_with",
                from_node_type="strategy",
                from_node_key=left,
                to_node_type="strategy",
                to_node_key=right,
                payload={"correlation": str(value)},
                source_module="portfolio",
                source_ref="portfolio.compute_strategy_correlation",
                sync_run_id=sync_run_id,
                synced_at=synced_at,
            )
            edges += 1
    return SyncCounts(nodes=nodes, edges=edges)
