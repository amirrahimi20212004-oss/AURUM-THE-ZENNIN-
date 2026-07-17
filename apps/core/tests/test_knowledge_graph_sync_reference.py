"""`knowledge_graph.sync_reference` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.challenger import seed_initial_champion
from aurum_core.knowledge_graph.edges import list_edges_from
from aurum_core.knowledge_graph.nodes import get_latest_node
from aurum_core.knowledge_graph.sync_reference import (
    strategy_version_key,
    sync_datasets,
    sync_features,
    sync_instruments,
    sync_strategies,
)
from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)
from aurum_core.portfolio import register_strategy

_NOW = datetime.now(UTC)


def _sync_run_id() -> str:
    return f"kg-test-run-{uuid4().hex[:12]}"


def test_sync_features_projects_the_definitional_catalogue() -> None:
    counts = sync_features(sync_run_id=_sync_run_id(), synced_at=_NOW)
    assert counts.nodes > 0
    # feature_mining self-registers at import time -- FM-VOL-001 (True
    # Range) is one of the thirty v1 features (docs/35).
    node = get_latest_node("feature", "FM-VOL-001:v1")
    assert node is not None
    assert node.payload["feature_id"] == "FM-VOL-001"


def test_sync_datasets_skips_unknown_dataset_id_gracefully() -> None:
    counts = sync_datasets(
        dataset_ids=(f"unknown-{uuid4().hex[:12]}",),
        sync_run_id=_sync_run_id(),
        synced_at=_NOW,
    )
    assert counts.nodes == 0
    assert counts.edges == 0


def test_sync_instruments_projects_a_registered_instrument() -> None:
    symbol = f"KG-TEST-{uuid4().hex[:8]}"
    register_instrument_metadata(
        InstrumentMetadata(
            canonical_symbol=symbol,
            metadata_version="v1",
            asset_class="metal",
            series_type="synthetic_test_only",
            base_currency=None,
            quote_currency="USD",
            price_precision=2,
            tick_size=None,
            trading_timezone=None,
            session_calendar_ref=None,
            weekend_rule=None,
            dst_behavior=None,
            expected_timeframes=("5m",),
            volume_semantics="unknown",
            bid_ask_available=None,
        )
    )
    counts = sync_instruments(
        instrument_symbols=(symbol,), sync_run_id=_sync_run_id(), synced_at=_NOW
    )
    assert counts.nodes == 1
    node = get_latest_node("instrument", symbol)
    assert node is not None
    assert node.payload["asset_class"] == "metal"


def test_sync_instruments_skips_unknown_symbol_gracefully() -> None:
    counts = sync_instruments(
        instrument_symbols=(f"unknown-{uuid4().hex[:12]}",),
        sync_run_id=_sync_run_id(),
        synced_at=_NOW,
    )
    assert counts.nodes == 0


def test_sync_strategies_skips_registration_without_champion() -> None:
    strategy_id = f"kg-test-strat-{uuid4().hex[:12]}"
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=_NOW,
    )
    sync_run_id = _sync_run_id()
    sync_strategies(sync_run_id=sync_run_id, synced_at=_NOW)
    node = get_latest_node("strategy", strategy_id)
    # Registered but never championed -- not synced as a Strategy node
    # (docs/43 §5: "a registration with no champion yet is skipped").
    assert node is None


def test_sync_strategies_projects_strategy_and_strategy_version() -> None:
    strategy_id = f"kg-test-strat-{uuid4().hex[:12]}"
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
    counts = sync_strategies(sync_run_id=_sync_run_id(), synced_at=_NOW)
    assert counts.nodes >= 2

    strategy_node = get_latest_node("strategy", strategy_id)
    assert strategy_node is not None
    assert strategy_node.payload["strategy_id"] == strategy_id

    version_node = get_latest_node(
        "strategy_version", strategy_version_key(strategy_id, "v1")
    )
    assert version_node is not None
    assert version_node.payload["strategy_version"] == "v1"

    # seed_initial_champion's source is "seed", never "promoted_from_challenger"
    # -- no promoted_from edge should exist for it.
    edges = list_edges_from("strategy_version", strategy_version_key(strategy_id, "v1"))
    assert not any(e.edge_type == "promoted_from" for e in edges)
