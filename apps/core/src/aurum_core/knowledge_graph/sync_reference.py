"""Reference-data sync (`docs/43` §5): Feature, Dataset, Instrument,
Strategy, and StrategyVersion nodes -- the foundational node types most
other syncs link to, none needing another synced node to exist first.
Plus the one edge fully independent of any other sync stage:
`references_instrument` (Dataset -> Instrument).
"""

from datetime import datetime

from aurum_contracts import DatasetId

from aurum_core.challenger import (
    Champion,
    get_challenger,
    get_current_champion,
    get_latest_promotion_decision,
)
from aurum_core.feature_mining import get_registry
from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.scope import SyncCounts
from aurum_core.marketdata.dataset_certification import get_dataset_manifest
from aurum_core.marketdata.instrument_registry import get_instrument_metadata
from aurum_core.portfolio import StrategyRegistration, list_registered_strategies


def strategy_version_key(strategy_id: str, strategy_version: str) -> str:
    return f"{strategy_id}:{strategy_version}"


def sync_features(*, sync_run_id: str, synced_at: datetime) -> SyncCounts:
    """`feature_mining.get_registry().list_features()` -- the one
    source module with genuine, argument-free full-listing. Projects
    the definitional catalogue only, never a computed per-candle value
    (`docs/43` §5, KG-NODE-02)."""
    nodes = 0
    for feature in get_registry().list_features():
        metadata = feature.metadata
        record_node(
            node_type="feature",
            node_key=f"{metadata.feature_id}:{metadata.version}",
            payload={
                "feature_id": metadata.feature_id,
                "version": metadata.version,
                "category": metadata.category,
                "description": metadata.description,
                "deterministic": metadata.deterministic,
                "required_inputs": list(metadata.required_inputs),
                "supported_instruments": list(metadata.supported_instruments),
                "supported_timeframes": list(metadata.supported_timeframes),
                "reproducibility_fingerprint": metadata.reproducibility_fingerprint,
                "evidence_grade": metadata.evidence_grade,
            },
            source_module="feature_mining",
            source_ref=f"feature_mining.get_registry().get({metadata.feature_id!r}, {metadata.version!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        nodes += 1
    return SyncCounts(nodes=nodes)


def sync_datasets(
    *, dataset_ids: tuple[str, ...], sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    """`docs/43` §5, KG-NODE-03. `dataset_ids` is caller-supplied --
    `marketdata` exposes only single-`dataset_id` lookup (ADR-0027)."""
    nodes = 0
    edges = 0
    for dataset_id in dataset_ids:
        manifest = get_dataset_manifest(DatasetId(dataset_id))
        if manifest is None:
            continue
        record_node(
            node_type="dataset",
            node_key=dataset_id,
            payload={
                "dataset_id": manifest.dataset_id,
                "dataset_fingerprint": manifest.dataset_fingerprint,
                "canonical_instrument": manifest.canonical_instrument,
                "timeframe": manifest.timeframe,
                "source_provider": manifest.source_provider,
                "source_origin": manifest.source_origin,
                "instrument_metadata_version": manifest.instrument_metadata_version,
                "vendor_normalization": manifest.vendor_normalization,
                "row_count": manifest.row_count,
                "imported_at": manifest.imported_at.isoformat(),
            },
            source_module="marketdata",
            source_ref=f"marketdata.dataset_certification.get_dataset_manifest({dataset_id!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        nodes += 1

        try:
            instrument = get_instrument_metadata(manifest.canonical_instrument)
        except LookupError:
            continue
        record_edge(
            edge_type="references_instrument",
            from_node_type="dataset",
            from_node_key=dataset_id,
            to_node_type="instrument",
            to_node_key=instrument.canonical_symbol,
            payload={"canonical_instrument": manifest.canonical_instrument},
            source_module="marketdata",
            source_ref="dataset_manifests.canonical_instrument == instrument_metadata_versions.canonical_symbol",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1
    return SyncCounts(nodes=nodes, edges=edges)


def sync_instruments(
    *, instrument_symbols: tuple[str, ...], sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    """`docs/43` §5, KG-NODE-04. `instrument_symbols` is caller-supplied
    for the same reason as `dataset_ids`."""
    nodes = 0
    for symbol in instrument_symbols:
        try:
            instrument = get_instrument_metadata(symbol)
        except LookupError:
            continue
        record_node(
            node_type="instrument",
            node_key=instrument.canonical_symbol,
            payload={
                "canonical_symbol": instrument.canonical_symbol,
                "metadata_version": instrument.metadata_version,
                "asset_class": instrument.asset_class,
                "series_type": instrument.series_type,
                "base_currency": instrument.base_currency,
                "quote_currency": instrument.quote_currency,
                "expected_timeframes": list(instrument.expected_timeframes),
            },
            source_module="marketdata",
            source_ref=f"marketdata.instrument_registry.get_instrument_metadata({symbol!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        nodes += 1
    return SyncCounts(nodes=nodes)


def _record_strategy_and_champion(
    registration: StrategyRegistration,
    champion: Champion,
    *,
    sync_run_id: str,
    synced_at: datetime,
) -> SyncCounts:
    record_node(
        node_type="strategy",
        node_key=registration.strategy_id,
        payload={
            "strategy_id": registration.strategy_id,
            "instrument": registration.instrument,
            "asset_class": registration.asset_class,
            "status": registration.status,
        },
        source_module="portfolio",
        source_ref=f"portfolio.list_registered_strategies() strategy_id={registration.strategy_id!r}",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    record_node(
        node_type="strategy_version",
        node_key=strategy_version_key(champion.strategy_id, champion.strategy_version),
        payload={
            "strategy_id": champion.strategy_id,
            "strategy_version": champion.strategy_version,
            "champion_id": champion.champion_id,
            "champion_number": champion.champion_number,
            "source": champion.source,
            "source_challenger_id": champion.source_challenger_id,
            "fingerprint": champion.fingerprint,
        },
        source_module="challenger",
        source_ref=f"challenger.get_current_champion({champion.strategy_id!r})",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    counts = SyncCounts(nodes=2)

    if champion.source == "promoted_from_challenger" and champion.source_challenger_id:
        try:
            source_challenger = get_challenger(champion.source_challenger_id)
        except LookupError:
            return counts
        decision = get_latest_promotion_decision(champion.source_challenger_id)
        record_edge(
            edge_type="promoted_from",
            from_node_type="strategy_version",
            from_node_key=strategy_version_key(
                champion.strategy_id, champion.strategy_version
            ),
            to_node_type="hypothesis",
            to_node_key=source_challenger.hypothesis_id,
            payload={
                "challenger_id": champion.source_challenger_id,
                "decision": decision.decision if decision is not None else None,
                "reasons": list(decision.reasons) if decision is not None else [],
            },
            source_module="challenger",
            source_ref=f"challenger.get_challenger({champion.source_challenger_id!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        counts = SyncCounts(nodes=counts.nodes, edges=1)
    return counts


def sync_strategies(*, sync_run_id: str, synced_at: datetime) -> SyncCounts:
    """`docs/43` §5, KG-NODE-05/06. Self-discovers the strategy universe
    from `portfolio.list_registered_strategies()` (the one source with
    a genuine full-listing among the strategy-adjacent modules), then
    looks up each one's current champion via `challenger` -- a
    registration with no champion yet is skipped, not an error (a
    freshly-registered strategy is a normal, expected state, mirrors
    `portfolio.allocation`'s own "ineligible, not a failure" reading)."""
    total = SyncCounts()
    for registration in list_registered_strategies(active_only=False):
        try:
            champion = get_current_champion(registration.strategy_id)
        except LookupError:
            continue
        total = total + _record_strategy_and_champion(
            registration, champion, sync_run_id=sync_run_id, synced_at=synced_at
        )
    return total
