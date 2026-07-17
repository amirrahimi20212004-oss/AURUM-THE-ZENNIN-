"""Sync orchestrator (`docs/43` §4). `run_sync` is the **only** way any
node or edge in this graph is ever written -- it calls every `sync_*`
module in dependency order (reference data and hypotheses first, since
everything else links to them; execution and portfolio last, since they
link to experiments/strategies) and records one `kg_sync_runs` row.
Never scheduled, never automatic -- there is no continuous worker this
milestone; a sync run is always an explicit, caller-invoked call.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from aurum_core.common.identifiers import new_id
from aurum_core.knowledge_graph.db import session_scope
from aurum_core.knowledge_graph.models import KgSyncRunRow
from aurum_core.knowledge_graph.scope import SyncCounts, SyncScope
from aurum_core.knowledge_graph.sync_execution import (
    sync_edge_observations,
    sync_execution_results,
)
from aurum_core.knowledge_graph.sync_experiments import sync_experiments
from aurum_core.knowledge_graph.sync_hypotheses import sync_hypotheses
from aurum_core.knowledge_graph.sync_portfolio import sync_portfolio_decision
from aurum_core.knowledge_graph.sync_reference import (
    sync_datasets,
    sync_features,
    sync_instruments,
    sync_strategies,
)
from aurum_core.knowledge_graph.sync_validation import (
    sync_evidence_reports,
    sync_validation_results,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class SyncRunResult:
    sync_run_id: str
    triggered_by: str
    started_at: datetime
    completed_at: datetime
    sources_synced: tuple[str, ...]
    node_count: int
    edge_count: int


def run_sync(scope: SyncScope, *, triggered_by: str) -> SyncRunResult:
    """`docs/43` §4. Dependency order: reference data -> hypotheses ->
    experiments -> validation/evidence -> execution/edge observations ->
    portfolio (which links to strategies already synced in step one)."""
    if not triggered_by.strip():
        raise ValueError("triggered_by must be a non-empty string")

    sync_run_id = new_id()
    started_at = datetime.now(UTC)
    total = SyncCounts()

    total = total + sync_features(sync_run_id=sync_run_id, synced_at=started_at)
    total = total + sync_datasets(
        dataset_ids=scope.dataset_ids, sync_run_id=sync_run_id, synced_at=started_at
    )
    total = total + sync_instruments(
        instrument_symbols=scope.instrument_symbols,
        sync_run_id=sync_run_id,
        synced_at=started_at,
    )
    total = total + sync_strategies(sync_run_id=sync_run_id, synced_at=started_at)
    total = total + sync_hypotheses(
        hypothesis_ids=scope.hypothesis_ids,
        sync_run_id=sync_run_id,
        synced_at=started_at,
    )
    total = total + sync_experiments(
        experiment_ids=scope.experiment_ids,
        sync_run_id=sync_run_id,
        synced_at=started_at,
    )
    total = total + sync_validation_results(
        report_ids=scope.report_ids, sync_run_id=sync_run_id, synced_at=started_at
    )
    total = total + sync_evidence_reports(
        hypothesis_ids=scope.hypothesis_ids,
        sync_run_id=sync_run_id,
        synced_at=started_at,
    )
    total = total + sync_execution_results(
        experiment_ids=scope.experiment_ids,
        execution_records_by_experiment=scope.execution_records_by_experiment,
        sync_run_id=sync_run_id,
        synced_at=started_at,
    )
    total = total + sync_edge_observations(
        sync_run_id=sync_run_id, synced_at=started_at
    )
    total = total + sync_portfolio_decision(
        sync_run_id=sync_run_id, synced_at=started_at
    )

    completed_at = datetime.now(UTC)
    sources_synced = (
        "feature_mining",
        "marketdata",
        "challenger",
        "portfolio",
        "research",
        "discovery",
        "edge",
        "execution_analysis",
    )
    with session_scope() as session:
        session.add(
            KgSyncRunRow(
                sync_run_id=sync_run_id,
                triggered_by=triggered_by,
                started_at=started_at,
                completed_at=completed_at,
                sources_synced=list(sources_synced),
                node_count=total.nodes,
                edge_count=total.edges,
            )
        )

    return SyncRunResult(
        sync_run_id=sync_run_id,
        triggered_by=triggered_by,
        started_at=started_at,
        completed_at=completed_at,
        sources_synced=sources_synced,
        node_count=total.nodes,
        edge_count=total.edges,
    )
