"""SQLAlchemy models for the `risk` schema (docs/03 §3: "risk state,
approval records"). Append-only — `aurum_risk` gets SELECT/INSERT only,
no UPDATE/DELETE (docs/02 P-06/P-10): a re-evaluation of the same
candidate is a new row only if it doesn't already exist for that exact
`(candidate_params_hash, risk_profile_version)` pair (idempotent
insert), never a mutation of one that does.
"""

from datetime import datetime

from sqlalchemy import ARRAY, BigInteger, DateTime, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `risk` schema only."""


class RiskDecisionRow(Base):
    """One risk evaluation (DOC-03 §8). `decision` is `"approved"` or
    `"vetoed"`; the size/R-multiple columns are populated only for an
    approval, `reason_codes` only for a veto — mirrors
    `intelligence.FeatureValueRow`'s OK-vs-non-OK mutual exclusion
    (FE-P12's pattern, applied here)."""

    __tablename__ = "risk_decisions"
    __table_args__ = {"schema": "risk"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    candidate_params_hash: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    risk_profile_version: Mapped[str] = mapped_column(String, nullable=False)
    decision: Mapped[str] = mapped_column(String, nullable=False)
    reason_codes: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    approved_size_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    approved_size_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    approved_r_multiple_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    approved_r_multiple_scale: Mapped[int | None] = mapped_column(
        SmallInteger, nullable=True
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
