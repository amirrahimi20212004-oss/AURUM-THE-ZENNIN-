"""analytics schema, role, and tables (docs/03 §3; ADR-0041; Milestone
39). Append-only -- `aurum_analytics` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0041
Revises: 0040
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0041"
down_revision: str | None = "0040"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_analytics"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS analytics")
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
        "analyses",
        sa.Column("analysis_id", sa.String(), primary_key=True),
        sa.Column("analysis_name", sa.String(), nullable=False),
        sa.Column("analysis_type", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_analyses_analysis_type", "analyses", ["analysis_type"], schema="analytics"
    )

    op.create_table(
        "analysis_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("analysis_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_analysis_events_analysis_id",
        "analysis_events",
        ["analysis_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_analysis_events_kind", "analysis_events", ["kind"], schema="analytics"
    )

    op.create_table(
        "analysis_executions",
        sa.Column("execution_id", sa.String(), primary_key=True),
        sa.Column("analysis_id", sa.String(), nullable=False),
        sa.Column("execution_identifier", sa.String(), nullable=False),
        sa.Column("dataset_reference", sa.String(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_analysis_executions_analysis_id",
        "analysis_executions",
        ["analysis_id"],
        schema="analytics",
    )

    op.create_table(
        "analysis_results",
        sa.Column("result_id", sa.String(), primary_key=True),
        sa.Column("execution_id", sa.String(), nullable=False),
        sa.Column("result_type", sa.String(), nullable=False),
        sa.Column("result_reference", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="analytics",
    )
    op.create_index(
        "ix_analysis_results_execution_id",
        "analysis_results",
        ["execution_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_analysis_results_result_type",
        "analysis_results",
        ["result_type"],
        schema="analytics",
    )

    op.execute(f"GRANT USAGE ON SCHEMA analytics TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA analytics TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA analytics GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA analytics TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA analytics GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("analysis_results", schema="analytics")
    op.drop_table("analysis_executions", schema="analytics")
    op.drop_table("analysis_events", schema="analytics")
    op.drop_table("analyses", schema="analytics")
    op.execute(f"REVOKE ALL ON SCHEMA analytics FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS analytics CASCADE")
