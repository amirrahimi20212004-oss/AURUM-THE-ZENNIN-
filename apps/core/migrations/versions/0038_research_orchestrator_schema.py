"""research_orchestrator schema, role, and tables (docs/03 §3;
ADR-0038; Milestone 36). Append-only --
`aurum_research_orchestrator` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10).

Revision ID: 0038
Revises: 0037
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0038"
down_revision: str | None = "0037"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research_orchestrator"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS research_orchestrator")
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
        "workflows",
        sa.Column("workflow_id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("workflow_type", sa.String(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflows_workflow_type",
        "workflows",
        ["workflow_type"],
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflows_priority", "workflows", ["priority"], schema="research_orchestrator"
    )

    op.create_table(
        "workflow_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("workflow_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflow_events_workflow_id",
        "workflow_events",
        ["workflow_id"],
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflow_events_kind",
        "workflow_events",
        ["kind"],
        schema="research_orchestrator",
    )

    op.create_table(
        "workflow_steps",
        sa.Column("step_id", sa.String(), primary_key=True),
        sa.Column("workflow_id", sa.String(), nullable=False),
        sa.Column("step_name", sa.String(), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("source_module", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflow_steps_workflow_id",
        "workflow_steps",
        ["workflow_id"],
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflow_steps_source_module",
        "workflow_steps",
        ["source_module"],
        schema="research_orchestrator",
    )

    op.create_table(
        "workflow_dependencies",
        sa.Column("dependency_id", sa.String(), primary_key=True),
        sa.Column("workflow_id", sa.String(), nullable=False),
        sa.Column("depends_on_step", sa.String(), nullable=False),
        sa.Column("required_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflow_dependencies_workflow_id",
        "workflow_dependencies",
        ["workflow_id"],
        schema="research_orchestrator",
    )
    op.create_index(
        "ix_workflow_dependencies_depends_on_step",
        "workflow_dependencies",
        ["depends_on_step"],
        schema="research_orchestrator",
    )

    op.execute(f"GRANT USAGE ON SCHEMA research_orchestrator TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA research_orchestrator TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_orchestrator GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA research_orchestrator TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_orchestrator GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("workflow_dependencies", schema="research_orchestrator")
    op.drop_table("workflow_steps", schema="research_orchestrator")
    op.drop_table("workflow_events", schema="research_orchestrator")
    op.drop_table("workflows", schema="research_orchestrator")
    op.execute(f"REVOKE ALL ON SCHEMA research_orchestrator FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS research_orchestrator CASCADE")
