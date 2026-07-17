"""monte_carlo_scenario_engine schema, role, and tables (docs/03 §3;
ADR-0032; Milestone 30). Append-only --
`aurum_monte_carlo_scenario_engine` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0032
Revises: 0031
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0032"
down_revision: str | None = "0031"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_monte_carlo_scenario_engine"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS monte_carlo_scenario_engine")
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
        "simulations",
        sa.Column("simulation_id", sa.String(), primary_key=True),
        sa.Column("related_hypothesis_id", sa.String(), nullable=False),
        sa.Column("related_scenario_id", sa.String(), nullable=True),
        sa.Column("simulation_type", sa.String(), nullable=False),
        sa.Column("num_iterations", sa.Integer(), nullable=False),
        sa.Column("random_seed", sa.Integer(), nullable=False),
        sa.Column("confidence_level", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_simulations_related_hypothesis_id",
        "simulations",
        ["related_hypothesis_id"],
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_simulations_related_scenario_id",
        "simulations",
        ["related_scenario_id"],
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_simulations_simulation_type",
        "simulations",
        ["simulation_type"],
        schema="monte_carlo_scenario_engine",
    )

    op.create_table(
        "simulation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("simulation_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_simulation_events_simulation_id",
        "simulation_events",
        ["simulation_id"],
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_simulation_events_kind",
        "simulation_events",
        ["kind"],
        schema="monte_carlo_scenario_engine",
    )

    op.create_table(
        "scenarios",
        sa.Column("scenario_id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("scenario_type", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_scenarios_scenario_type",
        "scenarios",
        ["scenario_type"],
        schema="monte_carlo_scenario_engine",
    )

    op.create_table(
        "scenario_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("scenario_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_scenario_events_scenario_id",
        "scenario_events",
        ["scenario_id"],
        schema="monte_carlo_scenario_engine",
    )
    op.create_index(
        "ix_scenario_events_kind",
        "scenario_events",
        ["kind"],
        schema="monte_carlo_scenario_engine",
    )

    op.execute(f"GRANT USAGE ON SCHEMA monte_carlo_scenario_engine TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA monte_carlo_scenario_engine TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA monte_carlo_scenario_engine GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(
        f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA monte_carlo_scenario_engine TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA monte_carlo_scenario_engine GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("scenario_events", schema="monte_carlo_scenario_engine")
    op.drop_table("scenarios", schema="monte_carlo_scenario_engine")
    op.drop_table("simulation_events", schema="monte_carlo_scenario_engine")
    op.drop_table("simulations", schema="monte_carlo_scenario_engine")
    op.execute(f"REVOKE ALL ON SCHEMA monte_carlo_scenario_engine FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS monte_carlo_scenario_engine CASCADE")
