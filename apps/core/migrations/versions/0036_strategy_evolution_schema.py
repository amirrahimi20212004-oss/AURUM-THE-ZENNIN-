"""strategy_evolution schema, role, and tables (docs/03 §3; ADR-0036;
Milestone 34). Append-only -- `aurum_strategy_evolution` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0036
Revises: 0035
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0036"
down_revision: str | None = "0035"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_strategy_evolution"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS strategy_evolution")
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
        "strategies",
        sa.Column("strategy_id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("parent_strategy_id", sa.String(), nullable=True),
        sa.Column("source_hypothesis", sa.String(), nullable=True),
        sa.Column("source_relationship", sa.String(), nullable=True),
        sa.Column("experiment_id", sa.String(), nullable=True),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategies_parent_strategy_id",
        "strategies",
        ["parent_strategy_id"],
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategies_source_hypothesis",
        "strategies",
        ["source_hypothesis"],
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategies_source_relationship",
        "strategies",
        ["source_relationship"],
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategies_experiment_id",
        "strategies",
        ["experiment_id"],
        schema="strategy_evolution",
    )

    op.create_table(
        "strategy_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategy_events_strategy_id",
        "strategy_events",
        ["strategy_id"],
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategy_events_kind",
        "strategy_events",
        ["kind"],
        schema="strategy_evolution",
    )

    op.create_table(
        "strategy_revisions",
        sa.Column("revision_id", sa.String(), primary_key=True),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("revision_number", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("parameter_reference", sa.String(), nullable=True),
        sa.Column("dataset_reference", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategy_revisions_strategy_id",
        "strategy_revisions",
        ["strategy_id"],
        schema="strategy_evolution",
    )

    op.create_table(
        "strategy_evaluations",
        sa.Column("evaluation_id", sa.String(), primary_key=True),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("validation_reference", sa.String(), nullable=True),
        sa.Column("monte_carlo_reference", sa.String(), nullable=True),
        sa.Column("behavioural_reference", sa.String(), nullable=True),
        sa.Column("result", sa.String(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="strategy_evolution",
    )
    op.create_index(
        "ix_strategy_evaluations_strategy_id",
        "strategy_evaluations",
        ["strategy_id"],
        schema="strategy_evolution",
    )

    op.execute(f"GRANT USAGE ON SCHEMA strategy_evolution TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA strategy_evolution TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA strategy_evolution GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA strategy_evolution TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA strategy_evolution GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("strategy_evaluations", schema="strategy_evolution")
    op.drop_table("strategy_revisions", schema="strategy_evolution")
    op.drop_table("strategy_events", schema="strategy_evolution")
    op.drop_table("strategies", schema="strategy_evolution")
    op.execute(f"REVOKE ALL ON SCHEMA strategy_evolution FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS strategy_evolution CASCADE")
