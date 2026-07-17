"""`knowledge_graph.sync_portfolio` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.challenger import seed_initial_champion
from aurum_core.edge import record_edge_observation
from aurum_core.knowledge_graph.edges import list_edges_from
from aurum_core.knowledge_graph.nodes import get_latest_node
from aurum_core.knowledge_graph.sync_portfolio import (
    PORTFOLIO_DECISION_KEY,
    sync_portfolio_decision,
)
from aurum_core.portfolio import compute_and_record_allocation, register_strategy

_NOW = datetime.now(UTC)


def _sync_run_id() -> str:
    return f"kg-test-run-{uuid4().hex[:12]}"


def _register_and_champion(strategy_id: str) -> None:
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=_NOW,
    )
    seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"lookback": DecimalValue.from_str("14")},
        created_by="test-suite",
    )


def test_sync_portfolio_decision_records_latest_allocation() -> None:
    strategy_id = f"kg-test-strat-{uuid4().hex[:12]}"
    _register_and_champion(strategy_id)
    record_edge_observation(
        source_reference=f"kg-test-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        setup_type="test-setup",
        direction="long",
        session="london",
        entry_time=datetime(2026, 1, 1, 9, 0, tzinfo=UTC),
        r_multiple=Decimal("1.0"),
    )
    compute_and_record_allocation(
        trigger="MANUAL",
        as_of=_NOW,
        computed_by="test-suite",
        strategy_ids=(strategy_id,),
    )

    counts = sync_portfolio_decision(sync_run_id=_sync_run_id(), synced_at=_NOW)
    assert counts.nodes == 1

    node = get_latest_node("portfolio_decision", PORTFOLIO_DECISION_KEY)
    assert node is not None
    assert strategy_id in node.payload["eligible_strategy_ids"]

    edges = list_edges_from("portfolio_decision", PORTFOLIO_DECISION_KEY)
    assert any(
        e.edge_type == "allocated_to" and e.to_node_key == strategy_id for e in edges
    )
