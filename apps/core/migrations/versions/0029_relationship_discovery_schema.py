"""relationship_discovery schema, role, and tables (docs/03 §3; ADR-0029;
Milestone 27). Append-only -- `aurum_relationship_discovery` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0029
Revises: 0028
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0029"
down_revision: str | None = "0028"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_relationship_discovery"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS relationship_discovery")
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
        "relationships",
        sa.Column("relationship_id", sa.String(), primary_key=True),
        sa.Column("asset_a", sa.String(), nullable=False),
        sa.Column("asset_b", sa.String(), nullable=False),
        sa.Column("relationship_type", sa.String(), nullable=False),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        schema="relationship_discovery",
    )
    op.create_index(
        "ix_relationships_asset_a",
        "relationships",
        ["asset_a"],
        schema="relationship_discovery",
    )
    op.create_index(
        "ix_relationships_asset_b",
        "relationships",
        ["asset_b"],
        schema="relationship_discovery",
    )
    op.create_index(
        "ix_relationships_relationship_type",
        "relationships",
        ["relationship_type"],
        schema="relationship_discovery",
    )

    op.create_table(
        "relationship_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("relationship_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="relationship_discovery",
    )
    op.create_index(
        "ix_relationship_events_relationship_id",
        "relationship_events",
        ["relationship_id"],
        schema="relationship_discovery",
    )
    op.create_index(
        "ix_relationship_events_kind",
        "relationship_events",
        ["kind"],
        schema="relationship_discovery",
    )

    op.execute(f"GRANT USAGE ON SCHEMA relationship_discovery TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA relationship_discovery TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA relationship_discovery GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(
        f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA relationship_discovery TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA relationship_discovery GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("relationship_events", schema="relationship_discovery")
    op.drop_table("relationships", schema="relationship_discovery")
    op.execute(f"REVOKE ALL ON SCHEMA relationship_discovery FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS relationship_discovery CASCADE")
