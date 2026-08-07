"""Adds `certification_status`/`integrity_state` to `research_runner.
research_evidence` (additive, nullable -- no existing row is affected).
Needed for the evidence dashboard's "Data health"/"Dataset
certification" sections (task requirement 5) to read a real, already-
captured-at-run-time value rather than re-querying `marketdata` live at
dashboard-build time (which would either duplicate `marketdata.
dataset_certification`'s own certification-status storage or require
re-running `marketdata.integrity.run_integrity_checks`, a real
recomputation with side effects, purely to render a report).

Revision ID: 0057
Revises: 0056
Create Date: 2026-08-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0057"
down_revision: str | None = "0056"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None


def upgrade() -> None:
    op.add_column(
        "research_evidence",
        sa.Column("certification_status", sa.String(), nullable=True),
        schema="research_runner",
    )
    op.add_column(
        "research_evidence",
        sa.Column("integrity_state", sa.String(), nullable=True),
        schema="research_runner",
    )


def downgrade() -> None:
    op.drop_column("research_evidence", "integrity_state", schema="research_runner")
    op.drop_column(
        "research_evidence", "certification_status", schema="research_runner"
    )
