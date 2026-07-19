"""edge-lifecycle tables within the *existing* `research` schema (docs/03
§3; ADR-0046; Milestone 44). No new bounded context -- same schema
`research`, same role `aurum_research` (already SELECT/INSERT-only via
migration `0008`'s own default-privilege grant; this migration adds
explicit grants for the new tables defensively, mirroring every prior
migration's own convention).

Revision ID: 0046
Revises: 0045
Create Date: 2026-07-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0046"
down_revision: str | None = "0045"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "edges",
        sa.Column("edge_id", sa.String(), primary_key=True),
        sa.Column("edge_type", sa.String(), nullable=False),
        sa.Column("regime_context", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index("ix_edges_edge_type", "edges", ["edge_type"], schema="research")

    op.create_table(
        "edge_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_edge_events_edge_id", "edge_events", ["edge_id"], schema="research"
    )
    op.create_index("ix_edge_events_kind", "edge_events", ["kind"], schema="research")

    op.create_table(
        "edge_evidence",
        sa.Column("edge_evidence_id", sa.String(), primary_key=True),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("analysis_type", sa.String(), nullable=False),
        sa.Column("analysis_reference", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_edge_evidence_edge_id", "edge_evidence", ["edge_id"], schema="research"
    )
    op.create_index(
        "ix_edge_evidence_analysis_type",
        "edge_evidence",
        ["analysis_type"],
        schema="research",
    )

    op.create_table(
        "edge_health",
        sa.Column("edge_health_id", sa.String(), primary_key=True),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("health_score", sa.Numeric(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("stability", sa.Numeric(), nullable=False),
        sa.Column("durability", sa.Numeric(), nullable=False),
        sa.Column("regime_consistency", sa.Numeric(), nullable=False),
        sa.Column("supporting_evidence_count", sa.Integer(), nullable=False),
        sa.Column("last_validation", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_edge_health_edge_id", "edge_health", ["edge_id"], schema="research"
    )

    op.execute(f"GRANT SELECT, INSERT ON research.edges TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.edge_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.edge_evidence TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.edge_health TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("edge_health", schema="research")
    op.drop_table("edge_evidence", schema="research")
    op.drop_table("edge_events", schema="research")
    op.drop_table("edges", schema="research")
