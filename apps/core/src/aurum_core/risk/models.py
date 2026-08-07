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
    `"vetoed"`; the size/R-multiple/sizing-detail columns are populated
    only for an approval, `reason_codes` only for a veto — mirrors
    `intelligence.FeatureValueRow`'s OK-vs-non-OK mutual exclusion
    (FE-P12's pattern, applied here). `account_state_ref` and
    `calculation_fingerprint` (Milestone 10, `docs/09` Part E) are
    populated for an approval and for any veto whose evaluator got far
    enough to compute them (nullable either way — never fabricated when
    the underlying precondition itself is what failed)."""

    __tablename__ = "risk_decisions"
    __table_args__ = {"schema": "risk"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    candidate_params_hash: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    risk_profile_version: Mapped[str] = mapped_column(String, nullable=False)
    decision: Mapped[str] = mapped_column(String, nullable=False)
    reason_codes: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    daily_loss_limit_detail: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    """Milestone 15 Part D — populated only for a veto whose
    `reason_codes` includes `DAILY_LOSS_LIMIT`, with one or more of
    `risk.reasons.ALL_DAILY_LOSS_LIMIT_DETAIL_VALUES` (never a code from
    the closed 22-code `reason_codes` vocabulary itself)."""
    venue_profile_id: Mapped[str | None] = mapped_column(String, nullable=True)
    """Milestone 67 (`docs/09` §11) — populated for both an approval and
    a veto whenever a `risk.venue.VenueProfile` was supplied to the
    evaluator; `None` when none was."""
    venue_constraint_violation_detail: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    """Milestone 67 — populated only for a veto whose `reason_codes`
    includes `VENUE_CONSTRAINT_VIOLATION`, with one or more open-vocabulary
    short codes from whichever `risk.venue.VenueConstraintCheck`(s) fired
    (see `risk.reasons.VENUE_CONSTRAINT_VIOLATION`'s own docstring)."""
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
    account_state_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    instrument_metadata_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    cost_assumptions_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    calculation_fingerprint: Mapped[str | None] = mapped_column(String, nullable=True)
    entry_price_mantissa: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    entry_price_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    stop_price_mantissa: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    stop_price_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    target_price_mantissa: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    target_price_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    stop_distance_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    stop_distance_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    risk_fraction_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    risk_fraction_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    cash_risk_mantissa: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    cash_risk_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    estimated_execution_cost_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    estimated_execution_cost_scale: Mapped[int | None] = mapped_column(
        SmallInteger, nullable=True
    )
    margin_requirement_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    margin_requirement_scale: Mapped[int | None] = mapped_column(
        SmallInteger, nullable=True
    )
    resulting_total_open_risk_mantissa: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    resulting_total_open_risk_scale: Mapped[int | None] = mapped_column(
        SmallInteger, nullable=True
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
