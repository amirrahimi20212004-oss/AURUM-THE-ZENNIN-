"""behavioural_finance schema, role, and tables (docs/03 §3; ADR-0033;
Milestone 31). Append-only -- `aurum_behavioural_finance` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0033
Revises: 0032
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0033"
down_revision: str | None = "0032"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_behavioural_finance"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS behavioural_finance")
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
        "observations",
        sa.Column("observation_id", sa.String(), primary_key=True),
        sa.Column("observation_type", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("related_assets", JSONB(), nullable=False),
        sa.Column("market_regime", sa.String(), nullable=True),
        sa.Column("related_relationships", JSONB(), nullable=False),
        sa.Column("related_hypotheses", JSONB(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        schema="behavioural_finance",
    )
    op.create_index(
        "ix_observations_observation_type",
        "observations",
        ["observation_type"],
        schema="behavioural_finance",
    )
    op.create_index(
        "ix_observations_market_regime",
        "observations",
        ["market_regime"],
        schema="behavioural_finance",
    )

    op.create_table(
        "observation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("observation_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="behavioural_finance",
    )
    op.create_index(
        "ix_observation_events_observation_id",
        "observation_events",
        ["observation_id"],
        schema="behavioural_finance",
    )
    op.create_index(
        "ix_observation_events_kind",
        "observation_events",
        ["kind"],
        schema="behavioural_finance",
    )

    op.execute(f"GRANT USAGE ON SCHEMA behavioural_finance TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA behavioural_finance TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA behavioural_finance GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA behavioural_finance TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA behavioural_finance GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("observation_events", schema="behavioural_finance")
    op.drop_table("observations", schema="behavioural_finance")
    op.execute(f"REVOKE ALL ON SCHEMA behavioural_finance FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS behavioural_finance CASCADE")
