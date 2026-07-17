"""Hypothesis sync (`docs/43` §5/§6, KG-NODE-01, KG-EDGE-02). One
identity for two modules: `discovery`'s `unit_id` **is** the
`hypothesis_id` (ADR-0021) -- this file never creates two nodes for one
hypothesis. Self-discovers every hypothesis `discovery` has ever
registered via `discovery.list_research_units()` (genuine full-listing)
and additionally syncs any caller-supplied `hypothesis_ids`
(`SyncScope`) for hypotheses that exist in `research` but were never
promoted into `discovery` -- `research` itself offers no "list every
hypothesis" function to self-discover those.
"""

from datetime import datetime

from aurum_core.discovery import ResearchUnit, get_research_unit, list_research_units
from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.scope import SyncCounts
from aurum_core.research import get_hypothesis, latest_status


def _record_hypothesis_from_unit(
    unit: ResearchUnit, *, sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    record_node(
        node_type="hypothesis",
        node_key=unit.unit_id,
        payload={
            "hypothesis_id": unit.unit_id,
            "title": unit.title,
            "hypothesis_type": unit.hypothesis_type,
            "target_instrument_class": unit.target_instrument_class,
            "required_features": list(unit.required_features),
            "promotion_status": unit.promotion_status,
            "evidence_grade": unit.evidence_grade,
            "reproducibility_fingerprint": unit.reproducibility_fingerprint,
        },
        source_module="discovery",
        source_ref=f"discovery.get_research_unit({unit.unit_id!r})",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    edges = 0
    for feature_id in unit.required_features:
        record_edge(
            edge_type="informed_by",
            from_node_type="hypothesis",
            from_node_key=unit.unit_id,
            to_node_type="feature",
            to_node_key=feature_id,
            payload={"declared_via": "required_features"},
            source_module="discovery",
            source_ref=f"discovery.ResearchUnit({unit.unit_id!r}).required_features",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1
    return SyncCounts(nodes=1, edges=edges)


def _record_hypothesis_from_research_only(
    hypothesis_id: str, *, sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    fields = get_hypothesis(hypothesis_id)
    record_node(
        node_type="hypothesis",
        node_key=hypothesis_id,
        payload={
            "hypothesis_id": fields["hypothesis_id"],
            "family_id": fields["family_id"],
            "statement": fields["statement"],
            "source": fields["source"],
            "status": latest_status(hypothesis_id),
        },
        source_module="research",
        source_ref=f"research.get_hypothesis({hypothesis_id!r})",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    return SyncCounts(nodes=1)


def sync_hypotheses(
    *, hypothesis_ids: tuple[str, ...], sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    """`docs/43` §5. Self-discovery via `list_research_units()` degrades
    gracefully (falls back to caller-supplied `hypothesis_ids` only) if
    that call itself fails -- `discovery.list_research_units()` resolves
    `promotion_status` per row via `get_status`, which raises `LookupError`
    for any row lacking lifecycle history (e.g. a unit inserted directly
    by a raw-SQL test fixture, bypassing `register_research_unit`'s own
    invariants); one malformed row anywhere in the shared database must
    never crash the whole sync."""
    total = SyncCounts()
    discovered_unit_ids: set[str] = set()
    try:
        units = list_research_units()
    except LookupError:
        units = ()
    for unit in units:
        total = total + _record_hypothesis_from_unit(
            unit, sync_run_id=sync_run_id, synced_at=synced_at
        )
        discovered_unit_ids.add(unit.unit_id)

    for hypothesis_id in hypothesis_ids:
        if hypothesis_id in discovered_unit_ids:
            continue
        try:
            unit = get_research_unit(hypothesis_id)
        except LookupError:
            total = total + _record_hypothesis_from_research_only(
                hypothesis_id, sync_run_id=sync_run_id, synced_at=synced_at
            )
            continue
        total = total + _record_hypothesis_from_unit(
            unit, sync_run_id=sync_run_id, synced_at=synced_at
        )
    return total
