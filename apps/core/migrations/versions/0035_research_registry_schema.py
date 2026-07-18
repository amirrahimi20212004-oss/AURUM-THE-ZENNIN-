"""research_registry schema, role, and tables (docs/03 §3; ADR-0035;
Milestone 33). Append-only -- `aurum_research_registry` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0035
Revises: 0034
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0035"
down_revision: str | None = "0034"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research_registry"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS research_registry")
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
        "experiments",
        sa.Column("experiment_id", sa.String(), primary_key=True),
        sa.Column("experiment_name", sa.String(), nullable=False),
        sa.Column("experiment_type", sa.String(), nullable=False),
        sa.Column("source_module", sa.String(), nullable=False),
        sa.Column("related_hypothesis", sa.String(), nullable=True),
        sa.Column("related_relationship", sa.String(), nullable=True),
        sa.Column("related_strategy", sa.String(), nullable=True),
        sa.Column("dataset_reference", sa.String(), nullable=True),
        sa.Column("parameter_reference", sa.String(), nullable=True),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_registry",
    )
    op.create_index(
        "ix_experiments_experiment_type",
        "experiments",
        ["experiment_type"],
        schema="research_registry",
    )
    op.create_index(
        "ix_experiments_source_module",
        "experiments",
        ["source_module"],
        schema="research_registry",
    )
    op.create_index(
        "ix_experiments_related_hypothesis",
        "experiments",
        ["related_hypothesis"],
        schema="research_registry",
    )
    op.create_index(
        "ix_experiments_related_relationship",
        "experiments",
        ["related_relationship"],
        schema="research_registry",
    )

    op.create_table(
        "experiment_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_registry",
    )
    op.create_index(
        "ix_experiment_events_experiment_id",
        "experiment_events",
        ["experiment_id"],
        schema="research_registry",
    )
    op.create_index(
        "ix_experiment_events_kind",
        "experiment_events",
        ["kind"],
        schema="research_registry",
    )

    op.create_table(
        "experiment_results",
        sa.Column("result_id", sa.String(), primary_key=True),
        sa.Column("experiment_id", sa.String(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("validation_status", sa.String(), nullable=False),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("evidence_references", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research_registry",
    )
    op.create_index(
        "ix_experiment_results_experiment_id",
        "experiment_results",
        ["experiment_id"],
        schema="research_registry",
    )

    op.execute(f"GRANT USAGE ON SCHEMA research_registry TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA research_registry TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_registry GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA research_registry TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA research_registry GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("experiment_results", schema="research_registry")
    op.drop_table("experiment_events", schema="research_registry")
    op.drop_table("experiments", schema="research_registry")
    op.execute(f"REVOKE ALL ON SCHEMA research_registry FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS research_registry CASCADE")
