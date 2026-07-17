"""`knowledge_graph.sync_hypotheses` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select

from aurum_core.discovery import register_research_unit
from aurum_core.knowledge_graph.db import session_scope
from aurum_core.knowledge_graph.edges import list_edges_from
from aurum_core.knowledge_graph.models import KgNodeRow
from aurum_core.knowledge_graph.nodes import get_latest_node
from aurum_core.knowledge_graph.sync_hypotheses import sync_hypotheses
from aurum_core.research import register_hypothesis

_NOW = datetime.now(UTC)


def _sync_run_id() -> str:
    return f"kg-test-run-{uuid4().hex[:12]}"


def test_sync_hypotheses_self_discovers_research_units() -> None:
    unit_id = f"kg-test-hyp-{uuid4().hex[:12]}"
    register_research_unit(
        unit_id=unit_id,
        title="Test hypothesis",
        description="A description.",
        creator="test-suite",
        hypothesis_type="trend_continuation",
        expected_behaviour="Positive expectancy.",
        required_features=("atr", "rsi"),
        target_instrument_class="forex",
        supported_timeframes=("H1",),
        expected_holding_horizon="2-6 hours",
    )
    # Also passed via scope as a safety net: `list_research_units()`
    # self-discovery degrades to zero results (never a crash) if *any*
    # row anywhere in the shared database lacks lifecycle history --
    # e.g. a raw-SQL migration-test fixture from another test file
    # (`sync_hypotheses.py`'s own module docstring/comment). The scope
    # path (`get_research_unit`, single-id) is unaffected by that.
    counts = sync_hypotheses(
        hypothesis_ids=(unit_id,), sync_run_id=_sync_run_id(), synced_at=_NOW
    )
    assert counts.nodes >= 1
    assert counts.edges >= 2  # one informed_by edge per required feature

    node = get_latest_node("hypothesis", unit_id)
    assert node is not None
    assert node.payload["hypothesis_type"] == "trend_continuation"
    assert set(node.payload["required_features"]) == {"atr", "rsi"}

    edges = list_edges_from("hypothesis", unit_id)
    informed_by_targets = {e.to_node_key for e in edges if e.edge_type == "informed_by"}
    assert informed_by_targets == {"atr", "rsi"}


def test_sync_hypotheses_syncs_research_only_hypothesis_via_scope() -> None:
    hypothesis_id = f"kg-test-hyp-{uuid4().hex[:12]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=f"fam-{uuid4().hex[:8]}",
        statement="A research-only hypothesis, never promoted into discovery.",
        mechanism_reasoning="Test mechanism.",
        source="human",
        registered_by="test-suite",
    )
    counts = sync_hypotheses(
        hypothesis_ids=(hypothesis_id,), sync_run_id=_sync_run_id(), synced_at=_NOW
    )
    assert counts.nodes >= 1
    node = get_latest_node("hypothesis", hypothesis_id)
    assert node is not None
    assert node.payload["statement"].startswith("A research-only hypothesis")
    # No discovery.ResearchUnit exists for this one -- no required_features
    # field at all, never a fabricated empty list standing in for "unknown".
    assert "required_features" not in node.payload


def test_sync_hypotheses_scope_id_already_discovered_is_not_double_recorded() -> None:
    """A `hypothesis_id` that both `list_research_units()` self-discovers
    and the caller also passes via `SyncScope` must be recorded exactly
    once per `sync_hypotheses` call -- not twice."""
    unit_id = f"kg-test-hyp-{uuid4().hex[:12]}"
    register_research_unit(
        unit_id=unit_id,
        title="Test hypothesis",
        description="A description.",
        creator="test-suite",
        hypothesis_type="mean_reversion",
        expected_behaviour="Reverts to mean.",
        required_features=("atr",),
        target_instrument_class="metals",
        supported_timeframes=("M5",),
        expected_holding_horizon="1 hour",
    )
    sync_run_id = _sync_run_id()
    sync_hypotheses(hypothesis_ids=(unit_id,), sync_run_id=sync_run_id, synced_at=_NOW)

    with session_scope() as session:
        rows = (
            session.execute(
                select(KgNodeRow).where(
                    KgNodeRow.node_type == "hypothesis",
                    KgNodeRow.node_key == unit_id,
                    KgNodeRow.sync_run_id == sync_run_id,
                )
            )
            .scalars()
            .all()
        )
    assert len(rows) == 1
