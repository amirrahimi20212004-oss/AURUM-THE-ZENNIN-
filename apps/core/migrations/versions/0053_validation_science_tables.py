"""validation-science tables within the *existing* `research` schema
(docs/03 §3; ADR-0053; Milestone 51). No new bounded context -- same
schema `research`, same role `aurum_research` (already SELECT/INSERT-only
via migration `0026`'s own default-privilege grant; this migration adds
explicit grants for the new tables defensively, mirroring every prior
migration's own convention). A new `research` subpackage
(`validation_science`) alongside `edge_lifecycle` (migration `0046`),
`opportunity_ranking` (migration `0047`), `autonomous_orchestrator`
(migration `0048`), `explainability` (migration `0049`), and the
existing flat `research.validation` module -- deliberately named to
avoid a conceptual naming collision with both the already-existing flat
`research.validation` module and the unrelated top-level
`aurum_core.validation_evidence_engine` bounded context (ADR-0053
Context).

Revision ID: 0053
Revises: 0052
Create Date: 2026-07-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0053"
down_revision: str | None = "0052"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "validation_studies",
        sa.Column("validation_study_id", sa.String(), primary_key=True),
        sa.Column("target_type", sa.String(), nullable=False),
        sa.Column("target_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parameters_version", sa.String(), nullable=False),
        sa.Column("overall_validation_score", sa.Numeric(), nullable=False),
        sa.Column("assessments", JSONB(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("reasoning", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_studies_target_type",
        "validation_studies",
        ["target_type"],
        schema="research",
    )
    op.create_index(
        "ix_validation_studies_target_id",
        "validation_studies",
        ["target_id"],
        schema="research",
    )
    op.create_index(
        "ix_validation_studies_outcome",
        "validation_studies",
        ["outcome"],
        schema="research",
    )

    op.create_table(
        "validation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("validation_study_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_events_validation_study_id",
        "validation_events",
        ["validation_study_id"],
        schema="research",
    )
    op.create_index(
        "ix_validation_events_kind", "validation_events", ["kind"], schema="research"
    )

    op.create_table(
        "validation_results",
        sa.Column("validation_result_id", sa.String(), primary_key=True),
        sa.Column("validation_study_id", sa.String(), nullable=False),
        sa.Column("metric_type", sa.String(), nullable=False),
        sa.Column("value", sa.Numeric(), nullable=True),
        sa.Column("narrative", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_results_validation_study_id",
        "validation_results",
        ["validation_study_id"],
        schema="research",
    )
    op.create_index(
        "ix_validation_results_metric_type",
        "validation_results",
        ["metric_type"],
        schema="research",
    )

    op.create_table(
        "validation_scores",
        sa.Column("validation_score_id", sa.String(), primary_key=True),
        sa.Column("validation_study_id", sa.String(), nullable=False),
        sa.Column("dimension_type", sa.String(), nullable=False),
        sa.Column("value", sa.Numeric(), nullable=False),
        sa.Column("narrative", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_scores_validation_study_id",
        "validation_scores",
        ["validation_study_id"],
        schema="research",
    )
    op.create_index(
        "ix_validation_scores_dimension_type",
        "validation_scores",
        ["dimension_type"],
        schema="research",
    )

    op.create_table(
        "validation_evidence",
        sa.Column("validation_evidence_id", sa.String(), primary_key=True),
        sa.Column("validation_study_id", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("evidence_type", sa.String(), nullable=False),
        sa.Column("value", sa.Numeric(), nullable=True),
        sa.Column("detected", sa.Boolean(), nullable=True),
        sa.Column("narrative", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_evidence_validation_study_id",
        "validation_evidence",
        ["validation_study_id"],
        schema="research",
    )
    op.create_index(
        "ix_validation_evidence_category",
        "validation_evidence",
        ["category"],
        schema="research",
    )
    op.create_index(
        "ix_validation_evidence_evidence_type",
        "validation_evidence",
        ["evidence_type"],
        schema="research",
    )

    op.create_table(
        "validation_snapshots",
        sa.Column("validation_snapshot_id", sa.String(), primary_key=True),
        sa.Column("validation_study_id", sa.String(), nullable=False, unique=True),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("statistical_findings", sa.String(), nullable=False),
        sa.Column("bias_findings", sa.String(), nullable=False),
        sa.Column("robustness_findings", sa.String(), nullable=False),
        sa.Column("failure_conditions", sa.String(), nullable=False),
        sa.Column("confidence_assessment", sa.String(), nullable=False),
        sa.Column("recommendation", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_snapshots_validation_study_id",
        "validation_snapshots",
        ["validation_study_id"],
        schema="research",
    )

    op.create_table(
        "validation_history",
        sa.Column("validation_history_id", sa.String(), primary_key=True),
        sa.Column("target_type", sa.String(), nullable=False),
        sa.Column("target_id", sa.String(), nullable=False),
        sa.Column("previous_validation_study_id", sa.String(), nullable=False),
        sa.Column("new_validation_study_id", sa.String(), nullable=False),
        sa.Column("previous_score", sa.Numeric(), nullable=False),
        sa.Column("new_score", sa.Numeric(), nullable=False),
        sa.Column("previous_outcome", sa.String(), nullable=False),
        sa.Column("new_outcome", sa.String(), nullable=False),
        sa.Column("new_version", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_history_target_type",
        "validation_history",
        ["target_type"],
        schema="research",
    )
    op.create_index(
        "ix_validation_history_target_id",
        "validation_history",
        ["target_id"],
        schema="research",
    )

    op.create_table(
        "validation_reports",
        sa.Column("validation_report_id", sa.String(), primary_key=True),
        sa.Column("validation_study_id", sa.String(), nullable=False, unique=True),
        sa.Column("report_text", sa.String(), nullable=False),
        sa.Column("metrics_summary", JSONB(), nullable=False),
        sa.Column("scores_summary", JSONB(), nullable=False),
        sa.Column("evidence_summary", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_validation_reports_validation_study_id",
        "validation_reports",
        ["validation_study_id"],
        schema="research",
    )

    op.execute(f"GRANT SELECT, INSERT ON research.validation_studies TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_results TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_scores TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_evidence TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_snapshots TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_history TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.validation_reports TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("validation_reports", schema="research")
    op.drop_table("validation_history", schema="research")
    op.drop_table("validation_snapshots", schema="research")
    op.drop_table("validation_evidence", schema="research")
    op.drop_table("validation_scores", schema="research")
    op.drop_table("validation_results", schema="research")
    op.drop_table("validation_events", schema="research")
    op.drop_table("validation_studies", schema="research")
