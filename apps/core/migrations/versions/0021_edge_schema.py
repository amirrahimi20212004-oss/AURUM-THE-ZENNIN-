"""edge schema, role, and table (docs/03 §3; ADR-0017; Milestone 16).
Append-only -- `aurum_edge` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10).

Revision ID: 0021
Revises: 0020
Create Date: 2026-07-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_edge"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS edge")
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
        "edge_observations",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("observation_id", sa.String(), nullable=False, unique=True),
        sa.Column("source_reference", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("setup_type", sa.String(), nullable=False),
        sa.Column("direction", sa.String(), nullable=False),
        sa.Column("session", sa.String(), nullable=False),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("day_of_week", sa.SmallInteger(), nullable=False),
        sa.Column("time_of_day_seconds", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("market_regime", sa.String(), nullable=True),
        sa.Column("volatility_regime", sa.String(), nullable=True),
        sa.Column("trend_state", sa.String(), nullable=True),
        sa.Column("market_structure_state", sa.String(), nullable=True),
        sa.Column("liquidity_sweep_status", sa.String(), nullable=True),
        sa.Column("orb_status", sa.String(), nullable=True),
        sa.Column("vwap_relationship", sa.String(), nullable=True),
        sa.Column("premium_discount", sa.String(), nullable=True),
        sa.Column("order_block_present", sa.Boolean(), nullable=True),
        sa.Column("fvg_present", sa.Boolean(), nullable=True),
        sa.Column("smt_present", sa.Boolean(), nullable=True),
        sa.Column("equal_highs_lows_present", sa.Boolean(), nullable=True),
        sa.Column("planned_reward_risk_ratio", sa.String(), nullable=True),
        sa.Column("stop_distance", sa.String(), nullable=True),
        sa.Column("target_distance", sa.String(), nullable=True),
        sa.Column("atr", sa.String(), nullable=True),
        sa.Column("expected_probability", sa.String(), nullable=True),
        sa.Column("base_probability", sa.String(), nullable=True),
        sa.Column("r_multiple", sa.String(), nullable=True),
        sa.Column("holding_time_seconds", sa.Integer(), nullable=True),
        sa.Column("mae", sa.String(), nullable=True),
        sa.Column("mfe", sa.String(), nullable=True),
        sa.Column("slippage", sa.String(), nullable=True),
        sa.Column("spread", sa.String(), nullable=True),
        sa.Column("drawdown_contribution", sa.String(), nullable=True),
        sa.Column("orb_variant", sa.String(), nullable=True),
        sa.Column("orb_breakout_confirmed", sa.Boolean(), nullable=True),
        sa.Column("orb_retest_occurred", sa.Boolean(), nullable=True),
        sa.Column("orb_false_breakout", sa.Boolean(), nullable=True),
        sa.Column("orb_confirmation_method", sa.String(), nullable=True),
        sa.Column("orb_retest_distance", sa.String(), nullable=True),
        sa.Column("orb_rejection_type", sa.String(), nullable=True),
        sa.Column("orb_time_after_open_seconds", sa.Integer(), nullable=True),
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_source_reference",
        "edge_observations",
        ["source_reference"],
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_strategy_id",
        "edge_observations",
        ["strategy_id"],
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_setup_type",
        "edge_observations",
        ["setup_type"],
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_session", "edge_observations", ["session"], schema="edge"
    )
    op.create_index(
        "ix_edge_observations_day_of_week",
        "edge_observations",
        ["day_of_week"],
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_outcome", "edge_observations", ["outcome"], schema="edge"
    )

    op.execute(f"GRANT USAGE ON SCHEMA edge TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA edge TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA edge GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA edge TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA edge GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("edge_observations", schema="edge")
    op.execute(f"REVOKE ALL ON SCHEMA edge FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS edge CASCADE")
