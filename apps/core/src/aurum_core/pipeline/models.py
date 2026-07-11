"""SQLAlchemy models for the `decisions` schema, owned by `pipeline`
alone (docs/03 §3 note: "Sole owner of `decisions`; `signals` does not
write here" — ADR-0006).

Append-only: the `aurum_pipeline` Postgres role has INSERT/SELECT only.

Milestone 4 adds `setup_candidates` (a strategy's proposed order, kept
regardless of what risk/execution later decide) and `risk_decision_refs`
— docs/03 §3's "veto decision records (reference the Risk Engine's own
approval/veto artifact by ID/hash — not a duplicate ledger)": this table
stores only the reference (`candidate_params_hash` +
`risk_profile_version`, `risk`'s own natural key), never the reasons or
sizing themselves, which remain solely `risk`'s (schema `risk`, P-10).
"""

from datetime import datetime

from sqlalchemy import ARRAY, BigInteger, DateTime, Integer, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `decisions` schema only (see
    `aurum_core.registry.models.Base` for why this isn't shared)."""


class NoTradeRecordRow(Base):
    __tablename__ = "no_trade_records"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    record_id: Mapped[str] = mapped_column(String, primary_key=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reason_codes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class FingerprintRow(Base):
    __tablename__ = "fingerprints"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    correlation_id: Mapped[str] = mapped_column(String, primary_key=True)
    clock_mode: Mapped[str] = mapped_column(String, nullable=False)
    evaluation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source_candle_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    configuration_version: Mapped[str] = mapped_column(String, nullable=False)
    dataset_versions: Mapped[str] = mapped_column(String, nullable=False)
    application_commit_hash: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str | None] = mapped_column(String, nullable=True)
    risk_profile_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_definition_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    feature_engine_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_schema_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_vector_schema_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    feature_configuration_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    news_calendar_version: Mapped[str | None] = mapped_column(String, nullable=True)
    rng_seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class SetupCandidateRow(Base):
    """A strategy's proposed order (docs/03 §3: "setup candidates"),
    persisted regardless of what risk/execution later decide — the
    candidate itself is a fact about what the strategy proposed, not an
    outcome (mirrors P-12's "decisions != outcomes")."""

    __tablename__ = "setup_candidates"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    direction: Mapped[str] = mapped_column(String, nullable=False)
    entry_type: Mapped[str] = mapped_column(String, nullable=False)
    entry_price_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    entry_price_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    stop_price_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    stop_price_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    target_price_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    target_price_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    trigger_candle_id: Mapped[str] = mapped_column(String, nullable=False)
    source_candle_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    rule_trace: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    candidate_params_hash: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class EligibilityResultRow(Base):
    """One strategy's Strategy Eligibility Engine outcome for one
    evaluation cycle (Milestone 5) — recorded for *every* registered
    strategy considered, not only the ones that went on to evaluate,
    so an ineligible/unavailable/suspended strategy's reason is never
    silently lost (mirrors `SetupCandidateRow`'s own "the candidate
    itself is a fact" framing, one layer upstream)."""

    __tablename__ = "eligibility_results"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    reason_codes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationResultRow(Base):
    """One candidate's Candidate Validation outcome (Milestone 5) —
    persisted regardless of accept/reject ("nothing disappears"),
    keyed by `setup_id` (the same deterministic candidate-parameters
    hash `SetupCandidateRow.candidate_params_hash` already uses)."""

    __tablename__ = "validation_results"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    setup_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    reason_codes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RankingResultRow(Base):
    """One candidate's Opportunity Ranking Engine outcome (Milestone 5):
    `published` (the one winner), `superseded`, `suppressed_duplicate`,
    or `stale` — every validation-accepted candidate gets a row, so
    "why didn't candidate X get published" is always answerable from
    this table alone."""

    __tablename__ = "ranking_results"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    setup_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason_codes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    ranking_policy_version: Mapped[str] = mapped_column(String, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RiskDecisionRefRow(Base):
    """A reference to `risk`'s own approval/veto artifact — never a
    duplicate ledger (docs/03 §3's explicit note). `decision` is
    denormalised here purely so pipeline-side queries/reports don't need
    a cross-schema read to know approved-vs-vetoed at a glance; the
    reasons/sizing themselves are not copied."""

    __tablename__ = "risk_decision_refs"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    candidate_params_hash: Mapped[str] = mapped_column(String, nullable=False)
    risk_profile_version: Mapped[str] = mapped_column(String, nullable=False)
    decision: Mapped[str] = mapped_column(String, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
