"""decision-authorization tables within the *existing* `portfolio`
schema (docs/03 §3; ADR-0052; Milestone 50). No new bounded context --
same schema `portfolio`, same role `aurum_portfolio` (already
SELECT/INSERT-only via migration `0026`'s own default-privilege grant;
this migration adds explicit grants for the new tables defensively,
mirroring every prior migration's own convention). A third new
`portfolio` subpackage (`decision_authorization`) alongside
`capital_allocation` (migration `0050`), `risk_governance` (migration
`0051`), and the existing flat `portfolio.allocation`/`portfolio`
submodules -- deliberately named to avoid a conceptual naming collision
with the already-existing, unrelated top-level `aurum_core
.decision_engine` bounded context (Milestone 38; ADR-0052 Context).

Revision ID: 0052
Revises: 0051
Create Date: 2026-07-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0052"
down_revision: str | None = "0051"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_portfolio"


def upgrade() -> None:
    op.create_table(
        "decisions",
        sa.Column("decision_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("risk_review_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parameters_version", sa.String(), nullable=False),
        sa.Column("overall_decision_score", sa.Numeric(), nullable=False),
        sa.Column("assessments", JSONB(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("reasoning", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_decisions_allocation_set_id",
        "decisions",
        ["allocation_set_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_decisions_risk_review_id", "decisions", ["risk_review_id"], schema="portfolio"
    )
    op.create_index(
        "ix_decisions_outcome", "decisions", ["outcome"], schema="portfolio"
    )

    op.create_table(
        "decision_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_events_decision_id",
        "decision_events",
        ["decision_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_events_kind", "decision_events", ["kind"], schema="portfolio"
    )

    op.create_table(
        "decision_reasons",
        sa.Column("decision_reason_id", sa.String(), primary_key=True),
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("reason_type", sa.String(), nullable=False),
        sa.Column("value", sa.Numeric(), nullable=False),
        sa.Column("narrative", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_reasons_decision_id",
        "decision_reasons",
        ["decision_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_reasons_reason_type",
        "decision_reasons",
        ["reason_type"],
        schema="portfolio",
    )

    op.create_table(
        "decision_snapshots",
        sa.Column("decision_snapshot_id", sa.String(), primary_key=True),
        sa.Column("decision_id", sa.String(), nullable=False, unique=True),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("supporting_evidence", JSONB(), nullable=False),
        sa.Column("allocation_summary", sa.String(), nullable=False),
        sa.Column("risk_summary", sa.String(), nullable=False),
        sa.Column("decision_reasoning", sa.String(), nullable=False),
        sa.Column("publication_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_snapshots_decision_id",
        "decision_snapshots",
        ["decision_id"],
        schema="portfolio",
    )

    op.create_table(
        "decision_history",
        sa.Column("decision_history_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("previous_decision_id", sa.String(), nullable=False),
        sa.Column("new_decision_id", sa.String(), nullable=False),
        sa.Column("previous_score", sa.Numeric(), nullable=False),
        sa.Column("new_score", sa.Numeric(), nullable=False),
        sa.Column("previous_outcome", sa.String(), nullable=False),
        sa.Column("new_outcome", sa.String(), nullable=False),
        sa.Column("new_version", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_history_allocation_set_id",
        "decision_history",
        ["allocation_set_id"],
        schema="portfolio",
    )

    op.create_table(
        "decision_audits",
        sa.Column("decision_audit_id", sa.String(), primary_key=True),
        sa.Column("decision_id", sa.String(), nullable=False, unique=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("allocation_set_version", sa.Integer(), nullable=False),
        sa.Column("risk_review_id", sa.String(), nullable=False),
        sa.Column("risk_review_version", sa.Integer(), nullable=False),
        sa.Column("opportunity_ranking_count", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_decision_audits_decision_id",
        "decision_audits",
        ["decision_id"],
        schema="portfolio",
    )

    op.execute(f"GRANT SELECT, INSERT ON portfolio.decisions TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.decision_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.decision_reasons TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.decision_snapshots TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.decision_history TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.decision_audits TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("decision_audits", schema="portfolio")
    op.drop_table("decision_history", schema="portfolio")
    op.drop_table("decision_snapshots", schema="portfolio")
    op.drop_table("decision_reasons", schema="portfolio")
    op.drop_table("decision_events", schema="portfolio")
    op.drop_table("decisions", schema="portfolio")
