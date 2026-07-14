"""challenger schema, role, and tables (docs/03 §3; ADR-0015; Milestone
14). Append-only — `aurum_challenger` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0018
Revises: 0017
Create Date: 2026-07-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_challenger"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS challenger")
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

    # Immutable champion configurations -- "replacing" a champion is always
    # a new row (a higher champion_number for the same strategy_id), never
    # an update (the aurum_challenger role has no UPDATE grant).
    op.create_table(
        "champions",
        sa.Column("champion_id", sa.String(), primary_key=True),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("champion_number", sa.Integer(), nullable=False),
        sa.Column("parameter_values", JSONB(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("source_challenger_id", sa.String(), nullable=True),
        sa.Column("fingerprint", sa.String(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="challenger",
    )
    op.create_index(
        "ix_challenger_champions_strategy_id",
        "champions",
        ["strategy_id"],
        schema="challenger",
    )

    # Immutable challenger configurations -- exactly one parameter differs
    # from the parent champion's own parameter_values (enforced in
    # aurum_core.challenger.challengers.create_challenger, not by the DB).
    op.create_table(
        "challengers",
        sa.Column("challenger_id", sa.String(), primary_key=True),
        sa.Column("champion_id", sa.String(), nullable=False),
        sa.Column("hypothesis_id", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("varied_parameter_id", sa.String(), nullable=False),
        sa.Column("varied_parameter_display_alias", sa.String(), nullable=False),
        sa.Column("base_value", sa.String(), nullable=False),
        sa.Column("challenger_value", sa.String(), nullable=False),
        sa.Column("parameter_values", JSONB(), nullable=False),
        sa.Column("rationale", sa.String(), nullable=False),
        sa.Column("author", sa.String(), nullable=False),
        sa.Column("fingerprint", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="challenger",
    )
    op.create_index(
        "ix_challenger_challengers_champion_id",
        "challengers",
        ["champion_id"],
        schema="challenger",
    )
    op.create_index(
        "ix_challenger_challengers_hypothesis_id",
        "challengers",
        ["hypothesis_id"],
        schema="challenger",
    )

    # Generic, append-only, kind-discriminated audit trail: lifecycle
    # transitions, validation-stage results, comparison reports, and
    # promotion decisions all live here -- mirrors shadow_events/paper_events.
    op.create_table(
        "challenger_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("subject_id", sa.String(), nullable=False),
        sa.Column("correlation_id", sa.String(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="challenger",
    )
    op.create_index(
        "ix_challenger_events_subject_id",
        "challenger_events",
        ["subject_id"],
        schema="challenger",
    )
    op.create_index(
        "ix_challenger_events_kind", "challenger_events", ["kind"], schema="challenger"
    )
    op.create_index(
        "ix_challenger_events_correlation_id",
        "challenger_events",
        ["correlation_id"],
        schema="challenger",
    )

    op.execute(f"GRANT USAGE ON SCHEMA challenger TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA challenger TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA challenger GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA challenger TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA challenger GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("challenger_events", schema="challenger")
    op.drop_table("challengers", schema="challenger")
    op.drop_table("champions", schema="challenger")
    op.execute(f"REVOKE ALL ON SCHEMA challenger FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS challenger CASCADE")
