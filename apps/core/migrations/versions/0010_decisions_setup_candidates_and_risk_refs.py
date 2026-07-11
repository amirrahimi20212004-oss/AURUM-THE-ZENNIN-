"""decisions.setup_candidates / risk_decision_refs (docs/03 §3;
Milestone 4). Same schema/role as 0003; only adds tables.

Revision ID: 0010
Revises: 0009
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_pipeline"


def upgrade() -> None:
    op.create_table(
        "setup_candidates",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("direction", sa.String(), nullable=False),
        sa.Column("entry_type", sa.String(), nullable=False),
        sa.Column("entry_price_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("entry_price_scale", sa.SmallInteger(), nullable=False),
        sa.Column("stop_price_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("stop_price_scale", sa.SmallInteger(), nullable=False),
        sa.Column("target_price_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("target_price_scale", sa.SmallInteger(), nullable=False),
        sa.Column("trigger_candle_id", sa.String(), nullable=False),
        sa.Column("source_candle_ids", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("rule_trace", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("candidate_params_hash", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )
    op.create_index(
        "ix_setup_candidates_correlation_id",
        "setup_candidates",
        ["correlation_id"],
        schema="decisions",
    )
    op.create_index(
        "ix_setup_candidates_candidate_params_hash",
        "setup_candidates",
        ["candidate_params_hash"],
        schema="decisions",
    )

    op.create_table(
        "risk_decision_refs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("candidate_params_hash", sa.String(), nullable=False),
        sa.Column("risk_profile_version", sa.String(), nullable=False),
        sa.Column("decision", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )
    op.create_index(
        "ix_risk_decision_refs_correlation_id",
        "risk_decision_refs",
        ["correlation_id"],
        schema="decisions",
    )

    op.execute(f"GRANT SELECT, INSERT ON decisions.setup_candidates TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON decisions.risk_decision_refs TO {_ROLE}")
    op.execute(f"GRANT USAGE ON decisions.setup_candidates_id_seq TO {_ROLE}")
    op.execute(f"GRANT USAGE ON decisions.risk_decision_refs_id_seq TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("risk_decision_refs", schema="decisions")
    op.drop_table("setup_candidates", schema="decisions")
