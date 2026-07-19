"""correlation tables within the *existing* `analytics` schema (docs/03
§3; ADR-0042; Milestone 40). No new bounded context -- same schema
`analytics`, same role `aurum_analytics` (already SELECT/INSERT-only
via migration `0041`'s own default-privilege grant; this migration adds
explicit grants for the new tables defensively, mirroring every prior
migration's own convention).

Revision ID: 0042
Revises: 0041
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0042"
down_revision: str | None = "0041"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_analytics"


def upgrade() -> None:
    op.create_table(
        "correlation_analyses",
        sa.Column("correlation_analysis_id", sa.String(), primary_key=True),
        sa.Column("analysis_id", sa.String(), nullable=False),
        sa.Column("correlation_method", sa.String(), nullable=False),
        sa.Column("dataset_reference_a", sa.String(), nullable=False),
        sa.Column("dataset_reference_b", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_analyses_analysis_id",
        "correlation_analyses",
        ["analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_analyses_correlation_method",
        "correlation_analyses",
        ["correlation_method"],
        schema="analytics",
    )

    op.create_table(
        "correlation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_analysis_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_events_correlation_analysis_id",
        "correlation_events",
        ["correlation_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_events_kind", "correlation_events", ["kind"], schema="analytics"
    )

    op.create_table(
        "correlation_results",
        sa.Column("correlation_result_id", sa.String(), primary_key=True),
        sa.Column("correlation_analysis_id", sa.String(), nullable=False),
        sa.Column("correlation_method", sa.String(), nullable=False),
        sa.Column("correlation_coefficient", sa.Numeric(), nullable=False),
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
        "ix_correlation_results_correlation_analysis_id",
        "correlation_results",
        ["correlation_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_results_correlation_method",
        "correlation_results",
        ["correlation_method"],
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_results_execution_reference",
        "correlation_results",
        ["execution_reference"],
        schema="analytics",
    )

    op.create_table(
        "correlation_history",
        sa.Column("history_id", sa.String(), primary_key=True),
        sa.Column("correlation_analysis_id", sa.String(), nullable=False),
        sa.Column("previous_result_id", sa.String(), nullable=False),
        sa.Column("new_result_id", sa.String(), nullable=False),
        sa.Column("previous_coefficient", sa.Numeric(), nullable=False),
        sa.Column("new_coefficient", sa.Numeric(), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_correlation_history_correlation_analysis_id",
        "correlation_history",
        ["correlation_analysis_id"],
        schema="analytics",
    )

    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA analytics TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("correlation_history", schema="analytics")
    op.drop_table("correlation_results", schema="analytics")
    op.drop_table("correlation_events", schema="analytics")
    op.drop_table("correlation_analyses", schema="analytics")
