"""hypothesis_engine schema, role, and tables (docs/03 §3; ADR-0030;
Milestone 28). Append-only -- `aurum_hypothesis_engine` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0030
Revises: 0029
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0030"
down_revision: str | None = "0029"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_hypothesis_engine"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS hypothesis_engine")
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
        "hypotheses",
        sa.Column("hypothesis_id", sa.String(), primary_key=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("research_domain", sa.String(), nullable=False),
        sa.Column("origin", sa.String(), nullable=False),
        sa.Column("related_assets", JSONB(), nullable=False),
        sa.Column("related_relationships", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        schema="hypothesis_engine",
    )
    op.create_index(
        "ix_hypotheses_research_domain",
        "hypotheses",
        ["research_domain"],
        schema="hypothesis_engine",
    )
    op.create_index(
        "ix_hypotheses_origin",
        "hypotheses",
        ["origin"],
        schema="hypothesis_engine",
    )

    op.create_table(
        "hypothesis_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("hypothesis_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="hypothesis_engine",
    )
    op.create_index(
        "ix_hypothesis_events_hypothesis_id",
        "hypothesis_events",
        ["hypothesis_id"],
        schema="hypothesis_engine",
    )
    op.create_index(
        "ix_hypothesis_events_kind",
        "hypothesis_events",
        ["kind"],
        schema="hypothesis_engine",
    )

    op.execute(f"GRANT USAGE ON SCHEMA hypothesis_engine TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA hypothesis_engine TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA hypothesis_engine GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA hypothesis_engine TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA hypothesis_engine GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("hypothesis_events", schema="hypothesis_engine")
    op.drop_table("hypotheses", schema="hypothesis_engine")
    op.execute(f"REVOKE ALL ON SCHEMA hypothesis_engine FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS hypothesis_engine CASCADE")
