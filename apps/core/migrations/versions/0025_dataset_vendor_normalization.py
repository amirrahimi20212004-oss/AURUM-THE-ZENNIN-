"""Add `vendor_normalization` (nullable) to `dataset_manifests` and
`dataset_certification_reports` (ADR-0024: London Strategic Edge
adapter's disclosed, versioned XAU/USD 3-decimal-place normalization).
Same `marketdata` schema/role as 0005/0024; additive only.

Revision ID: 0025
Revises: 0024
Create Date: 2026-07-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0025"
down_revision: str | None = "0024"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None


def upgrade() -> None:
    op.add_column(
        "dataset_manifests",
        sa.Column("vendor_normalization", sa.String(), nullable=True),
        schema="marketdata",
    )
    op.add_column(
        "dataset_certification_reports",
        sa.Column("vendor_normalization", sa.String(), nullable=True),
        schema="marketdata",
    )
    # Existing role already has SELECT/INSERT on these tables (migration
    # 0024) — a new column on an already-granted table needs no new
    # GRANT statement.


def downgrade() -> None:
    op.drop_column("dataset_certification_reports", "vendor_normalization", schema="marketdata")
    op.drop_column("dataset_manifests", "vendor_normalization", schema="marketdata")
