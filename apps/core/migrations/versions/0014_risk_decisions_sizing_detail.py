"""risk_decisions sizing/cost/exposure detail columns (docs/09 Part E;
Milestone 10). Additive only — same schema/role/grants as 0009.

Revision ID: 0014
Revises: 0013
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_NEW_COLUMNS: tuple[tuple[str, sa.types.TypeEngine[object]], ...] = (
    ("account_state_ref", sa.String()),
    ("instrument_metadata_ref", sa.String()),
    ("cost_assumptions_ref", sa.String()),
    ("calculation_fingerprint", sa.String()),
    ("entry_price_mantissa", sa.BigInteger()),
    ("entry_price_scale", sa.SmallInteger()),
    ("stop_price_mantissa", sa.BigInteger()),
    ("stop_price_scale", sa.SmallInteger()),
    ("target_price_mantissa", sa.BigInteger()),
    ("target_price_scale", sa.SmallInteger()),
    ("stop_distance_mantissa", sa.BigInteger()),
    ("stop_distance_scale", sa.SmallInteger()),
    ("risk_fraction_mantissa", sa.BigInteger()),
    ("risk_fraction_scale", sa.SmallInteger()),
    ("cash_risk_mantissa", sa.BigInteger()),
    ("cash_risk_scale", sa.SmallInteger()),
    ("estimated_execution_cost_mantissa", sa.BigInteger()),
    ("estimated_execution_cost_scale", sa.SmallInteger()),
    ("margin_requirement_mantissa", sa.BigInteger()),
    ("margin_requirement_scale", sa.SmallInteger()),
    ("resulting_total_open_risk_mantissa", sa.BigInteger()),
    ("resulting_total_open_risk_scale", sa.SmallInteger()),
)


def upgrade() -> None:
    for name, column_type in _NEW_COLUMNS:
        op.add_column(
            "risk_decisions",
            sa.Column(name, column_type, nullable=True),
            schema="risk",
        )


def downgrade() -> None:
    for name, _ in reversed(_NEW_COLUMNS):
        op.drop_column("risk_decisions", name, schema="risk")
