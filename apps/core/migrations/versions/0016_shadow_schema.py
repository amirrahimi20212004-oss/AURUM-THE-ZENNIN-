"""shadow schema, role, and tables (docs/03 §3; ADR-0013; Milestone 12).
Append-only — `aurum_shadow` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10).

Revision ID: 0016
Revises: 0015
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_shadow"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS shadow")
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
    # spirit) -- lifecycle status (running/halted/completed) is NOT a mutable
    # column here (the `aurum_shadow` role has no UPDATE grant); it is derived
    # from the latest "session_status_changed" row in shadow_events, exactly
    # mirroring registry.strategy_state_events' "current state is always the
    # latest event, never a mutation" pattern.
    op.create_table(
        "shadow_sessions",
        sa.Column("session_id", sa.String(), primary_key=True),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("strategy_versions", JSONB(), nullable=False),
        sa.Column("feature_engine_version", sa.String(), nullable=False),
        sa.Column("feature_vector_schema_version", sa.String(), nullable=False),
        sa.Column("risk_profile_version", sa.String(), nullable=False),
        sa.Column("validation_gates_version", sa.String(), nullable=False),
        sa.Column("promotion_logic_version", sa.String(), nullable=False),
        sa.Column("system_version", sa.String(), nullable=False),
        sa.Column("application_commit_hash", sa.String(), nullable=False),
        sa.Column("fingerprint", sa.String(), nullable=False),
        sa.Column("predecessor_session_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="shadow",
    )

    op.create_table(
        "shadow_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.String(), nullable=False),
        sa.Column("correlation_id", sa.String(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="shadow",
    )
    op.create_index(
        "ix_shadow_events_session_id", "shadow_events", ["session_id"], schema="shadow"
    )
    op.create_index(
        "ix_shadow_events_kind", "shadow_events", ["kind"], schema="shadow"
    )
    op.create_index(
        "ix_shadow_events_correlation_id",
        "shadow_events",
        ["correlation_id"],
        schema="shadow",
    )

    op.execute(f"GRANT USAGE ON SCHEMA shadow TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA shadow TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA shadow GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA shadow TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA shadow GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("shadow_events", schema="shadow")
    op.drop_table("shadow_sessions", schema="shadow")
    op.execute(f"REVOKE ALL ON SCHEMA shadow FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS shadow CASCADE")
