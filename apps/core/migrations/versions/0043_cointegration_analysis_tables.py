"""cointegration tables within the *existing* `analytics` schema (docs/03
§3; ADR-0043; Milestone 41). No new bounded context -- same schema
`analytics`, same role `aurum_analytics` (already SELECT/INSERT-only via
migration `0041`'s own default-privilege grant; this migration adds
explicit grants for the new tables defensively, mirroring every prior
migration's own convention).

Revision ID: 0043
Revises: 0042
Create Date: 2026-07-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0043"
down_revision: str | None = "0042"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_analytics"


def upgrade() -> None:
    op.create_table(
        "cointegration_analyses",
        sa.Column("cointegration_analysis_id", sa.String(), primary_key=True),
        sa.Column("analysis_id", sa.String(), nullable=False),
        sa.Column("cointegration_method", sa.String(), nullable=False),
        sa.Column("dataset_reference_a", sa.String(), nullable=False),
        sa.Column("dataset_reference_b", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_analyses_analysis_id",
        "cointegration_analyses",
        ["analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_analyses_cointegration_method",
        "cointegration_analyses",
        ["cointegration_method"],
        schema="analytics",
    )

    op.create_table(
        "cointegration_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("cointegration_analysis_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_events_cointegration_analysis_id",
        "cointegration_events",
        ["cointegration_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_events_kind",
        "cointegration_events",
        ["kind"],
        schema="analytics",
    )

    op.create_table(
        "cointegration_results",
        sa.Column("cointegration_result_id", sa.String(), primary_key=True),
        sa.Column("cointegration_analysis_id", sa.String(), nullable=False),
        sa.Column("test_method", sa.String(), nullable=False),
        sa.Column("test_statistic", sa.Numeric(), nullable=False),
        sa.Column("p_value", sa.Numeric(), nullable=False),
        sa.Column("critical_value_1pct", sa.Numeric(), nullable=False),
        sa.Column("critical_value_5pct", sa.Numeric(), nullable=False),
        sa.Column("critical_value_10pct", sa.Numeric(), nullable=False),
        sa.Column("cointegration_detected", sa.Boolean(), nullable=False),
        sa.Column("confidence_interval_lower", sa.Numeric(), nullable=True),
        sa.Column("confidence_interval_upper", sa.Numeric(), nullable=True),
        sa.Column("confidence_level", sa.Numeric(), nullable=True),
        sa.Column("sample_size", sa.Integer(), nullable=False),
        sa.Column("analysis_version", sa.String(), nullable=False),
        sa.Column("execution_reference", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_results_cointegration_analysis_id",
        "cointegration_results",
        ["cointegration_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_results_test_method",
        "cointegration_results",
        ["test_method"],
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_results_execution_reference",
        "cointegration_results",
        ["execution_reference"],
        schema="analytics",
    )

    op.create_table(
        "cointegration_history",
        sa.Column("history_id", sa.String(), primary_key=True),
        sa.Column("cointegration_analysis_id", sa.String(), nullable=False),
        sa.Column("previous_result_id", sa.String(), nullable=False),
        sa.Column("new_result_id", sa.String(), nullable=False),
        sa.Column("previous_test_statistic", sa.Numeric(), nullable=False),
        sa.Column("new_test_statistic", sa.Numeric(), nullable=False),
        sa.Column("previous_cointegration_detected", sa.Boolean(), nullable=False),
        sa.Column("new_cointegration_detected", sa.Boolean(), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_cointegration_history_cointegration_analysis_id",
        "cointegration_history",
        ["cointegration_analysis_id"],
        schema="analytics",
    )

    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA analytics TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("cointegration_history", schema="analytics")
    op.drop_table("cointegration_results", schema="analytics")
    op.drop_table("cointegration_events", schema="analytics")
    op.drop_table("cointegration_analyses", schema="analytics")
