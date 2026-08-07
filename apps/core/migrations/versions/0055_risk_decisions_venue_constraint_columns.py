"""risk_decisions venue_profile_id / venue_constraint_violation_detail
columns (Milestone 67; docs/09 §11). Additive only — same schema/role/
grants as 0019 (daily_loss_limit_detail), the precedent this mirrors.

Revision ID: 0055
Revises: 0054
Create Date: 2026-08-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0055"
down_revision: str | None = "0054"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None


def upgrade() -> None:
    op.add_column(
        "risk_decisions",
        sa.Column("venue_profile_id", sa.String(), nullable=True),
        schema="risk",
    )
    op.add_column(
        "risk_decisions",
        sa.Column(
            "venue_constraint_violation_detail", sa.ARRAY(sa.String()), nullable=True
        ),
        schema="risk",
    )


def downgrade() -> None:
    op.drop_column("risk_decisions", "venue_constraint_violation_detail", schema="risk")
    op.drop_column("risk_decisions", "venue_profile_id", schema="risk")
