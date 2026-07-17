"""Node read/write primitives (`docs/43` §3.1). `record_node` is the
only way any `sync_*` module writes a node -- always append-only, never
an update. Current state for a `(node_type, node_key)` pair is always
its latest row by `id`.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import func, select

from aurum_core.knowledge_graph.db import session_scope
from aurum_core.knowledge_graph.models import KgNodeRow
from aurum_core.knowledge_graph.vocabulary import NodeType, is_valid_node_type


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphNode:
    node_type: NodeType
    node_key: str
    payload: dict[str, Any]
    source_module: str
    source_ref: str
    sync_run_id: str
    synced_at: datetime


def record_node(
    *,
    node_type: NodeType,
    node_key: str,
    payload: dict[str, Any],
    source_module: str,
    source_ref: str,
    sync_run_id: str,
    synced_at: datetime,
) -> GraphNode:
    if not is_valid_node_type(node_type):
        raise ValueError(
            f"node_type must be one of the closed vocabulary, got {node_type!r}"
        )
    if not node_key.strip():
        raise ValueError("node_key must be a non-empty string")
    with session_scope() as session:
        session.add(
            KgNodeRow(
                node_type=node_type,
                node_key=node_key,
                payload=payload,
                source_module=source_module,
                source_ref=source_ref,
                sync_run_id=sync_run_id,
                synced_at=synced_at,
            )
        )
    return GraphNode(
        node_type=node_type,
        node_key=node_key,
        payload=payload,
        source_module=source_module,
        source_ref=source_ref,
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )


def get_latest_node(node_type: NodeType, node_key: str) -> GraphNode | None:
    with session_scope() as session:
        row = session.execute(
            select(KgNodeRow)
            .where(KgNodeRow.node_type == node_type, KgNodeRow.node_key == node_key)
            .order_by(KgNodeRow.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        return _row_to_node(row) if row is not None else None


def list_latest_nodes_by_type(node_type: NodeType) -> tuple[GraphNode, ...]:
    """The latest row for every distinct `node_key` of `node_type` --
    "current state" of every node this type has ever recorded."""
    with session_scope() as session:
        latest_ids = (
            select(func.max(KgNodeRow.id))
            .where(KgNodeRow.node_type == node_type)
            .group_by(KgNodeRow.node_key)
            .subquery()
        )
        rows = (
            session.execute(
                select(KgNodeRow).where(KgNodeRow.id.in_(select(latest_ids)))
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_node(row) for row in rows)


def _row_to_node(row: KgNodeRow) -> GraphNode:
    return GraphNode(
        node_type=row.node_type,  # type: ignore[arg-type]
        node_key=row.node_key,
        payload=dict(row.payload),
        source_module=row.source_module,
        source_ref=row.source_ref,
        sync_run_id=row.sync_run_id,
        synced_at=row.synced_at,
    )
