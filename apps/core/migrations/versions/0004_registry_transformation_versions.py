"""registry.transformation_versions — docs/04 §7 transformation
versioning, first real consumer is marketdata's normaliser/candle
builder (Milestone 2). Same schema/role as 0001; only adds a table.

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_registry"


def upgrade() -> None:
    op.create_table(
        "transformation_versions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("module", sa.String(), nullable=False),
        sa.Column("transformation_name", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="registry",
    )
    op.create_unique_constraint(
        "uq_transformation_versions_module_name_version",
        "transformation_versions",
        ["module", "transformation_name", "version"],
        schema="registry",
    )

    # Same insert-only grant as every other registry table (0001) — the
    # role already has SELECT/INSERT on "ALL TABLES IN SCHEMA registry"
    # via 0001's ALTER DEFAULT PRIVILEGES, so no new GRANT is required,
    # but it is repeated explicitly here for auditability of this
    # specific table and to remain correct even if that default-privilege
    # statement is ever narrowed.
    op.execute(f"GRANT SELECT, INSERT ON registry.transformation_versions TO {_ROLE}")


def downgrade() -> None:
    op.drop_constraint(
        "uq_transformation_versions_module_name_version",
        "transformation_versions",
        schema="registry",
        type_="unique",
    )
    op.drop_table("transformation_versions", schema="registry")
