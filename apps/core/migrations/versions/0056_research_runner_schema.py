"""research_runner schema, role, and tables (docs/03 §3; Milestone
"ResearchRunner — Continuous Research Operating Infrastructure").
Append-only -- `aurum_research_runner` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10). Mirrors `0054_daily_planning_schema.py`
and `0028_research_scheduler_schema.py`'s own "new top-level schema +
role from scratch" shape exactly.

Revision ID: 0056
Revises: 0055
Create Date: 2026-08-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0056"
down_revision: str | None = "0055"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research_runner"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS research_runner")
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
        "research_campaigns",
        sa.Column("campaign_definition_id", sa.String(), primary_key=True),
        sa.Column("campaign_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("inputs", JSONB(), nullable=False),
        sa.Column("outputs", JSONB(), nullable=False),
        sa.Column("assumptions", JSONB(), nullable=False),
        sa.Column("required_datasets", JSONB(), nullable=False),
        sa.Column("generated_reports", JSONB(), nullable=False),
        sa.Column("success_criteria", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="research_runner",
    )
    op.create_index(
        "ix_research_campaigns_campaign_id",
        "research_campaigns",
        ["campaign_id"],
        schema="research_runner",
    )
    op.create_index(
        "ix_research_campaigns_version",
        "research_campaigns",
        ["version"],
        schema="research_runner",
    )

    op.create_table(
        "research_runs",
        sa.Column("run_id", sa.String(), primary_key=True),
        sa.Column("campaign_id", sa.String(), nullable=False),
        sa.Column("campaign_definition_id", sa.String(), nullable=False),
        sa.Column("as_of", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("outcome", sa.String(), nullable=True),
        sa.Column("failed_stage", sa.String(), nullable=True),
        sa.Column("failure_reason", sa.String(), nullable=True),
        schema="research_runner",
    )
    op.create_index(
        "ix_research_runs_campaign_id",
        "research_runs",
        ["campaign_id"],
        schema="research_runner",
    )
    op.create_index(
        "ix_research_runs_started_at",
        "research_runs",
        ["started_at"],
        schema="research_runner",
    )

    op.create_table(
        "research_run_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_runner",
    )
    op.create_index(
        "ix_research_run_events_run_id",
        "research_run_events",
        ["run_id"],
        schema="research_runner",
    )
    op.create_index(
        "ix_research_run_events_kind",
        "research_run_events",
        ["kind"],
        schema="research_runner",
    )

    op.create_table(
        "research_reports",
        sa.Column("report_id", sa.String(), primary_key=True),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("report_type", sa.String(), nullable=False),
        sa.Column("document", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_runner",
    )
    op.create_index(
        "ix_research_reports_run_id",
        "research_reports",
        ["run_id"],
        schema="research_runner",
    )
    op.create_index(
        "ix_research_reports_report_type",
        "research_reports",
        ["report_type"],
        schema="research_runner",
    )

    op.create_table(
        "research_evidence",
        sa.Column("evidence_id", sa.String(), primary_key=True),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("campaign_id", sa.String(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("timeframe", sa.String(), nullable=False),
        sa.Column("dataset_manifest_id", sa.String(), nullable=True),
        sa.Column("dataset_certification_id", sa.String(), nullable=True),
        sa.Column("feature_engine_version", sa.String(), nullable=True),
        sa.Column("regime_engine_version", sa.String(), nullable=True),
        sa.Column("regime_taxonomy_version", sa.String(), nullable=True),
        sa.Column("report_id", sa.String(), nullable=True),
        sa.Column("confidence_summary", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_runner",
    )
    op.create_index(
        "ix_research_evidence_run_id",
        "research_evidence",
        ["run_id"],
        schema="research_runner",
    )
    op.create_index(
        "ix_research_evidence_campaign_id",
        "research_evidence",
        ["campaign_id"],
        schema="research_runner",
    )
    op.create_index(
        "ix_research_evidence_created_at",
        "research_evidence",
        ["created_at"],
        schema="research_runner",
    )

    op.execute(f"GRANT USAGE ON SCHEMA research_runner TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA research_runner TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_runner "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA research_runner TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_runner "
        f"GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("research_evidence", schema="research_runner")
    op.drop_table("research_reports", schema="research_runner")
    op.drop_table("research_run_events", schema="research_runner")
    op.drop_table("research_runs", schema="research_runner")
    op.drop_table("research_campaigns", schema="research_runner")
    op.execute(f"REVOKE ALL ON SCHEMA research_runner FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS research_runner CASCADE")
