"""registry.strategy_registrations / strategy_state_events (Milestone 5
Strategy Registry). Same schema/role as 0001; only adds tables.

Revision ID: 0012
Revises: 0011
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_registry"


def upgrade() -> None:
    op.create_table(
        "strategy_registrations",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("implementation_status", sa.String(), nullable=False),
        sa.Column("supported_regimes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("prohibited_regimes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("supported_sessions", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("required_features", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("required_market_context", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("required_news_context", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="registry",
    )
    op.create_index(
        "ix_strategy_registrations_strategy_id",
        "strategy_registrations",
        ["strategy_id"],
        schema="registry",
    )
    op.create_unique_constraint(
        "uq_strategy_registrations_strategy_id_version",
        "strategy_registrations",
        ["strategy_id", "version"],
        schema="registry",
    )

    op.create_table(
        "strategy_state_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("validation_status", sa.String(), nullable=False),
        sa.Column("research_status", sa.String(), nullable=False),
        sa.Column("health_state", sa.String(), nullable=False),
        sa.Column("activation_state", sa.String(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        schema="registry",
    )
    op.create_index(
        "ix_strategy_state_events_strategy_id",
        "strategy_state_events",
        ["strategy_id"],
        schema="registry",
    )

    op.execute(f"GRANT SELECT, INSERT ON registry.strategy_registrations TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON registry.strategy_state_events TO {_ROLE}")
    op.execute(f"GRANT USAGE ON registry.strategy_state_events_id_seq TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("strategy_state_events", schema="registry")
    op.drop_table("strategy_registrations", schema="registry")
