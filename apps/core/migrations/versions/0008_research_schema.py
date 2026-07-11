"""research schema, role, and tables (docs/03 §3; DOC-15 §4.2;
Milestone 3). Append-only — `aurum_research` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0008
Revises: 0007
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS research")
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
        sa.Column("family_id", sa.String(), nullable=False),
        sa.Column("statement", sa.String(), nullable=False),
        sa.Column("mechanism_reasoning", sa.String(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("registered_by", sa.String(), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_hypotheses_family_id", "hypotheses", ["family_id"], schema="research"
    )

    op.create_table(
        "hypothesis_status_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("hypothesis_id", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_hypothesis_status_events_hypothesis_id",
        "hypothesis_status_events",
        ["hypothesis_id"],
        schema="research",
    )

    # Insert-only (docs/02 P-06/P-10): SELECT+INSERT only, no UPDATE/DELETE.
    op.execute(f"GRANT USAGE ON SCHEMA research TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA research TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA research TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("hypothesis_status_events", schema="research")
    op.drop_table("hypotheses", schema="research")
    op.execute(f"REVOKE ALL ON SCHEMA research FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS research CASCADE")
