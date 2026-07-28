"""operator schema, role, and daily-planning tables (docs/03 §3;
ADR-0055; Milestone 53). Append-only -- `aurum_operator` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). Mirrors
`0026_portfolio_schema.py`'s own "new top-level schema + role from
scratch" shape exactly, since `aurum_core.operator` (Milestone 52,
ADR-0054) has owned no schema until now -- `operator_intelligence`
remains schema-less, this migration exists solely for its new sibling
subpackage `daily_planning`.

**Numbered `0054`, not the instruction's own `0055`.** Milestone 51
(`0053_validation_science_tables.py`) is the actual most recent
migration; Milestone 52 (`operator_intelligence`) was deliberately
schema-less by explicit instruction and consumed no migration slot, so
the real next available number is `0054` -- disclosed here rather than
silently matching a now-inconsistent instruction number, the same
renumbering discipline this project has applied to doc/ADR numbers
before (e.g. `docs/33` when `docs/32` was already taken).

Revision ID: 0054
Revises: 0053
Create Date: 2026-07-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0054"
down_revision: str | None = "0053"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_operator"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS operator")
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
        "daily_plan_versions",
        sa.Column("daily_plan_version_id", sa.String(), primary_key=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parameters_version", sa.String(), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("market_outlook", sa.String(), nullable=False),
        sa.Column("overall_readiness", sa.String(), nullable=False),
        sa.Column("primary_focus", sa.String(), nullable=False),
        sa.Column("expected_volatility", sa.String(), nullable=False),
        sa.Column("research_confidence", sa.Numeric(), nullable=True),
        sa.Column("validation_confidence", sa.Numeric(), nullable=True),
        sa.Column("portfolio_readiness", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="operator",
    )
    op.create_index(
        "ix_daily_plan_versions_version",
        "daily_plan_versions",
        ["version"],
        schema="operator",
    )
    op.create_index(
        "ix_daily_plan_versions_plan_date",
        "daily_plan_versions",
        ["plan_date"],
        schema="operator",
    )

    op.create_table(
        "daily_plan_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("daily_plan_version_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="operator",
    )
    op.create_index(
        "ix_daily_plan_events_daily_plan_version_id",
        "daily_plan_events",
        ["daily_plan_version_id"],
        schema="operator",
    )
    op.create_index(
        "ix_daily_plan_events_kind", "daily_plan_events", ["kind"], schema="operator"
    )

    op.create_table(
        "watchlist_entries",
        sa.Column("watchlist_entry_id", sa.String(), primary_key=True),
        sa.Column("daily_plan_version_id", sa.String(), nullable=False),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("asset", sa.String(), nullable=False),
        sa.Column("direction", sa.String(), nullable=False),
        sa.Column("priority_rank", sa.Integer(), nullable=False),
        sa.Column("priority_level", sa.String(), nullable=False),
        sa.Column("readiness_level", sa.String(), nullable=False),
        sa.Column("activation_conditions", sa.String(), nullable=False),
        sa.Column("trigger_zone", sa.String(), nullable=True),
        sa.Column("research_confidence", sa.Numeric(), nullable=True),
        sa.Column("validation_confidence", sa.Numeric(), nullable=True),
        sa.Column("risk_status", sa.String(), nullable=False),
        sa.Column("time_sensitivity", sa.String(), nullable=False),
        sa.Column("invalidation_conditions", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="operator",
    )
    op.create_index(
        "ix_watchlist_entries_daily_plan_version_id",
        "watchlist_entries",
        ["daily_plan_version_id"],
        schema="operator",
    )
    op.create_index(
        "ix_watchlist_entries_opportunity_id",
        "watchlist_entries",
        ["opportunity_id"],
        schema="operator",
    )
    op.create_index(
        "ix_watchlist_entries_priority_level",
        "watchlist_entries",
        ["priority_level"],
        schema="operator",
    )

    op.create_table(
        "daily_planning_evidence",
        sa.Column("daily_planning_evidence_id", sa.String(), primary_key=True),
        sa.Column("daily_plan_version_id", sa.String(), nullable=False),
        sa.Column("evidence_type", sa.String(), nullable=False),
        sa.Column("reference_id", sa.String(), nullable=False),
        sa.Column("claim", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="operator",
    )
    op.create_index(
        "ix_daily_planning_evidence_daily_plan_version_id",
        "daily_planning_evidence",
        ["daily_plan_version_id"],
        schema="operator",
    )
    op.create_index(
        "ix_daily_planning_evidence_evidence_type",
        "daily_planning_evidence",
        ["evidence_type"],
        schema="operator",
    )

    op.execute(f"GRANT USAGE ON SCHEMA operator TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA operator TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA operator GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA operator TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA operator GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("daily_planning_evidence", schema="operator")
    op.drop_table("watchlist_entries", schema="operator")
    op.drop_table("daily_plan_events", schema="operator")
    op.drop_table("daily_plan_versions", schema="operator")
    op.execute(f"REVOKE ALL ON SCHEMA operator FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS operator CASCADE")
