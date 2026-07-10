"""registry schema, role, and tables (docs/03 §3, §9; docs/02 P-06, P-10)

Revision ID: 0001
Revises:
Create Date: 2026-07-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0001"
down_revision: str | None = None
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_registry"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")
    op.execute("CREATE SCHEMA IF NOT EXISTS registry")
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
        "configuration_versions",
        sa.Column("version", sa.String(), primary_key=True),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="registry",
    )
    op.create_table(
        "dataset_snapshot_manifests",
        sa.Column("manifest_id", sa.String(), primary_key=True),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("content_hash", sa.String(), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="registry",
    )
    op.create_index(
        "ix_dataset_snapshot_manifests_content_hash",
        "dataset_snapshot_manifests",
        ["content_hash"],
        schema="registry",
    )

    # Least-privilege, insert-only role (docs/02 P-06/P-10): SELECT+INSERT
    # only, no UPDATE/DELETE, no other schema. No superuser/migration
    # rights on this role — it can never alter the schema it writes to.
    op.execute(f"GRANT USAGE ON SCHEMA registry TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA registry TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA registry "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_index(
        "ix_dataset_snapshot_manifests_content_hash",
        table_name="dataset_snapshot_manifests",
        schema="registry",
    )
    op.drop_table("dataset_snapshot_manifests", schema="registry")
    op.drop_table("configuration_versions", schema="registry")
    op.execute(f"REVOKE ALL ON SCHEMA registry FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS registry CASCADE")
