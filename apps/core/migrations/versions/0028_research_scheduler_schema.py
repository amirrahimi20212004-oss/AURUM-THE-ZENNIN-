"""research_scheduler schema, role, and tables (docs/03 §3; ADR-0028;
Milestone 26). Append-only -- `aurum_research_scheduler` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0028
Revises: 0027
Create Date: 2026-07-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0028"
down_revision: str | None = "0027"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research_scheduler"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS research_scheduler")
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
        "research_jobs",
        sa.Column("job_id", sa.String(), primary_key=True),
        sa.Column("research_domain", sa.String(), nullable=False),
        sa.Column("manual_priority", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dependencies", JSONB(), nullable=False),
        schema="research_scheduler",
    )
    op.create_index(
        "ix_research_jobs_research_domain",
        "research_jobs",
        ["research_domain"],
        schema="research_scheduler",
    )

    op.create_table(
        "research_scheduler_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_scheduler",
    )
    op.create_index(
        "ix_research_scheduler_events_job_id",
        "research_scheduler_events",
        ["job_id"],
        schema="research_scheduler",
    )
    op.create_index(
        "ix_research_scheduler_events_kind",
        "research_scheduler_events",
        ["kind"],
        schema="research_scheduler",
    )

    op.execute(f"GRANT USAGE ON SCHEMA research_scheduler TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA research_scheduler TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_scheduler GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA research_scheduler TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_scheduler GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("research_scheduler_events", schema="research_scheduler")
    op.drop_table("research_jobs", schema="research_scheduler")
    op.execute(f"REVOKE ALL ON SCHEMA research_scheduler FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS research_scheduler CASCADE")
