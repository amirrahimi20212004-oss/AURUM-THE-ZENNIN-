"""research.experiments / trades / reports (docs/15 §9.1; Milestone 4).
Same schema/role as 0008; only adds tables.

Revision ID: 0011
Revises: 0010
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "experiments",
        sa.Column("experiment_id", sa.String(), primary_key=True),
        sa.Column("hypothesis_id", sa.String(), nullable=False),
        sa.Column("family_id", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("parameter_set_version", sa.String(), nullable=False),
        sa.Column("dataset_manifest_id", sa.String(), nullable=False),
        sa.Column("manifest_regions_read", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("feature_engine_version", sa.String(), nullable=False),
        sa.Column("feature_vector_schema_version", sa.String(), nullable=False),
        sa.Column("regime_taxonomy_version", sa.String(), nullable=False),
        sa.Column("regime_engine_version", sa.String(), nullable=False),
        sa.Column("execution_model_version", sa.String(), nullable=False),
        sa.Column("risk_profile_version", sa.String(), nullable=False),
        sa.Column("application_commit_hash", sa.String(), nullable=False),
        sa.Column("random_seed", sa.Integer(), nullable=False),
        sa.Column("partition", sa.String(), nullable=False),
        sa.Column("trial_number", sa.Integer(), nullable=False),
        sa.Column("is_frictionless", sa.Boolean(), nullable=False),
        sa.Column("outcome_status", sa.String(), nullable=False),
        sa.Column("metrics", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_experiments_hypothesis_id", "experiments", ["hypothesis_id"], schema="research"
    )
    op.create_index("ix_experiments_family_id", "experiments", ["family_id"], schema="research")

    op.create_table(
        "trades",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.String(), nullable=False),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("candidate_params_hash", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("direction", sa.String(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("entry_fill_price", sa.String(), nullable=True),
        sa.Column("exit_price", sa.String(), nullable=True),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("exit_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("r_multiple", sa.String(), nullable=True),
        sa.Column("mae", sa.String(), nullable=True),
        sa.Column("mfe", sa.String(), nullable=True),
        sa.Column("is_frictionless", sa.Boolean(), nullable=False),
        sa.Column("source_candle_ids", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index("ix_trades_experiment_id", "trades", ["experiment_id"], schema="research")

    op.create_table(
        "reports",
        sa.Column("report_id", sa.String(), primary_key=True),
        sa.Column("experiment_id", sa.String(), nullable=False),
        sa.Column("verdict", sa.String(), nullable=False),
        sa.Column("reasons", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("failed_checks", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("contamination_status", sa.String(), nullable=False),
        sa.Column("document", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index("ix_reports_experiment_id", "reports", ["experiment_id"], schema="research")

    op.execute(f"GRANT SELECT, INSERT ON research.experiments TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.trades TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.reports TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("reports", schema="research")
    op.drop_table("trades", schema="research")
    op.drop_table("experiments", schema="research")
