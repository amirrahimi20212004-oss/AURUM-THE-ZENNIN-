"""The deterministic evidence pipeline (Milestone 17, ADR-0018): pulls
already-terminal, already-persisted trades from `research`/`paper` and
converts each into a permanent `EdgeObservation`, idempotently.

**This is a pull, never a push.** `research.execution.ExecutionSimulator`
and `paper.broker.PaperBroker` are entirely untouched by this milestone
— this module only *reads* their already-computed output
(`research.execution.TradeResult`, `research.experiments.ExperimentRecord`,
`paper.positions.PaperClosedPosition`, `paper.session.PaperSession`) and
never modifies, wraps, or is called from within their own trade-closing
code. This is the direct, disclosed follow-up `aurum_core.edge.
observations`'s own Milestone 16 module docstring named ("Wiring
automatic recording into the live trade-completion path is a deliberate,
disclosed follow-up decision for a future milestone/ADR") — resolved
here by having `edge` reach *into* research/paper's already-persisted
records rather than having research/paper reach *out* into `edge`,
which would have required editing those two foundational, heavily-tested
execution engines. Nothing about entries, exits, fills, risk decisions,
or regime classification is read, recomputed, or altered anywhere in
this module (task brief: "This milestone is NOT allowed to... change
execution behaviour... change fills... modify probabilities").

**Shadow is deliberately absent.** `shadow` never simulates a fill
(ADR-0013's own core guarantee, confirmed by reading `shadow.events` in
full before writing this module: its only R-multiple-shaped field is
`approved_r_multiple` — a *planned* value recorded at decision time,
never a *realised* outcome). There is no terminal trade state in
`shadow` to observe, so — per the task brief's own "(only observational
records where architecturally appropriate)" — there is currently nothing
architecturally appropriate to ingest from it. This module does not
import `shadow` (`apps/core/pyproject.toml`'s import-linter contract
does not permit it), and does not invent a partial/synthetic observation
type to force a fit.

**Idempotency.** `source_reference` is deterministically derived from
the originating trade's own identity (never a random value), and is
uniquely constrained at the database level
(`edge.models.EdgeObservationRow.source_reference`). Every `ingest_*`
function checks for an existing observation under that exact
`source_reference` first and returns it unchanged if found — "processing
the same completed trade multiple times must never create duplicate
observations... must produce byte-identical results" (task brief) is
satisfied by *returning the same row*, never by raising on a retry.

**Validation (fail loudly, never silently repair).** Every `ingest_*`
function raises `EdgeIngestionError` — before ever calling
`record_edge_observation` — for: a trade that never reached a terminal
state (`_TERMINAL_RESEARCH_OUTCOMES`/`_TERMINAL_PAPER_OUTCOMES`); a
trade that never filled (no `entry_time` — "incomplete execution");
mismatched strategy identity between the two objects a caller supplied
("inconsistent timestamps"/metadata); a blank/missing lineage field this
module needs to compute a fingerprint or that the task brief explicitly
named ("unknown feature version", "unknown regime version", "unknown
dataset" — see each function's own docstring for exactly which fields
this applies to, since `paper` genuinely has no hypothesis/experiment/
dataset-manifest/regime-version concept at all, and honest absence there
is not a validation failure); an `exit_time` earlier than `entry_time`
("inconsistent timestamps"); and a duplicate `execution_fingerprint`
under a *different* `source_reference` ("duplicate fingerprint" — a
genuine data anomaly, surfaced as a clear error rather than a raw
`IntegrityError`).
"""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from hashlib import sha256

from sqlalchemy.exc import IntegrityError

from aurum_core.edge.observations import (
    EdgeObservation,
    get_edge_observation_by_source_reference,
    record_edge_observation,
)
from aurum_core.edge.orb import OrbRejectionType, OrbVariant
from aurum_core.paper.positions import PaperClosedPosition
from aurum_core.paper.session import PaperSession
from aurum_core.research.execution import TradeResult
from aurum_core.research.experiments import ExperimentRecord

_TERMINAL_RESEARCH_OUTCOMES = frozenset(
    {"CLOSED_TARGET", "CLOSED_STOP", "UNRESOLVED_DATA_ENDED"}
)
"""`EXPIRED_UNFILLED` is deliberately excluded — that trade never
entered a position (`TradeResult.entry_time is None`), so there is no
execution to observe (task brief: "incomplete execution")."""

_TERMINAL_PAPER_OUTCOMES = frozenset(
    {"CLOSED_TARGET", "CLOSED_STOP", "UNRESOLVED_DATA_ENDED"}
)
"""A `PaperClosedPosition` is, by construction, always the result of a
position that actually opened (`paper.positions.record_position_opened`
ran first) — this set exists as a defensive, explicit check anyway,
matching the identical terminal-outcome discipline research trades use,
never assumed implicitly."""


class EdgeIngestionError(ValueError):
    """Raised by every `ingest_*` function in this module when a
    completed trade cannot be safely converted into an
    `EdgeObservation` — fail loudly, never silently repair (Milestone 17
    VALIDATION)."""


def compute_replay_fingerprint(payload: dict[str, object]) -> str:
    """A deterministic SHA-256 over a canonical (sorted-keys) JSON
    encoding of `payload` — the identical "content-addressed reference"
    pattern already used throughout this platform (`paper.session.
    compute_paper_session_fingerprint`, `challenger.champions.
    compute_champion_fingerprint`, `intelligence.identity.
    compute_classification_ref`). `default=str` handles `Decimal`/
    `datetime` values without any float conversion (never `json.dumps`'s
    own float coercion — every value that reaches this function is
    already a string, int, or explicitly stringified)."""
    return sha256(
        json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def _require_known(value: str | None, *, field_name: str) -> str:
    if value is None or not value.strip():
        raise EdgeIngestionError(
            f"unknown/missing {field_name} — refusing to ingest (fail loudly, "
            "never silently repair)"
        )
    return value


def ingest_completed_research_trade(
    *,
    experiment: ExperimentRecord,
    trade: TradeResult,
    session: str,
    setup_type: str,
    regime_label: str | None = None,
    expected_probability: Decimal | None = None,
    base_probability: Decimal | None = None,
    validation_report_id: str | None = None,
    promotion_state: str | None = None,
    challenger_id: str | None = None,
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
) -> EdgeObservation:
    """Converts one `research` `TradeResult` (plus its owning
    `ExperimentRecord`) into a permanent `EdgeObservation`.
    `session`/`setup_type`/`regime_label`/`expected_probability`/
    `base_probability`/every Smart-Money-Concept and ORB field remain
    explicit, caller-supplied parameters exactly as `edge.observations.
    record_edge_observation` itself already requires — this function
    adds *only* the lineage fields `ExperimentRecord`/`TradeResult`
    themselves already carry, it does not invent a new autonomous-fetch
    path (P-11).

    Raises `EdgeIngestionError` if: `trade.outcome` is not terminal;
    `trade.entry_time` is `None` (never filled); `trade.strategy_id !=
    experiment.strategy_id` (inconsistent metadata); any of
    `experiment.feature_engine_version`/`.feature_vector_schema_version`/
    `.regime_taxonomy_version`/`.regime_engine_version`/
    `.dataset_manifest_id` is blank ("unknown feature version"/"unknown
    regime version"/"unknown dataset"); `trade.candidate_params_hash` is
    blank ("missing fingerprint"); `trade.exit_time` is earlier than
    `trade.entry_time` ("inconsistent timestamps"); or a *different*
    `source_reference` already holds the identical
    `execution_fingerprint` ("duplicate fingerprint").
    """
    if trade.outcome not in _TERMINAL_RESEARCH_OUTCOMES:
        raise EdgeIngestionError(
            f"trade outcome {trade.outcome!r} is not terminal — refusing to ingest"
        )
    if trade.entry_time is None:
        raise EdgeIngestionError(
            "trade never filled (entry_time is None) — incomplete execution, "
            "refusing to ingest"
        )
    if trade.strategy_id != experiment.strategy_id:
        raise EdgeIngestionError(
            f"trade.strategy_id {trade.strategy_id!r} does not match "
            f"experiment.strategy_id {experiment.strategy_id!r} — inconsistent "
            "metadata, refusing to ingest"
        )
    if trade.exit_time is not None and trade.exit_time < trade.entry_time:
        raise EdgeIngestionError(
            f"trade.exit_time {trade.exit_time!r} precedes trade.entry_time "
            f"{trade.entry_time!r} — inconsistent timestamps, refusing to ingest"
        )
    feature_engine_version = _require_known(
        experiment.feature_engine_version, field_name="feature_engine_version"
    )
    feature_vector_schema_version = _require_known(
        experiment.feature_vector_schema_version,
        field_name="feature_vector_schema_version",
    )
    regime_taxonomy_version = _require_known(
        experiment.regime_taxonomy_version, field_name="regime_taxonomy_version"
    )
    regime_engine_version = _require_known(
        experiment.regime_engine_version, field_name="regime_engine_version"
    )
    dataset_manifest_id = _require_known(
        experiment.dataset_manifest_id, field_name="dataset_manifest_id"
    )
    execution_fingerprint = _require_known(
        trade.candidate_params_hash, field_name="candidate_params_hash (fingerprint)"
    )

    source_reference = f"research:{experiment.experiment_id}:{trade.correlation_id}"
    existing = get_edge_observation_by_source_reference(source_reference)
    if existing is not None:
        return existing

    replay_fingerprint = compute_replay_fingerprint(
        {
            "source": "research",
            "experiment_id": experiment.experiment_id,
            "strategy_id": experiment.strategy_id,
            "strategy_version": experiment.strategy_version,
            "parameter_set_version": experiment.parameter_set_version,
            "dataset_manifest_id": dataset_manifest_id,
            "feature_engine_version": feature_engine_version,
            "feature_vector_schema_version": feature_vector_schema_version,
            "regime_taxonomy_version": regime_taxonomy_version,
            "regime_engine_version": regime_engine_version,
            "execution_model_version": experiment.execution_model_version,
            "risk_profile_version": experiment.risk_profile_version,
            "application_commit_hash": experiment.application_commit_hash,
            "random_seed": experiment.random_seed,
        }
    )

    try:
        return record_edge_observation(
            source_reference=source_reference,
            strategy_id=trade.strategy_id,
            setup_type=setup_type,
            direction=trade.direction,
            session=session,
            entry_time=trade.entry_time,
            market_regime=regime_label,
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
            r_multiple=trade.r_multiple,
            holding_time_seconds=_holding_time_seconds(
                trade.entry_time, trade.exit_time
            ),
            mae=trade.mae,
            mfe=trade.mfe,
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
            strategy_version=experiment.strategy_version,
            hypothesis_id=experiment.hypothesis_id,
            experiment_id=experiment.experiment_id,
            family_id=experiment.family_id,
            validation_report_id=validation_report_id,
            promotion_state=promotion_state,
            challenger_id=challenger_id,
            feature_engine_version=feature_engine_version,
            feature_vector_schema_version=feature_vector_schema_version,
            regime_taxonomy_version=regime_taxonomy_version,
            regime_engine_version=regime_engine_version,
            regime_record_ref=trade.regime_record_ref,
            dataset_manifest_id=dataset_manifest_id,
            random_seed=experiment.random_seed,
            replay_fingerprint=replay_fingerprint,
            execution_fingerprint=execution_fingerprint,
        )
    except IntegrityError as exc:
        raise EdgeIngestionError(
            f"duplicate fingerprint or source_reference for {source_reference!r} — "
            "a different observation already claims this execution_fingerprint or "
            "source_reference; refusing to ingest"
        ) from exc


def ingest_completed_paper_position(
    *,
    session: PaperSession,
    position: PaperClosedPosition,
    session_label: str,
    setup_type: str,
    regime_label: str | None = None,
    expected_probability: Decimal | None = None,
    base_probability: Decimal | None = None,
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
) -> EdgeObservation:
    """Converts one `paper` `PaperClosedPosition` (plus its owning
    `PaperSession`) into a permanent `EdgeObservation`. `stop_distance`/
    `target_distance`/`planned_reward_risk_ratio` are derived from the
    position's own `average_price`/`stop_price`/`target_price` — a
    deterministic computation over already-known facts, never a new
    input. Unlike research-sourced observations, `hypothesis_id`/
    `experiment_id`/`family_id`/`dataset_manifest_id`/`random_seed`/
    `regime_taxonomy_version`/`regime_engine_version` stay `None`:
    `paper` genuinely has no hypothesis/experiment/dataset-manifest/
    random-seed concept, and its regime awareness is per-position
    (`regime_record_ref`) not a session-level config version — honest
    absence, never fabricated (P-11). `replay_fingerprint` reuses
    `PaperSession.fingerprint` directly (already a session-scoped
    reproducibility fingerprint, `docs/29` §6.1) rather than computing a
    second one.

    Raises `EdgeIngestionError` if: `position.outcome` is not terminal;
    `position.strategy_id` does not match... (there is no separate
    "owning" strategy record to cross-check against for paper, so this
    function instead requires `session.feature_engine_version`/
    `.feature_vector_schema_version` to be non-blank ("unknown feature
    version") and `position.candidate_params_hash` to be non-blank
    ("missing fingerprint")); `position.closed_at` earlier than
    `position.opened_at` ("inconsistent timestamps"); or a duplicate
    `execution_fingerprint` ("duplicate fingerprint").
    """
    if position.outcome not in _TERMINAL_PAPER_OUTCOMES:
        raise EdgeIngestionError(
            f"position outcome {position.outcome!r} is not terminal — refusing "
            "to ingest"
        )
    if position.closed_at < position.opened_at:
        raise EdgeIngestionError(
            f"position.closed_at {position.closed_at!r} precedes position."
            f"opened_at {position.opened_at!r} — inconsistent timestamps, "
            "refusing to ingest"
        )
    feature_engine_version = _require_known(
        session.feature_engine_version, field_name="feature_engine_version"
    )
    feature_vector_schema_version = _require_known(
        session.feature_vector_schema_version,
        field_name="feature_vector_schema_version",
    )
    execution_fingerprint = _require_known(
        position.candidate_params_hash, field_name="candidate_params_hash (fingerprint)"
    )

    source_reference = f"paper:{session.session_id}:{position.position_id}"
    existing = get_edge_observation_by_source_reference(source_reference)
    if existing is not None:
        return existing

    stop_distance = abs(position.average_price - position.stop_price)
    target_distance = abs(position.target_price - position.average_price)
    planned_reward_risk_ratio = (
        target_distance / stop_distance if stop_distance != 0 else None
    )

    try:
        return record_edge_observation(
            source_reference=source_reference,
            strategy_id=position.strategy_id,
            setup_type=setup_type,
            direction=position.direction,
            session=session_label,
            entry_time=position.opened_at,
            market_regime=regime_label,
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
            expected_probability=expected_probability,
            base_probability=base_probability,
            r_multiple=position.r_multiple,
            holding_time_seconds=position.holding_time_seconds,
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
            strategy_version=position.strategy_version,
            feature_engine_version=feature_engine_version,
            feature_vector_schema_version=feature_vector_schema_version,
            regime_record_ref=position.regime_record_ref,
            replay_fingerprint=session.fingerprint,
            execution_fingerprint=execution_fingerprint,
        )
    except IntegrityError as exc:
        raise EdgeIngestionError(
            f"duplicate fingerprint or source_reference for {source_reference!r} — "
            "a different observation already claims this execution_fingerprint or "
            "source_reference; refusing to ingest"
        ) from exc


def _holding_time_seconds(
    entry_time: datetime, exit_time: datetime | None
) -> int | None:
    """`None` when the trade never resolved to a clean exit (e.g.
    `UNRESOLVED_DATA_ENDED`, which has no `exit_time`) — never a
    fabricated duration."""
    if exit_time is None:
        return None
    return int((exit_time - entry_time).total_seconds())
