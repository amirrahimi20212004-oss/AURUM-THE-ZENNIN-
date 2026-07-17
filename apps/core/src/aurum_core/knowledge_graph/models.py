"""SQLAlchemy models for the `knowledge_graph` schema (Milestone 25,
ADR-0027). All three tables are append-only -- `aurum_knowledge_graph`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). Current
state for a given node/edge identity is always its latest row by `id`
-- mirrors every other append-only module's "current = latest event"
discipline, applied here to a node/edge shape instead of a flat event
log.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `knowledge_graph` schema only."""


class KgNodeRow(Base):
    __tablename__ = "kg_nodes"
    __table_args__ = {"schema": "knowledge_graph"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    node_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    node_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    source_module: Mapped[str] = mapped_column(String, nullable=False)
    source_ref: Mapped[str] = mapped_column(String, nullable=False)
    sync_run_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class KgEdgeRow(Base):
    __tablename__ = "kg_edges"
    __table_args__ = {"schema": "knowledge_graph"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    edge_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    from_node_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    from_node_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    to_node_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    to_node_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    source_module: Mapped[str] = mapped_column(String, nullable=False)
    source_ref: Mapped[str] = mapped_column(String, nullable=False)
    sync_run_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class KgSyncRunRow(Base):
    __tablename__ = "kg_sync_runs"
    __table_args__ = {"schema": "knowledge_graph"}  # noqa: RUF012

    sync_run_id: Mapped[str] = mapped_column(String, primary_key=True)
    triggered_by: Mapped[str] = mapped_column(String, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    sources_synced: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    node_count: Mapped[int] = mapped_column(BigInteger, nullable=False)
    edge_count: Mapped[int] = mapped_column(BigInteger, nullable=False)
