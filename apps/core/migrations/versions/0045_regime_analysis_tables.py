"""regime tables within the *existing* `analytics` schema (docs/03 §3;
ADR-0045; Milestone 43). No new bounded context -- same schema
`analytics`, same role `aurum_analytics` (already SELECT/INSERT-only via
migration `0041`'s own default-privilege grant; this migration adds
explicit grants for the new tables defensively, mirroring every prior
migration's own convention).

Revision ID: 0045
Revises: 0044
Create Date: 2026-07-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0045"
down_revision: str | None = "0044"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_analytics"


def upgrade() -> None:
    op.create_table(
        "regime_analyses",
        sa.Column("regime_analysis_id", sa.String(), primary_key=True),
        sa.Column("analysis_id", sa.String(), nullable=False),
        sa.Column("regime_method", sa.String(), nullable=False),
        sa.Column("dataset_reference", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_regime_analyses_analysis_id",
        "regime_analyses",
        ["analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_regime_analyses_regime_method",
        "regime_analyses",
        ["regime_method"],
        schema="analytics",
    )

    op.create_table(
        "regime_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("regime_analysis_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_regime_events_regime_analysis_id",
        "regime_events",
        ["regime_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_regime_events_kind", "regime_events", ["kind"], schema="analytics"
    )

    op.create_table(
        "regime_results",
        sa.Column("regime_result_id", sa.String(), primary_key=True),
        sa.Column("regime_analysis_id", sa.String(), nullable=False),
        sa.Column("analysis_method", sa.String(), nullable=False),
        sa.Column("regime_classification", sa.String(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("transition_detected", sa.Boolean(), nullable=False),
        sa.Column("transition_strength", sa.Numeric(), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=False),
        sa.Column("analysis_version", sa.String(), nullable=False),
        sa.Column("execution_reference", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_regime_results_regime_analysis_id",
        "regime_results",
        ["regime_analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_regime_results_analysis_method",
        "regime_results",
        ["analysis_method"],
        schema="analytics",
    )
    op.create_index(
        "ix_regime_results_regime_classification",
        "regime_results",
        ["regime_classification"],
        schema="analytics",
    )
    op.create_index(
        "ix_regime_results_execution_reference",
        "regime_results",
        ["execution_reference"],
        schema="analytics",
    )

    op.create_table(
        "regime_history",
        sa.Column("history_id", sa.String(), primary_key=True),
        sa.Column("regime_analysis_id", sa.String(), nullable=False),
        sa.Column("previous_result_id", sa.String(), nullable=False),
        sa.Column("new_result_id", sa.String(), nullable=False),
        sa.Column("previous_regime_classification", sa.String(), nullable=False),
        sa.Column("new_regime_classification", sa.String(), nullable=False),
        sa.Column("previous_confidence", sa.Numeric(), nullable=False),
        sa.Column("new_confidence", sa.Numeric(), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_regime_history_regime_analysis_id",
        "regime_history",
        ["regime_analysis_id"],
        schema="analytics",
    )

    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA analytics TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("regime_history", schema="analytics")
    op.drop_table("regime_results", schema="analytics")
    op.drop_table("regime_events", schema="analytics")
    op.drop_table("regime_analyses", schema="analytics")
