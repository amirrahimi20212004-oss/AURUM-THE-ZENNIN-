"""research.holdout_unlocks (Milestone 15 Part G; docs/15 §5.4). Same
schema/role as 0008/0011 — `family_id` is uniquely constrained: exactly
one holdout unlock, ever, per family, enforced at the database level.

Revision ID: 0020
Revises: 0019
Create Date: 2026-07-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "holdout_unlocks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("unlock_id", sa.String(), nullable=False, unique=True),
        sa.Column("family_id", sa.String(), nullable=False, unique=True),
        sa.Column("hypothesis_id", sa.String(), nullable=False),
        sa.Column("dataset_manifest_id", sa.String(), nullable=False),
        sa.Column("reviewer_identity", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("scope_note", sa.String(), nullable=False),
        sa.Column("authorized_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.execute(f"GRANT SELECT, INSERT ON research.holdout_unlocks TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("holdout_unlocks", schema="research")
