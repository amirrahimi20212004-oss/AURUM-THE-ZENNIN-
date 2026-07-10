"""audit schema, role, and tables (docs/03 §3, §9; docs/02 P-06, P-13)

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_audit"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS audit")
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
        "log_entries",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_id", sa.String(), nullable=True),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="audit",
    )
    op.create_index(
        "ix_audit_log_entries_correlation_id",
        "log_entries",
        ["correlation_id"],
        schema="audit",
    )

    # Append-only (docs/03 §3: "No role has UPDATE/DELETE"): SELECT+INSERT
    # only. No role, anywhere, ever has UPDATE/DELETE on this schema.
    op.execute(f"GRANT USAGE ON SCHEMA audit TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA audit TO {_ROLE}")
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA audit TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA audit "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA audit "
        f"GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_index(
        "ix_audit_log_entries_correlation_id", table_name="log_entries", schema="audit"
    )
    op.drop_table("log_entries", schema="audit")
    op.execute(f"REVOKE ALL ON SCHEMA audit FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS audit CASCADE")
