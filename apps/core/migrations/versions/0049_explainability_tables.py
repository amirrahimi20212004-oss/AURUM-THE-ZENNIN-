"""explainability tables within the *existing* `research` schema
(docs/03 §3; ADR-0049; Milestone 47). No new bounded context -- same
schema `research`, same role `aurum_research` (already SELECT/INSERT-
only via migration `0008`'s own default-privilege grant; this migration
adds explicit grants for the new tables defensively, mirroring every
prior migration's own convention). A fourth `research` subpackage
alongside `edge_lifecycle` (migration `0046`), `opportunity_ranking`
(migration `0047`), and `autonomous_orchestrator` (migration `0048`).

Revision ID: 0049
Revises: 0048
Create Date: 2026-07-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0049"
down_revision: str | None = "0048"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "explanations",
        sa.Column("explanation_id", sa.String(), primary_key=True),
        sa.Column("target_type", sa.String(), nullable=False),
        sa.Column("target_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("target_status_at_generation", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_explanations_target_type",
        "explanations",
        ["target_type"],
        schema="research",
    )
    op.create_index(
        "ix_explanations_target_id", "explanations", ["target_id"], schema="research"
    )

    op.create_table(
        "explanation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("explanation_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_explanation_events_explanation_id",
        "explanation_events",
        ["explanation_id"],
        schema="research",
    )
    op.create_index(
        "ix_explanation_events_kind", "explanation_events", ["kind"], schema="research"
    )

    op.create_table(
        "explanation_sections",
        sa.Column("explanation_section_id", sa.String(), primary_key=True),
        sa.Column("explanation_id", sa.String(), nullable=False),
        sa.Column("section_type", sa.String(), nullable=False),
        sa.Column("content", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_explanation_sections_explanation_id",
        "explanation_sections",
        ["explanation_id"],
        schema="research",
    )
    op.create_index(
        "ix_explanation_sections_section_type",
        "explanation_sections",
        ["section_type"],
        schema="research",
    )

    op.create_table(
        "explanation_evidence",
        sa.Column("explanation_evidence_id", sa.String(), primary_key=True),
        sa.Column("explanation_id", sa.String(), nullable=False),
        sa.Column("analysis_type", sa.String(), nullable=False),
        sa.Column("analysis_reference", sa.String(), nullable=False),
        sa.Column("contribution_score", sa.Numeric(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_explanation_evidence_explanation_id",
        "explanation_evidence",
        ["explanation_id"],
        schema="research",
    )

    op.execute(f"GRANT SELECT, INSERT ON research.explanations TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.explanation_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.explanation_sections TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.explanation_evidence TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("explanation_evidence", schema="research")
    op.drop_table("explanation_sections", schema="research")
    op.drop_table("explanation_events", schema="research")
    op.drop_table("explanations", schema="research")
