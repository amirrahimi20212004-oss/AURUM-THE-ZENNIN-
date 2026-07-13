"""research.trades.regime_record_ref (docs/27 Part C "regime
breakdown"; Milestone 11). Additive only — same schema/role/grants as
0011.

Revision ID: 0015
Revises: 0014
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None


def upgrade() -> None:
    op.add_column(
        "trades",
        sa.Column("regime_record_ref", sa.String(), nullable=True),
        schema="research",
    )


def downgrade() -> None:
    op.drop_column("trades", "regime_record_ref", schema="research")
