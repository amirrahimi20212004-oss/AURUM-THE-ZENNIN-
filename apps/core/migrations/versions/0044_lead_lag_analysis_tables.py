"""lead/lag tables within the *existing* `analytics` schema (docs/03
§3; ADR-0044; Milestone 42). No new bounded context -- same schema
`analytics`, same role `aurum_analytics` (already SELECT/INSERT-only via
migration `0041`'s own default-privilege grant; this migration adds
explicit grants for the new tables defensively, mirroring every prior
migration's own convention).

Revision ID: 0044
Revises: 0043
Create Date: 2026-07-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0044"
down_revision: str | None = "0043"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_analytics"


def upgrade() -> None:
    op.create_table(
        "lead_lag_analyses",
        sa.Column("lead_lag_analysis_id", sa.String(), primary_key=True),
        sa.Column("analysis_id", sa.String(), nullable=False),
        sa.Column("lead_lag_method", sa.String(), nullable=False),
        sa.Column("dataset_reference_a", sa.String(), nullable=False),
        sa.Column("dataset_reference_b", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_analyses_analysis_id",
        "lead_lag_analyses",
        ["analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_analyses_lead_lag_method",
        "lead_lag_analyses",
        ["lead_lag_method"],
        schema="analytics",
    )

    op.create_table(
        "lead_lag_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("lead_lag_analysis_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_events_lead_lag_analysis_id",
        "lead_lag_events",
        ["lead_lag_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_events_kind", "lead_lag_events", ["kind"], schema="analytics"
    )

    op.create_table(
        "lead_lag_results",
        sa.Column("lead_lag_result_id", sa.String(), primary_key=True),
        sa.Column("lead_lag_analysis_id", sa.String(), nullable=False),
        sa.Column("analysis_method", sa.String(), nullable=False),
        sa.Column("lead_asset", sa.String(), nullable=False),
        sa.Column("lag_asset", sa.String(), nullable=False),
        sa.Column("best_lag", sa.Integer(), nullable=False),
        sa.Column("correlation_at_best_lag", sa.Numeric(), nullable=False),
        sa.Column("p_value", sa.Numeric(), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=False),
        sa.Column("confidence_interval_lower", sa.Numeric(), nullable=False),
        sa.Column("confidence_interval_upper", sa.Numeric(), nullable=False),
        sa.Column("confidence_level", sa.Numeric(), nullable=False),
        sa.Column("analysis_version", sa.String(), nullable=False),
        sa.Column("execution_reference", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_results_lead_lag_analysis_id",
        "lead_lag_results",
        ["lead_lag_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_results_analysis_method",
        "lead_lag_results",
        ["analysis_method"],
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_results_execution_reference",
        "lead_lag_results",
        ["execution_reference"],
        schema="analytics",
    )

    op.create_table(
        "lead_lag_history",
        sa.Column("history_id", sa.String(), primary_key=True),
        sa.Column("lead_lag_analysis_id", sa.String(), nullable=False),
        sa.Column("previous_result_id", sa.String(), nullable=False),
        sa.Column("new_result_id", sa.String(), nullable=False),
        sa.Column("previous_best_lag", sa.Integer(), nullable=False),
        sa.Column("new_best_lag", sa.Integer(), nullable=False),
        sa.Column("previous_correlation_at_best_lag", sa.Numeric(), nullable=False),
        sa.Column("new_correlation_at_best_lag", sa.Numeric(), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_lead_lag_history_lead_lag_analysis_id",
        "lead_lag_history",
        ["lead_lag_analysis_id"],
        schema="analytics",
    )

    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA analytics TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("lead_lag_history", schema="analytics")
    op.drop_table("lead_lag_results", schema="analytics")
    op.drop_table("lead_lag_events", schema="analytics")
    op.drop_table("lead_lag_analyses", schema="analytics")
