"""risk_decisions daily_loss_limit_detail column (Milestone 15 Part D;
docs/09 §5.5). Additive only — same schema/role/grants as 0014.

Revision ID: 0019
Revises: 0018
Create Date: 2026-07-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None


def upgrade() -> None:
    op.add_column(
        "risk_decisions",
        sa.Column("daily_loss_limit_detail", sa.ARRAY(sa.String()), nullable=True),
        schema="risk",
    )


def downgrade() -> None:
    op.drop_column("risk_decisions", "daily_loss_limit_detail", schema="risk")
