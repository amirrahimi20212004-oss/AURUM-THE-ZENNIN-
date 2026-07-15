"""SQLAlchemy models for the `edge` schema (Milestone 16). Append-only
— `aurum_edge` gets SELECT/INSERT only, no UPDATE/DELETE (docs/02
P-06/P-10), identical discipline to every other schema in this
platform. One observation, once recorded, is never edited; a
correction is a new, superseding observation elsewhere in the research
record, never a mutation here.

**Numeric storage convention**: every `Decimal`-typed field is stored
as a plain nullable `String` (exact decimal text, `str(value)` /
`Decimal(value)` round-trip) — the same convention `research.models.
TradeRow` already uses for `r_multiple`/`mae`/`mfe`/`entry_fill_price`/
`exit_price` (as opposed to `risk_decisions`' mantissa+scale pair
columns, reserved for `DecimalValue`-typed exact wire values). Edge
observations are descriptive research data, not wire-exact broker
prices — `TradeRow`'s simpler convention is the right precedent here,
not `risk`'s.
"""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `edge` schema only."""


class EdgeObservationRow(Base):
    """One completed trade's full research observation (Milestone 16
    "EDGE OBSERVATION": "For every completed trade record... Everything
    immutable. Append only."). `observation_id` is the natural key
    (never reused); `source_reference` is an opaque, caller-supplied
    pointer back to whatever produced the underlying trade (an
    `research.experiments` experiment/trade id, a `paper` position id,
    or any other string a future integration supplies) — never a
    cross-schema foreign key (no schema in this platform has one; every
    inter-module reference is an opaque string, e.g. `dataset_manifest_id`,
    `regime_record_ref`)."""

    __tablename__ = "edge_observations"
    __table_args__ = {"schema": "edge"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    observation_id: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    source_reference: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    """Milestone 17: uniquely constrained at the database level (not
    merely indexed) — the structural backbone of ingestion idempotency
    (`edge.ingestion`). Deterministically derived from the originating
    trade's own identity (e.g. `f"research:{experiment_id}:{trade.
    correlation_id}"`), so reprocessing the identical completed trade
    always computes the identical `source_reference` and can never
    produce a second row."""
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # --- Always known for a completed trade -----------------------------
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    setup_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String, nullable=False)
    session: Mapped[str] = mapped_column(String, nullable=False, index=True)
    entry_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False, index=True)
    """ISO weekday of `entry_time`, in UTC: 1=Monday ... 7=Sunday. UTC,
    not session-local — a disclosed, fixed convention (this module does
    not reimplement `docs/07`'s session-boundary logic)."""
    time_of_day_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    """Seconds since UTC midnight on `entry_time`'s own date (0-86399).
    UTC, not session-local, same disclosed convention as `day_of_week`."""
    outcome: Mapped[str] = mapped_column(String, nullable=False, index=True)
    """One of `edge.observations.OUTCOME_VALUES` — `"win"` / `"loss"` /
    `"breakeven"` / `"unresolved"`."""

    # --- Structural/context facts (optional -- not every trade has a
    # meaningful value for every one of these) --------------------------
    market_regime: Mapped[str | None] = mapped_column(String, nullable=True)
    volatility_regime: Mapped[str | None] = mapped_column(String, nullable=True)
    trend_state: Mapped[str | None] = mapped_column(String, nullable=True)
    market_structure_state: Mapped[str | None] = mapped_column(String, nullable=True)
    liquidity_sweep_status: Mapped[str | None] = mapped_column(String, nullable=True)
    orb_status: Mapped[str | None] = mapped_column(String, nullable=True)
    vwap_relationship: Mapped[str | None] = mapped_column(String, nullable=True)
    premium_discount: Mapped[str | None] = mapped_column(String, nullable=True)
    order_block_present: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    fvg_present: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    smt_present: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    equal_highs_lows_present: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    # --- Planned trade geometry (decimal strings) -----------------------
    planned_reward_risk_ratio: Mapped[str | None] = mapped_column(String, nullable=True)
    stop_distance: Mapped[str | None] = mapped_column(String, nullable=True)
    target_distance: Mapped[str | None] = mapped_column(String, nullable=True)
    atr: Mapped[str | None] = mapped_column(String, nullable=True)

    # --- Probability (decimal strings, [0, 1]) --------------------------
    expected_probability: Mapped[str | None] = mapped_column(String, nullable=True)
    base_probability: Mapped[str | None] = mapped_column(String, nullable=True)

    # --- Realised outcome facts ------------------------------------------
    r_multiple: Mapped[str | None] = mapped_column(String, nullable=True)
    holding_time_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mae: Mapped[str | None] = mapped_column(String, nullable=True)
    mfe: Mapped[str | None] = mapped_column(String, nullable=True)
    slippage: Mapped[str | None] = mapped_column(String, nullable=True)
    spread: Mapped[str | None] = mapped_column(String, nullable=True)
    drawdown_contribution: Mapped[str | None] = mapped_column(String, nullable=True)

    # --- ORB research fields (Milestone 16 "ORB RESEARCH SUPPORT";
    # aurum_core.edge.orb) -- all caller-supplied, see that module's own
    # honesty note ---------------------------------------------------------
    orb_variant: Mapped[str | None] = mapped_column(String, nullable=True)
    orb_breakout_confirmed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    orb_retest_occurred: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    orb_false_breakout: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    orb_confirmation_method: Mapped[str | None] = mapped_column(String, nullable=True)
    orb_retest_distance: Mapped[str | None] = mapped_column(String, nullable=True)
    orb_rejection_type: Mapped[str | None] = mapped_column(String, nullable=True)
    orb_time_after_open_seconds: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    # --- Lineage/reference fields (Milestone 17 — the evidence pipeline;
    # "prefer references over duplicated data"). All nullable: a
    # `paper`-sourced observation legitimately has no hypothesis/
    # experiment/family/dataset-manifest/random-seed (those are research
    # concepts), and honest absence is never fabricated (P-11). ---------
    strategy_version: Mapped[str | None] = mapped_column(String, nullable=True)
    hypothesis_id: Mapped[str | None] = mapped_column(String, nullable=True)
    experiment_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    family_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    validation_report_id: Mapped[str | None] = mapped_column(String, nullable=True)
    promotion_state: Mapped[str | None] = mapped_column(String, nullable=True)
    challenger_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    feature_engine_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_vector_schema_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    regime_taxonomy_version: Mapped[str | None] = mapped_column(String, nullable=True)
    regime_engine_version: Mapped[str | None] = mapped_column(String, nullable=True)
    regime_record_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    dataset_manifest_id: Mapped[str | None] = mapped_column(String, nullable=True)
    random_seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    replay_fingerprint: Mapped[str | None] = mapped_column(String, nullable=True)
    execution_fingerprint: Mapped[str | None] = mapped_column(
        String, nullable=True, unique=True
    )
    """Milestone 17: uniquely constrained (nullable-unique — Postgres
    permits any number of `NULL`s under a `UNIQUE` constraint, so
    observations without a computed fingerprint are unaffected). Two
    different `source_reference`s computing the identical
    `execution_fingerprint` would mean two supposedly-different trades
    executed identically — a genuine data anomaly `edge.ingestion`
    fails loudly on ("duplicate fingerprint"), never silently repairs."""
