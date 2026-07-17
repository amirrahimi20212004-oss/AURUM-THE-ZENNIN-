"""Edge read/write primitives (`docs/43` §3.2). `record_edge` is the
only way any `sync_*` module writes an edge -- always append-only.
Current state for an `(edge_type, from, to)` identity is always its
latest row by `id` (e.g. a correlation coefficient recorded again on
the next sync run supersedes, never overwrites, the prior one).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, func, select

from aurum_core.knowledge_graph.db import session_scope
from aurum_core.knowledge_graph.models import KgEdgeRow
from aurum_core.knowledge_graph.vocabulary import EdgeType, NodeType, is_valid_edge_type


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphEdge:
    edge_type: EdgeType
    from_node_type: NodeType
    from_node_key: str
    to_node_type: NodeType
    to_node_key: str
    payload: dict[str, Any]
    source_module: str
    source_ref: str
    sync_run_id: str
    synced_at: datetime


def record_edge(
    *,
    edge_type: EdgeType,
    from_node_type: NodeType,
    from_node_key: str,
    to_node_type: NodeType,
    to_node_key: str,
    payload: dict[str, Any],
    source_module: str,
    source_ref: str,
    sync_run_id: str,
    synced_at: datetime,
) -> GraphEdge:
    if not is_valid_edge_type(edge_type):
        raise ValueError(
            f"edge_type must be one of the closed vocabulary, got {edge_type!r}"
        )
    if not from_node_key.strip() or not to_node_key.strip():
        raise ValueError("from_node_key and to_node_key must be non-empty strings")
    with session_scope() as session:
        session.add(
            KgEdgeRow(
                edge_type=edge_type,
                from_node_type=from_node_type,
                from_node_key=from_node_key,
                to_node_type=to_node_type,
                to_node_key=to_node_key,
                payload=payload,
                source_module=source_module,
                source_ref=source_ref,
                sync_run_id=sync_run_id,
                synced_at=synced_at,
            )
        )
    return GraphEdge(
        edge_type=edge_type,
        from_node_type=from_node_type,
        from_node_key=from_node_key,
        to_node_type=to_node_type,
        to_node_key=to_node_key,
        payload=payload,
        source_module=source_module,
        source_ref=source_ref,
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )


def list_edges_from(
    from_node_type: NodeType, from_node_key: str
) -> tuple[GraphEdge, ...]:
    return _latest_matching(
        KgEdgeRow.from_node_type == from_node_type,
        KgEdgeRow.from_node_key == from_node_key,
    )


def list_edges_to(to_node_type: NodeType, to_node_key: str) -> tuple[GraphEdge, ...]:
    return _latest_matching(
        KgEdgeRow.to_node_type == to_node_type, KgEdgeRow.to_node_key == to_node_key
    )


def list_edges_by_type(edge_type: EdgeType) -> tuple[GraphEdge, ...]:
    return _latest_matching(KgEdgeRow.edge_type == edge_type)


def _latest_matching(*predicates: ColumnElement[bool]) -> tuple[GraphEdge, ...]:
    """Every matching edge's latest row -- collapsed by the full
    `(edge_type, from_node_type, from_node_key, to_node_type,
    to_node_key)` identity, mirroring `nodes.list_latest_nodes_by_type`'s
    own "current = latest row" reduction."""
    with session_scope() as session:
        identity_cols = (
            KgEdgeRow.edge_type,
            KgEdgeRow.from_node_type,
            KgEdgeRow.from_node_key,
            KgEdgeRow.to_node_type,
            KgEdgeRow.to_node_key,
        )
        latest_ids = (
            select(func.max(KgEdgeRow.id))
            .where(*predicates)
            .group_by(*identity_cols)
            .subquery()
        )
        rows = (
            session.execute(
                select(KgEdgeRow).where(KgEdgeRow.id.in_(select(latest_ids)))
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_edge(row) for row in rows)


def _row_to_edge(row: KgEdgeRow) -> GraphEdge:
    return GraphEdge(
        edge_type=row.edge_type,  # type: ignore[arg-type]
        from_node_type=row.from_node_type,  # type: ignore[arg-type]
        from_node_key=row.from_node_key,
        to_node_type=row.to_node_type,  # type: ignore[arg-type]
        to_node_key=row.to_node_key,
        payload=dict(row.payload),
        source_module=row.source_module,
        source_ref=row.source_ref,
        sync_run_id=row.sync_run_id,
        synced_at=row.synced_at,
    )
