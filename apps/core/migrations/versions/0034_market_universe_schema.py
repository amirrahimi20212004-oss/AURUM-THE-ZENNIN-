"""market_universe schema, role, and tables (docs/03 §3; ADR-0034;
Milestone 32). Append-only -- `aurum_market_universe` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0034
Revises: 0033
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0034"
down_revision: str | None = "0033"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_market_universe"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS market_universe")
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
        "markets",
        sa.Column("market_id", sa.String(), primary_key=True),
        sa.Column("symbol", sa.String(), nullable=False, unique=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("asset_class", sa.String(), nullable=False),
        sa.Column("exchange", sa.String(), nullable=False),
        sa.Column("currency", sa.String(), nullable=False),
        sa.Column("country", sa.String(), nullable=False),
        sa.Column("sector", sa.String(), nullable=True),
        sa.Column("industry", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="market_universe",
    )
    op.create_index(
        "ix_markets_symbol", "markets", ["symbol"], schema="market_universe"
    )
    op.create_index(
        "ix_markets_asset_class", "markets", ["asset_class"], schema="market_universe"
    )
    op.create_index(
        "ix_markets_exchange", "markets", ["exchange"], schema="market_universe"
    )
    op.create_index(
        "ix_markets_currency", "markets", ["currency"], schema="market_universe"
    )

    op.create_table(
        "market_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("market_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="market_universe",
    )
    op.create_index(
        "ix_market_events_market_id",
        "market_events",
        ["market_id"],
        schema="market_universe",
    )
    op.create_index(
        "ix_market_events_kind", "market_events", ["kind"], schema="market_universe"
    )

    op.create_table(
        "relationships",
        sa.Column("relationship_id", sa.String(), primary_key=True),
        sa.Column("market_a_id", sa.String(), nullable=False),
        sa.Column("market_b_id", sa.String(), nullable=False),
        sa.Column("relationship_type", sa.String(), nullable=False),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        schema="market_universe",
    )
    op.create_index(
        "ix_relationships_market_a_id",
        "relationships",
        ["market_a_id"],
        schema="market_universe",
    )
    op.create_index(
        "ix_relationships_market_b_id",
        "relationships",
        ["market_b_id"],
        schema="market_universe",
    )
    op.create_index(
        "ix_relationships_relationship_type",
        "relationships",
        ["relationship_type"],
        schema="market_universe",
    )

    op.create_table(
        "relationship_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("relationship_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="market_universe",
    )
    op.create_index(
        "ix_relationship_events_relationship_id",
        "relationship_events",
        ["relationship_id"],
        schema="market_universe",
    )
    op.create_index(
        "ix_relationship_events_kind",
        "relationship_events",
        ["kind"],
        schema="market_universe",
    )

    op.execute(f"GRANT USAGE ON SCHEMA market_universe TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA market_universe TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA market_universe GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA market_universe TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA market_universe GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("relationship_events", schema="market_universe")
    op.drop_table("relationships", schema="market_universe")
    op.drop_table("market_events", schema="market_universe")
    op.drop_table("markets", schema="market_universe")
    op.execute(f"REVOKE ALL ON SCHEMA market_universe FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS market_universe CASCADE")
