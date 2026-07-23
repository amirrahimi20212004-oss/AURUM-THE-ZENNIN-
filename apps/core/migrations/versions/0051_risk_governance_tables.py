"""risk-governance tables within the *existing* `portfolio` schema
(docs/03 §3; ADR-0051; Milestone 49). No new bounded context -- same
schema `portfolio`, same role `aurum_portfolio` (already SELECT/INSERT-
only via migration `0026`'s own default-privilege grant; this migration
adds explicit grants for the new tables defensively, mirroring every
prior migration's own convention). A second new `portfolio` subpackage
(`risk_governance`) alongside `capital_allocation` (migration `0050`)
and the existing flat `portfolio.allocation`/`portfolio` submodules --
deliberately named to avoid a conceptual naming collision with the
already-existing, unrelated top-level `aurum_core.risk` bounded context
(Milestone 10; ADR-0051 Context).

Revision ID: 0051
Revises: 0050
Create Date: 2026-07-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0051"
down_revision: str | None = "0050"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_portfolio"


def upgrade() -> None:
    op.create_table(
        "risk_reviews",
        sa.Column("risk_review_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parameters_version", sa.String(), nullable=False),
        sa.Column("overall_governance_score", sa.Numeric(), nullable=False),
        sa.Column("assessments", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_reviews_allocation_set_id",
        "risk_reviews",
        ["allocation_set_id"],
        schema="portfolio",
    )

    op.create_table(
        "risk_review_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("risk_review_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_review_events_risk_review_id",
        "risk_review_events",
        ["risk_review_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_review_events_kind",
        "risk_review_events",
        ["kind"],
        schema="portfolio",
    )

    op.create_table(
        "risk_constraints",
        sa.Column("risk_constraint_id", sa.String(), primary_key=True),
        sa.Column("risk_review_id", sa.String(), nullable=False),
        sa.Column("constraint_type", sa.String(), nullable=False),
        sa.Column("target_reference", sa.String(), nullable=False),
        sa.Column("limit_value", sa.Numeric(), nullable=False),
        sa.Column("observed_value", sa.Numeric(), nullable=False),
        sa.Column("breached", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_constraints_risk_review_id",
        "risk_constraints",
        ["risk_review_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_constraints_constraint_type",
        "risk_constraints",
        ["constraint_type"],
        schema="portfolio",
    )

    op.create_table(
        "risk_violations",
        sa.Column("risk_violation_id", sa.String(), primary_key=True),
        sa.Column("risk_review_id", sa.String(), nullable=False),
        sa.Column("constraint_type", sa.String(), nullable=False),
        sa.Column("observed_value", sa.Numeric(), nullable=False),
        sa.Column("threshold", sa.Numeric(), nullable=False),
        sa.Column("severity", sa.String(), nullable=False),
        sa.Column("recommendation", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_violations_risk_review_id",
        "risk_violations",
        ["risk_review_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_violations_constraint_type",
        "risk_violations",
        ["constraint_type"],
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_violations_severity",
        "risk_violations",
        ["severity"],
        schema="portfolio",
    )

    op.create_table(
        "risk_decisions",
        sa.Column("risk_decision_id", sa.String(), primary_key=True),
        sa.Column("risk_review_id", sa.String(), nullable=False, unique=True),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("reasoning", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_decisions_risk_review_id",
        "risk_decisions",
        ["risk_review_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_decisions_outcome", "risk_decisions", ["outcome"], schema="portfolio"
    )

    op.create_table(
        "risk_review_history",
        sa.Column("risk_review_history_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("previous_risk_review_id", sa.String(), nullable=False),
        sa.Column("new_risk_review_id", sa.String(), nullable=False),
        sa.Column("previous_governance_score", sa.Numeric(), nullable=False),
        sa.Column("new_governance_score", sa.Numeric(), nullable=False),
        sa.Column("previous_outcome", sa.String(), nullable=False),
        sa.Column("new_outcome", sa.String(), nullable=False),
        sa.Column("new_version", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_risk_review_history_allocation_set_id",
        "risk_review_history",
        ["allocation_set_id"],
        schema="portfolio",
    )

    op.execute(f"GRANT SELECT, INSERT ON portfolio.risk_reviews TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.risk_review_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.risk_constraints TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.risk_violations TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.risk_decisions TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.risk_review_history TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("risk_review_history", schema="portfolio")
    op.drop_table("risk_decisions", schema="portfolio")
    op.drop_table("risk_violations", schema="portfolio")
    op.drop_table("risk_constraints", schema="portfolio")
    op.drop_table("risk_review_events", schema="portfolio")
    op.drop_table("risk_reviews", schema="portfolio")
