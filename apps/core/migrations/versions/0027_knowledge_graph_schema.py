"""knowledge_graph schema, role, and tables (docs/03 §3; ADR-0027;
Milestone 25). Append-only -- `aurum_knowledge_graph` gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0027
Revises: 0026
Create Date: 2026-07-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0027"
down_revision: str | None = "0026"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_knowledge_graph"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS knowledge_graph")
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{_ROLE}') THEN
                CREATE ROLE {_ROLE} LOGIN PASSWORD '{_ROLE}';
            END IF;
        END
        $$;
        """
    )

    op.create_table(
        "kg_nodes",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("node_type", sa.String(), nullable=False),
        sa.Column("node_key", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("source_module", sa.String(), nullable=False),
        sa.Column("source_ref", sa.String(), nullable=False),
        sa.Column("sync_run_id", sa.String(), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        schema="knowledge_graph",
    )
    op.create_index(
        "ix_kg_nodes_node_type", "kg_nodes", ["node_type"], schema="knowledge_graph"
    )
    op.create_index(
        "ix_kg_nodes_node_key", "kg_nodes", ["node_key"], schema="knowledge_graph"
    )
    op.create_index(
        "ix_kg_nodes_sync_run_id", "kg_nodes", ["sync_run_id"], schema="knowledge_graph"
    )
    op.create_index(
        "ix_kg_nodes_type_key",
        "kg_nodes",
        ["node_type", "node_key"],
        schema="knowledge_graph",
    )

    op.create_table(
        "kg_edges",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("edge_type", sa.String(), nullable=False),
        sa.Column("from_node_type", sa.String(), nullable=False),
        sa.Column("from_node_key", sa.String(), nullable=False),
        sa.Column("to_node_type", sa.String(), nullable=False),
        sa.Column("to_node_key", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("source_module", sa.String(), nullable=False),
        sa.Column("source_ref", sa.String(), nullable=False),
        sa.Column("sync_run_id", sa.String(), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        schema="knowledge_graph",
    )
    op.create_index(
        "ix_kg_edges_edge_type", "kg_edges", ["edge_type"], schema="knowledge_graph"
    )
    op.create_index(
        "ix_kg_edges_from",
        "kg_edges",
        ["from_node_type", "from_node_key"],
        schema="knowledge_graph",
    )
    op.create_index(
        "ix_kg_edges_to",
        "kg_edges",
        ["to_node_type", "to_node_key"],
        schema="knowledge_graph",
    )
    op.create_index(
        "ix_kg_edges_sync_run_id", "kg_edges", ["sync_run_id"], schema="knowledge_graph"
    )

    op.create_table(
        "kg_sync_runs",
        sa.Column("sync_run_id", sa.String(), primary_key=True),
        sa.Column("triggered_by", sa.String(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sources_synced", JSONB(), nullable=False),
        sa.Column("node_count", sa.BigInteger(), nullable=False),
        sa.Column("edge_count", sa.BigInteger(), nullable=False),
        schema="knowledge_graph",
    )

    op.execute(f"GRANT USAGE ON SCHEMA knowledge_graph TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA knowledge_graph TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA knowledge_graph GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA knowledge_graph TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA knowledge_graph GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("kg_sync_runs", schema="knowledge_graph")
    op.drop_table("kg_edges", schema="knowledge_graph")
    op.drop_table("kg_nodes", schema="knowledge_graph")
    op.execute(f"REVOKE ALL ON SCHEMA knowledge_graph FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS knowledge_graph CASCADE")
