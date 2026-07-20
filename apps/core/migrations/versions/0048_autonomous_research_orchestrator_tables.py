"""autonomous-research-orchestrator tables within the *existing*
`research` schema (docs/03 §3; ADR-0048; Milestone 46). No new bounded
context -- same schema `research`, same role `aurum_research` (already
SELECT/INSERT-only via migration `0008`'s own default-privilege grant;
this migration adds explicit grants for the new tables defensively,
mirroring every prior migration's own convention). A third `research`
subpackage alongside `edge_lifecycle` (migration `0046`) and
`opportunity_ranking` (migration `0047`).

Revision ID: 0048
Revises: 0047
Create Date: 2026-07-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0048"
down_revision: str | None = "0047"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "research_tasks",
        sa.Column("research_task_id", sa.String(), primary_key=True),
        sa.Column("task_type", sa.String(), nullable=False),
        sa.Column("edge_id", sa.String(), nullable=True),
        sa.Column("opportunity_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_research_tasks_task_type",
        "research_tasks",
        ["task_type"],
        schema="research",
    )
    op.create_index(
        "ix_research_tasks_edge_id", "research_tasks", ["edge_id"], schema="research"
    )
    op.create_index(
        "ix_research_tasks_opportunity_id",
        "research_tasks",
        ["opportunity_id"],
        schema="research",
    )

    op.create_table(
        "research_task_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("research_task_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_research_task_events_research_task_id",
        "research_task_events",
        ["research_task_id"],
        schema="research",
    )
    op.create_index(
        "ix_research_task_events_kind",
        "research_task_events",
        ["kind"],
        schema="research",
    )

    op.create_table(
        "research_queue_entries",
        sa.Column("research_queue_id", sa.String(), primary_key=True),
        sa.Column("research_task_id", sa.String(), nullable=False),
        sa.Column("task_type", sa.String(), nullable=False),
        sa.Column("priority_score", sa.Numeric(), nullable=False),
        sa.Column("queue_position", sa.Integer(), nullable=False),
        sa.Column("queue_version", sa.Integer(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_research_queue_entries_research_task_id",
        "research_queue_entries",
        ["research_task_id"],
        schema="research",
    )
    op.create_index(
        "ix_research_queue_entries_task_type",
        "research_queue_entries",
        ["task_type"],
        schema="research",
    )
    op.create_index(
        "ix_research_queue_entries_queue_version",
        "research_queue_entries",
        ["queue_version"],
        schema="research",
    )

    op.create_table(
        "research_schedules",
        sa.Column("research_schedule_id", sa.String(), primary_key=True),
        sa.Column("research_task_id", sa.String(), nullable=False),
        sa.Column("priority_score", sa.Numeric(), nullable=False),
        sa.Column("queue_position", sa.Integer(), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_research_schedules_research_task_id",
        "research_schedules",
        ["research_task_id"],
        schema="research",
    )

    op.create_table(
        "research_executions",
        sa.Column("research_execution_id", sa.String(), primary_key=True),
        sa.Column("research_task_id", sa.String(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_seconds", sa.Numeric(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("failure_reason", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_research_executions_research_task_id",
        "research_executions",
        ["research_task_id"],
        schema="research",
    )
    op.create_index(
        "ix_research_executions_outcome",
        "research_executions",
        ["outcome"],
        schema="research",
    )

    op.execute(f"GRANT SELECT, INSERT ON research.research_tasks TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.research_task_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.research_queue_entries TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.research_schedules TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.research_executions TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("research_executions", schema="research")
    op.drop_table("research_schedules", schema="research")
    op.drop_table("research_queue_entries", schema="research")
    op.drop_table("research_task_events", schema="research")
    op.drop_table("research_tasks", schema="research")
