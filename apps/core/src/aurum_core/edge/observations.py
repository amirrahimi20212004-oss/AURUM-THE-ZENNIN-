"""Edge Observations — the append-only research record every completed
trade becomes (Milestone 16 "EDGE OBSERVATION": "Every trade should
become a research observation... Everything immutable. Append only.").

**Scope and honesty statement, read before calling `record_edge_observation`**:
this module never reaches into `research`/`paper`/`shadow` to *discover*
completed trades itself — every field is an explicit, caller-supplied
parameter, the identical "explicit input, never autonomously fetched"
discipline `docs/08`'s `AccountState`/`PortfolioState` already
established for facts this platform's other modules construct and pass
in, not facts a module reaches out and gathers on its own. This keeps
`edge` genuinely decoupled (it imports nothing from `research`, `paper`,
`intelligence`, `risk`, or any other `aurum_core` module — see the
package `__init__.py` and `apps/core/pyproject.toml`'s import-linter
contract) and, more importantly, means this milestone does **not**
modify `research.execution.ExecutionSimulator` or `paper.broker.
PaperBroker` to call out to a brand-new module on every trade close —
doing so would be exactly the kind of silent architecture change the
task brief's own instructions prohibit ("Do not silently change
existing architecture"). Wiring automatic recording into the live
trade-completion path is a deliberate, disclosed **follow-up decision**
for a future milestone/ADR, not something this one does quietly.

Several fields this module accepts — every Smart-Money-Concept-style
field (`order_block_present`, `fvg_present`, `smt_present`,
`equal_highs_lows_present`, `liquidity_sweep_status`, `vwap_relationship`,
`premium_discount`, `market_structure_state`) and every ORB-specific
field (`aurum_core.edge.orb`) — have **no detector anywhere in this
codebase**. `docs/17`/`docs/18`'s feature catalogues do not define
order blocks, fair-value gaps, SMT divergence, or premium/discount
zones, and `strategies.opening_drive` (the only ORB-adjacent strategy
that exists) is a different, single-window drive detector, not a
multi-timeframe classical-ORB classifier. Recording these fields here
does not imply this platform can compute them — it means a human
researcher (or a future, separately-scoped detector) supplies them, and
`edge` records exactly what it is told, never more (P-11: no fabricated
data).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from sqlalchemy import select

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.edge.db import session_scope
from aurum_core.edge.models import EdgeObservationRow
from aurum_core.edge.orb import (
    OrbRejectionType,
    OrbVariant,
    is_valid_orb_rejection_type,
    is_valid_orb_variant,
)

Direction = Literal["long", "short"]
Outcome = Literal["win", "loss", "breakeven", "unresolved"]

OUTCOME_VALUES: frozenset[str] = frozenset({"win", "loss", "breakeven", "unresolved"})
_VALID_DIRECTIONS: frozenset[str] = frozenset({"long", "short"})


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _require_unit_probability(value: Decimal | None, *, field_name: str) -> None:
    if value is not None and not (Decimal(0) <= value <= Decimal(1)):
        raise ValueError(f"{field_name} must be within [0, 1], got {value}")


def _derive_outcome(r_multiple: Decimal | None) -> Outcome:
    """The single source of truth for `outcome` — always derived from
    `r_multiple`'s sign, never trusted as a separately caller-supplied
    field, so a stored observation can never contradict its own R value
    (the same "never trust redundant caller-supplied bookkeeping"
    discipline `research.experiments.create_experiment` already applies
    to `trial_number`)."""
    if r_multiple is None:
        return "unresolved"
    if r_multiple > 0:
        return "win"
    if r_multiple < 0:
        return "loss"
    return "breakeven"


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeObservation:
    observation_id: str
    source_reference: str
    recorded_at: datetime

    strategy_id: str
    setup_type: str
    direction: Direction
    session: str
    entry_time: datetime
    day_of_week: int
    """ISO weekday of `entry_time`, UTC: 1=Monday ... 7=Sunday."""
    time_of_day_seconds: int
    """Seconds since UTC midnight on `entry_time`'s own date."""
    outcome: Outcome

    market_regime: str | None = None
    volatility_regime: str | None = None
    trend_state: str | None = None
    market_structure_state: str | None = None
    liquidity_sweep_status: str | None = None
    orb_status: str | None = None
    vwap_relationship: str | None = None
    premium_discount: str | None = None
    order_block_present: bool | None = None
    fvg_present: bool | None = None
    smt_present: bool | None = None
    equal_highs_lows_present: bool | None = None

    planned_reward_risk_ratio: Decimal | None = None
    stop_distance: Decimal | None = None
    target_distance: Decimal | None = None
    atr: Decimal | None = None

    expected_probability: Decimal | None = None
    base_probability: Decimal | None = None

    r_multiple: Decimal | None = None
    holding_time_seconds: int | None = None
    mae: Decimal | None = None
    mfe: Decimal | None = None
    slippage: Decimal | None = None
    spread: Decimal | None = None
    drawdown_contribution: Decimal | None = None

    orb_variant: OrbVariant | None = None
    orb_breakout_confirmed: bool | None = None
    orb_retest_occurred: bool | None = None
    orb_false_breakout: bool | None = None
    orb_confirmation_method: str | None = None
    orb_retest_distance: Decimal | None = None
    orb_rejection_type: OrbRejectionType | None = None
    orb_time_after_open_seconds: int | None = None

    strategy_version: str | None = None
    hypothesis_id: str | None = None
    experiment_id: str | None = None
    family_id: str | None = None
    validation_report_id: str | None = None
    promotion_state: str | None = None
    challenger_id: str | None = None
    feature_engine_version: str | None = None
    feature_vector_schema_version: str | None = None
    regime_taxonomy_version: str | None = None
    regime_engine_version: str | None = None
    regime_record_ref: str | None = None
    dataset_manifest_id: str | None = None
    random_seed: int | None = None
    replay_fingerprint: str | None = None
    execution_fingerprint: str | None = None

    def __post_init__(self) -> None:
        _require_nonempty(self.observation_id, field_name="observation_id")
        _require_nonempty(self.source_reference, field_name="source_reference")
        _require_nonempty(self.strategy_id, field_name="strategy_id")
        _require_nonempty(self.setup_type, field_name="setup_type")
        _require_nonempty(self.session, field_name="session")
        require_utc(self.recorded_at, field_name="recorded_at")
        require_utc(self.entry_time, field_name="entry_time")
        if self.direction not in _VALID_DIRECTIONS:
            raise ValueError(
                f"direction must be one of {sorted(_VALID_DIRECTIONS)}, "
                f"got {self.direction!r}"
            )
        if self.outcome not in OUTCOME_VALUES:
            raise ValueError(
                f"outcome must be one of {sorted(OUTCOME_VALUES)}, got {self.outcome!r}"
            )
        if not 1 <= self.day_of_week <= 7:
            raise ValueError(
                f"day_of_week must be within [1, 7], got {self.day_of_week}"
            )
        if not 0 <= self.time_of_day_seconds <= 86399:
            raise ValueError(
                "time_of_day_seconds must be within [0, 86399], got "
                f"{self.time_of_day_seconds}"
            )
        _require_unit_probability(
            self.expected_probability, field_name="expected_probability"
        )
        _require_unit_probability(self.base_probability, field_name="base_probability")
        if self.orb_variant is not None and not is_valid_orb_variant(self.orb_variant):
            raise ValueError(f"orb_variant {self.orb_variant!r} is not recognised")
        if self.orb_rejection_type is not None and not is_valid_orb_rejection_type(
            self.orb_rejection_type
        ):
            raise ValueError(
                f"orb_rejection_type {self.orb_rejection_type!r} is not recognised"
            )
        if self.holding_time_seconds is not None and self.holding_time_seconds < 0:
            raise ValueError("holding_time_seconds must be >= 0")
        if (
            self.orb_time_after_open_seconds is not None
            and self.orb_time_after_open_seconds < 0
        ):
            raise ValueError("orb_time_after_open_seconds must be >= 0")
        for value, field_name in (
            (self.strategy_version, "strategy_version"),
            (self.hypothesis_id, "hypothesis_id"),
            (self.experiment_id, "experiment_id"),
            (self.family_id, "family_id"),
            (self.validation_report_id, "validation_report_id"),
            (self.promotion_state, "promotion_state"),
            (self.challenger_id, "challenger_id"),
            (self.feature_engine_version, "feature_engine_version"),
            (self.feature_vector_schema_version, "feature_vector_schema_version"),
            (self.regime_taxonomy_version, "regime_taxonomy_version"),
            (self.regime_engine_version, "regime_engine_version"),
            (self.regime_record_ref, "regime_record_ref"),
            (self.dataset_manifest_id, "dataset_manifest_id"),
            (self.replay_fingerprint, "replay_fingerprint"),
            (self.execution_fingerprint, "execution_fingerprint"),
        ):
            if value is not None and not value.strip():
                raise ValueError(
                    f"{field_name} must be None or a non-empty string, got {value!r}"
                )
        if self.random_seed is not None and self.random_seed < 0:
            raise ValueError("random_seed must be >= 0")


def record_edge_observation(
    *,
    source_reference: str,
    strategy_id: str,
    setup_type: str,
    direction: Direction,
    session: str,
    entry_time: datetime,
    market_regime: str | None = None,
    volatility_regime: str | None = None,
    trend_state: str | None = None,
    market_structure_state: str | None = None,
    liquidity_sweep_status: str | None = None,
    orb_status: str | None = None,
    vwap_relationship: str | None = None,
    premium_discount: str | None = None,
    order_block_present: bool | None = None,
    fvg_present: bool | None = None,
    smt_present: bool | None = None,
    equal_highs_lows_present: bool | None = None,
    planned_reward_risk_ratio: Decimal | None = None,
    stop_distance: Decimal | None = None,
    target_distance: Decimal | None = None,
    atr: Decimal | None = None,
    expected_probability: Decimal | None = None,
    base_probability: Decimal | None = None,
    r_multiple: Decimal | None = None,
    holding_time_seconds: int | None = None,
    mae: Decimal | None = None,
    mfe: Decimal | None = None,
    slippage: Decimal | None = None,
    spread: Decimal | None = None,
    drawdown_contribution: Decimal | None = None,
    orb_variant: OrbVariant | None = None,
    orb_breakout_confirmed: bool | None = None,
    orb_retest_occurred: bool | None = None,
    orb_false_breakout: bool | None = None,
    orb_confirmation_method: str | None = None,
    orb_retest_distance: Decimal | None = None,
    orb_rejection_type: OrbRejectionType | None = None,
    orb_time_after_open_seconds: int | None = None,
    strategy_version: str | None = None,
    hypothesis_id: str | None = None,
    experiment_id: str | None = None,
    family_id: str | None = None,
    validation_report_id: str | None = None,
    promotion_state: str | None = None,
    challenger_id: str | None = None,
    feature_engine_version: str | None = None,
    feature_vector_schema_version: str | None = None,
    regime_taxonomy_version: str | None = None,
    regime_engine_version: str | None = None,
    regime_record_ref: str | None = None,
    dataset_manifest_id: str | None = None,
    random_seed: int | None = None,
    replay_fingerprint: str | None = None,
    execution_fingerprint: str | None = None,
) -> EdgeObservation:
    """Records one completed trade as a permanent, immutable research
    observation. `day_of_week`/`time_of_day_seconds` are always derived
    from `entry_time` here (never caller-supplied — a single source of
    truth, so they can never drift from the timestamp they describe);
    `outcome` is always derived from `r_multiple`'s sign (see
    `_derive_outcome`) for the identical reason."""
    require_utc(entry_time, field_name="entry_time")
    observation = EdgeObservation(
        observation_id=new_id(),
        source_reference=source_reference,
        recorded_at=datetime.now(UTC),
        strategy_id=strategy_id,
        setup_type=setup_type,
        direction=direction,
        session=session,
        entry_time=entry_time,
        day_of_week=entry_time.isoweekday(),
        time_of_day_seconds=(
            entry_time.hour * 3600 + entry_time.minute * 60 + entry_time.second
        ),
        outcome=_derive_outcome(r_multiple),
        market_regime=market_regime,
        volatility_regime=volatility_regime,
        trend_state=trend_state,
        market_structure_state=market_structure_state,
        liquidity_sweep_status=liquidity_sweep_status,
        orb_status=orb_status,
        vwap_relationship=vwap_relationship,
        premium_discount=premium_discount,
        order_block_present=order_block_present,
        fvg_present=fvg_present,
        smt_present=smt_present,
        equal_highs_lows_present=equal_highs_lows_present,
        planned_reward_risk_ratio=planned_reward_risk_ratio,
        stop_distance=stop_distance,
        target_distance=target_distance,
        atr=atr,
        expected_probability=expected_probability,
        base_probability=base_probability,
        r_multiple=r_multiple,
        holding_time_seconds=holding_time_seconds,
        mae=mae,
        mfe=mfe,
        slippage=slippage,
        spread=spread,
        drawdown_contribution=drawdown_contribution,
        orb_variant=orb_variant,
        orb_breakout_confirmed=orb_breakout_confirmed,
        orb_retest_occurred=orb_retest_occurred,
        orb_false_breakout=orb_false_breakout,
        orb_confirmation_method=orb_confirmation_method,
        orb_retest_distance=orb_retest_distance,
        orb_rejection_type=orb_rejection_type,
        orb_time_after_open_seconds=orb_time_after_open_seconds,
        strategy_version=strategy_version,
        hypothesis_id=hypothesis_id,
        experiment_id=experiment_id,
        family_id=family_id,
        validation_report_id=validation_report_id,
        promotion_state=promotion_state,
        challenger_id=challenger_id,
        feature_engine_version=feature_engine_version,
        feature_vector_schema_version=feature_vector_schema_version,
        regime_taxonomy_version=regime_taxonomy_version,
        regime_engine_version=regime_engine_version,
        regime_record_ref=regime_record_ref,
        dataset_manifest_id=dataset_manifest_id,
        random_seed=random_seed,
        replay_fingerprint=replay_fingerprint,
        execution_fingerprint=execution_fingerprint,
    )
    with session_scope() as db_session:
        db_session.add(_to_row(observation))
    return observation


def get_edge_observation(observation_id: str) -> EdgeObservation:
    with session_scope() as db_session:
        row = db_session.execute(
            select(EdgeObservationRow).where(
                EdgeObservationRow.observation_id == observation_id
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no edge observation for observation_id={observation_id!r}"
            )
        return _row_to_observation(row)


def get_edge_observation_by_source_reference(
    source_reference: str,
) -> EdgeObservation | None:
    """`None` when no observation has ever been recorded for this
    `source_reference` — the idempotency check `edge.ingestion` performs
    before every insert (Milestone 17: "Processing the same completed
    trade multiple times must never create duplicate observations").
    """
    with session_scope() as db_session:
        row = db_session.execute(
            select(EdgeObservationRow).where(
                EdgeObservationRow.source_reference == source_reference
            )
        ).scalar_one_or_none()
        return _row_to_observation(row) if row is not None else None


def list_edge_observations(
    *,
    strategy_id: str | None = None,
    setup_type: str | None = None,
) -> tuple[EdgeObservation, ...]:
    """Every observation matching the given filters, in `recorded_at`
    (insertion) order — the same "append order is the natural, honest
    order" convention `research.list_experiments_for_family`/`shadow.
    list_shadow_events` already use. Every calibration/metric/report
    function in this package consumes exactly this list, never a second
    query path."""
    with session_scope() as db_session:
        query = select(EdgeObservationRow).order_by(EdgeObservationRow.id)
        if strategy_id is not None:
            query = query.where(EdgeObservationRow.strategy_id == strategy_id)
        if setup_type is not None:
            query = query.where(EdgeObservationRow.setup_type == setup_type)
        rows = db_session.execute(query).scalars().all()
        return tuple(_row_to_observation(row) for row in rows)


def _decimal_or_none(value: str | None) -> Decimal | None:
    return Decimal(value) if value is not None else None


def _to_row(observation: EdgeObservation) -> EdgeObservationRow:
    return EdgeObservationRow(
        observation_id=observation.observation_id,
        source_reference=observation.source_reference,
        recorded_at=observation.recorded_at,
        strategy_id=observation.strategy_id,
        setup_type=observation.setup_type,
        direction=observation.direction,
        session=observation.session,
        entry_time=observation.entry_time,
        day_of_week=observation.day_of_week,
        time_of_day_seconds=observation.time_of_day_seconds,
        outcome=observation.outcome,
        market_regime=observation.market_regime,
        volatility_regime=observation.volatility_regime,
        trend_state=observation.trend_state,
        market_structure_state=observation.market_structure_state,
        liquidity_sweep_status=observation.liquidity_sweep_status,
        orb_status=observation.orb_status,
        vwap_relationship=observation.vwap_relationship,
        premium_discount=observation.premium_discount,
        order_block_present=observation.order_block_present,
        fvg_present=observation.fvg_present,
        smt_present=observation.smt_present,
        equal_highs_lows_present=observation.equal_highs_lows_present,
        planned_reward_risk_ratio=(
            str(observation.planned_reward_risk_ratio)
            if observation.planned_reward_risk_ratio is not None
            else None
        ),
        stop_distance=(
            str(observation.stop_distance)
            if observation.stop_distance is not None
            else None
        ),
        target_distance=(
            str(observation.target_distance)
            if observation.target_distance is not None
            else None
        ),
        atr=str(observation.atr) if observation.atr is not None else None,
        expected_probability=(
            str(observation.expected_probability)
            if observation.expected_probability is not None
            else None
        ),
        base_probability=(
            str(observation.base_probability)
            if observation.base_probability is not None
            else None
        ),
        r_multiple=(
            str(observation.r_multiple) if observation.r_multiple is not None else None
        ),
        holding_time_seconds=observation.holding_time_seconds,
        mae=str(observation.mae) if observation.mae is not None else None,
        mfe=str(observation.mfe) if observation.mfe is not None else None,
        slippage=(
            str(observation.slippage) if observation.slippage is not None else None
        ),
        spread=str(observation.spread) if observation.spread is not None else None,
        drawdown_contribution=(
            str(observation.drawdown_contribution)
            if observation.drawdown_contribution is not None
            else None
        ),
        orb_variant=observation.orb_variant,
        orb_breakout_confirmed=observation.orb_breakout_confirmed,
        orb_retest_occurred=observation.orb_retest_occurred,
        orb_false_breakout=observation.orb_false_breakout,
        orb_confirmation_method=observation.orb_confirmation_method,
        orb_retest_distance=(
            str(observation.orb_retest_distance)
            if observation.orb_retest_distance is not None
            else None
        ),
        orb_rejection_type=observation.orb_rejection_type,
        orb_time_after_open_seconds=observation.orb_time_after_open_seconds,
        strategy_version=observation.strategy_version,
        hypothesis_id=observation.hypothesis_id,
        experiment_id=observation.experiment_id,
        family_id=observation.family_id,
        validation_report_id=observation.validation_report_id,
        promotion_state=observation.promotion_state,
        challenger_id=observation.challenger_id,
        feature_engine_version=observation.feature_engine_version,
        feature_vector_schema_version=observation.feature_vector_schema_version,
        regime_taxonomy_version=observation.regime_taxonomy_version,
        regime_engine_version=observation.regime_engine_version,
        regime_record_ref=observation.regime_record_ref,
        dataset_manifest_id=observation.dataset_manifest_id,
        random_seed=observation.random_seed,
        replay_fingerprint=observation.replay_fingerprint,
        execution_fingerprint=observation.execution_fingerprint,
    )


def _row_to_observation(row: EdgeObservationRow) -> EdgeObservation:
    return EdgeObservation(
        observation_id=row.observation_id,
        source_reference=row.source_reference,
        recorded_at=row.recorded_at,
        strategy_id=row.strategy_id,
        setup_type=row.setup_type,
        direction=row.direction,  # type: ignore[arg-type]
        session=row.session,
        entry_time=row.entry_time,
        day_of_week=row.day_of_week,
        time_of_day_seconds=row.time_of_day_seconds,
        outcome=row.outcome,  # type: ignore[arg-type]
        market_regime=row.market_regime,
        volatility_regime=row.volatility_regime,
        trend_state=row.trend_state,
        market_structure_state=row.market_structure_state,
        liquidity_sweep_status=row.liquidity_sweep_status,
        orb_status=row.orb_status,
        vwap_relationship=row.vwap_relationship,
        premium_discount=row.premium_discount,
        order_block_present=row.order_block_present,
        fvg_present=row.fvg_present,
        smt_present=row.smt_present,
        equal_highs_lows_present=row.equal_highs_lows_present,
        planned_reward_risk_ratio=_decimal_or_none(row.planned_reward_risk_ratio),
        stop_distance=_decimal_or_none(row.stop_distance),
        target_distance=_decimal_or_none(row.target_distance),
        atr=_decimal_or_none(row.atr),
        expected_probability=_decimal_or_none(row.expected_probability),
        base_probability=_decimal_or_none(row.base_probability),
        r_multiple=_decimal_or_none(row.r_multiple),
        holding_time_seconds=row.holding_time_seconds,
        mae=_decimal_or_none(row.mae),
        mfe=_decimal_or_none(row.mfe),
        slippage=_decimal_or_none(row.slippage),
        spread=_decimal_or_none(row.spread),
        drawdown_contribution=_decimal_or_none(row.drawdown_contribution),
        orb_variant=row.orb_variant,  # type: ignore[arg-type]
        orb_breakout_confirmed=row.orb_breakout_confirmed,
        orb_retest_occurred=row.orb_retest_occurred,
        orb_false_breakout=row.orb_false_breakout,
        orb_confirmation_method=row.orb_confirmation_method,
        orb_retest_distance=_decimal_or_none(row.orb_retest_distance),
        orb_rejection_type=row.orb_rejection_type,  # type: ignore[arg-type]
        orb_time_after_open_seconds=row.orb_time_after_open_seconds,
        strategy_version=row.strategy_version,
        hypothesis_id=row.hypothesis_id,
        experiment_id=row.experiment_id,
        family_id=row.family_id,
        validation_report_id=row.validation_report_id,
        promotion_state=row.promotion_state,
        challenger_id=row.challenger_id,
        feature_engine_version=row.feature_engine_version,
        feature_vector_schema_version=row.feature_vector_schema_version,
        regime_taxonomy_version=row.regime_taxonomy_version,
        regime_engine_version=row.regime_engine_version,
        regime_record_ref=row.regime_record_ref,
        dataset_manifest_id=row.dataset_manifest_id,
        random_seed=row.random_seed,
        replay_fingerprint=row.replay_fingerprint,
        execution_fingerprint=row.execution_fingerprint,
    )
