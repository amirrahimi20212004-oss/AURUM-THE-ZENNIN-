"""`SyncScope` (`docs/43` §4, ADR-0027 "Sync mechanism"): the explicit,
caller-supplied set of identifiers to sync for every source module whose
public interface offers only single-key lookups (`research`,
`marketdata`) -- there is no "list every hypothesis"/"list every
dataset" function anywhere in this platform. `discovery.
list_research_units()`, `edge.list_edge_observations()` (unfiltered),
`feature_mining.list_features()`, and `portfolio.
list_registered_strategies()` support genuine full-listing and need no
scope entry. This mirrors the platform's own "explicit input, never
autonomously fetched" discipline (`risk.AccountState`,
`execution_analysis.TradeExecutionRecord`), applied at the graph's own
ingestion boundary.
"""

from dataclasses import dataclass, field

from aurum_core.execution_analysis import TradeExecutionRecord


@dataclass(frozen=True, slots=True, kw_only=True)
class SyncCounts:
    """Returned by every `sync_*` function -- tracks nodes and edges
    separately so `kg_sync_runs.edge_count` is a real, populated field,
    never a hardcoded placeholder."""

    nodes: int = 0
    edges: int = 0

    def __add__(self, other: "SyncCounts") -> "SyncCounts":
        return SyncCounts(
            nodes=self.nodes + other.nodes, edges=self.edges + other.edges
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class SyncScope:
    hypothesis_ids: tuple[str, ...] = ()
    experiment_ids: tuple[str, ...] = ()
    report_ids: tuple[str, ...] = ()
    dataset_ids: tuple[str, ...] = ()
    instrument_symbols: tuple[str, ...] = ()
    execution_records_by_experiment: dict[str, tuple[TradeExecutionRecord, ...]] = (
        field(default_factory=dict)
    )
    """Optional, caller-supplied `execution_analysis` records for cost-
    attribution enrichment (`docs/43` §8) -- never fetched autonomously;
    `execution_analysis` persists nothing to fetch."""
