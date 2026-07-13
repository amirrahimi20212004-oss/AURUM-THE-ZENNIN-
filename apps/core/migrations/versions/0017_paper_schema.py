"""paper schema, role, and tables (docs/03 §3; ADR-0014; docs/29;
Milestone 13). Append-only — `aurum_paper` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0017
Revises: 0016
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_paper"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS paper")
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

    # Immutable, insert-once session metadata only (docs/02 P-06 insert-only
    # spirit, mirroring 0016's shadow_sessions exactly) -- lifecycle status
    # (running/halted/completed) is NOT a mutable column here (the
    # `aurum_paper` role has no UPDATE grant); it is derived from the latest
    # "session_status_changed" row in paper_events, exactly mirroring
    # shadow_sessions' own "current state is always the latest event, never
    # a mutation" pattern (docs/29 §6).
    op.create_table(
        "paper_sessions",
        sa.Column("session_id", sa.String(), primary_key=True),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("strategy_versions", JSONB(), nullable=False),
        sa.Column("feature_engine_version", sa.String(), nullable=False),
        sa.Column("feature_vector_schema_version", sa.String(), nullable=False),
        sa.Column("risk_profile_version", sa.String(), nullable=False),
        sa.Column("system_version", sa.String(), nullable=False),
        sa.Column("application_commit_hash", sa.String(), nullable=False),
        sa.Column("fingerprint", sa.String(), nullable=False),
        sa.Column("predecessor_session_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        # docs/29 §6.1: paper-specific fields beyond ShadowSession's own.
        sa.Column("starting_balance_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("starting_balance_scale", sa.SmallInteger(), nullable=False),
        sa.Column("account_currency", sa.String(), nullable=False),
        sa.Column("instrument_metadata_ref", sa.String(), nullable=False),
        sa.Column("cost_assumptions_ref", sa.String(), nullable=False),
        sa.Column("max_staleness_seconds", sa.Integer(), nullable=False),
        schema="paper",
    )

    # One generic, append-only, kind-discriminated event table (docs/29
    # §6.2) -- order lifecycle, ledger entries, position lifecycle, and
    # session status changes all live here, distinguished only by `kind`.
    # Identical shape to 0016's shadow_events.
    op.create_table(
        "paper_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.String(), nullable=False),
        sa.Column("correlation_id", sa.String(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="paper",
    )
    op.create_index(
        "ix_paper_events_session_id", "paper_events", ["session_id"], schema="paper"
    )
    op.create_index("ix_paper_events_kind", "paper_events", ["kind"], schema="paper")
    op.create_index(
        "ix_paper_events_correlation_id",
        "paper_events",
        ["correlation_id"],
        schema="paper",
    )

    op.execute(f"GRANT USAGE ON SCHEMA paper TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA paper TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA paper GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA paper TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA paper GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("paper_events", schema="paper")
    op.drop_table("paper_sessions", schema="paper")
    op.execute(f"REVOKE ALL ON SCHEMA paper FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS paper CASCADE")
