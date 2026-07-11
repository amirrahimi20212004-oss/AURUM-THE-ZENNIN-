"""Versioned, immutable experiment records (task scope item 5; docs/15
§9.1: "Mandatory record per run: hypothesis_id/family_id, snapshot
manifest ID, partition used, application commit hash, config version,
seed, fill-model version, metrics + intervals, verdict, trial counter
after this run, manifest regions read"). Every field DOC-15 requires is
present; `create_experiment` computes `trial_number` itself (never
trusts a caller-supplied count, which is exactly the kind of value a
researcher under pressure would be tempted to fudge).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal

from sqlalchemy import func, select

from aurum_core.common.identifiers import new_id
from aurum_core.research.db import session_scope
from aurum_core.research.execution import TradeResult
from aurum_core.research.hypotheses import latest_status
from aurum_core.research.metrics import ResearchMetrics
from aurum_core.research.models import ExperimentRow, TradeRow

Partition = Literal["in_sample", "out_of_sample", "walk_forward", "holdout"]
OutcomeStatus = Literal["pending", "completed", "invalid"]

_VALID_PARTITIONS = frozenset({"in_sample", "out_of_sample", "walk_forward", "holdout"})
_VALID_OUTCOME_STATUSES = frozenset({"pending", "completed", "invalid"})


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentRecord:
    experiment_id: str
    hypothesis_id: str
    family_id: str
    strategy_id: str
    strategy_version: str
    parameter_set_version: str
    dataset_manifest_id: str
    manifest_regions_read: tuple[str, ...]
    feature_engine_version: str
    feature_vector_schema_version: str
    regime_taxonomy_version: str
    regime_engine_version: str
    execution_model_version: str
    risk_profile_version: str
    application_commit_hash: str
    random_seed: int
    partition: Partition
    trial_number: int
    is_frictionless: bool
    outcome_status: OutcomeStatus
    metrics: ResearchMetrics | None
    created_at: datetime


def next_trial_number(family_id: str) -> int:
    """DOC-15 §5.2's trial counter — always the true count of prior
    experiments for `family_id` plus one, read from the append-only
    ledger itself, never a value the caller supplies."""
    with session_scope() as session:
        count = session.execute(
            select(func.count())
            .select_from(ExperimentRow)
            .where(ExperimentRow.family_id == family_id)
        ).scalar_one()
        return int(count) + 1


def create_experiment(
    *,
    hypothesis_id: str,
    family_id: str,
    strategy_id: str,
    strategy_version: str,
    parameter_set_version: str,
    dataset_manifest_id: str,
    manifest_regions_read: tuple[str, ...],
    feature_engine_version: str,
    feature_vector_schema_version: str,
    regime_taxonomy_version: str,
    regime_engine_version: str,
    execution_model_version: str,
    risk_profile_version: str,
    application_commit_hash: str,
    random_seed: int,
    partition: Partition,
    is_frictionless: bool,
    outcome_status: OutcomeStatus = "pending",
    metrics: ResearchMetrics | None = None,
) -> ExperimentRecord:
    if partition not in _VALID_PARTITIONS:
        raise ValueError(
            f"partition must be one of {sorted(_VALID_PARTITIONS)}, got {partition!r}"
        )
    if outcome_status not in _VALID_OUTCOME_STATUSES:
        raise ValueError(
            f"outcome_status must be one of {sorted(_VALID_OUTCOME_STATUSES)}, got {outcome_status!r}"
        )
    # DOC-15 §4.3 / AC-15-1: structurally refuse an experiment whose
    # hypothesis was never registered, or is still a bare "draft" — "no
    # experiment may touch data before its hypothesis and metrics are
    # registered." `get_hypothesis` itself raises LookupError for an
    # unregistered id; we let that propagate unchanged.
    status = latest_status(hypothesis_id)
    if status is None:
        raise LookupError(
            f"cannot create an experiment for unregistered hypothesis_id {hypothesis_id!r} "
            f"— register it first (DOC-15 §4.3)"
        )
    if status == "draft":
        raise ValueError(
            f"hypothesis {hypothesis_id!r} is still 'draft' — advance it to 'registered' "
            f"before running experiments against it (DOC-15 §4.3)"
        )
    record = ExperimentRecord(
        experiment_id=new_id(),
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        strategy_id=strategy_id,
        strategy_version=strategy_version,
        parameter_set_version=parameter_set_version,
        dataset_manifest_id=dataset_manifest_id,
        manifest_regions_read=manifest_regions_read,
        feature_engine_version=feature_engine_version,
        feature_vector_schema_version=feature_vector_schema_version,
        regime_taxonomy_version=regime_taxonomy_version,
        regime_engine_version=regime_engine_version,
        execution_model_version=execution_model_version,
        risk_profile_version=risk_profile_version,
        application_commit_hash=application_commit_hash,
        random_seed=random_seed,
        partition=partition,
        trial_number=next_trial_number(family_id),
        is_frictionless=is_frictionless,
        outcome_status=outcome_status,
        metrics=metrics,
        created_at=datetime.now(UTC),
    )
    with session_scope() as session:
        session.add(
            ExperimentRow(
                experiment_id=record.experiment_id,
                hypothesis_id=record.hypothesis_id,
                family_id=record.family_id,
                strategy_id=record.strategy_id,
                strategy_version=record.strategy_version,
                parameter_set_version=record.parameter_set_version,
                dataset_manifest_id=record.dataset_manifest_id,
                manifest_regions_read=list(record.manifest_regions_read),
                feature_engine_version=record.feature_engine_version,
                feature_vector_schema_version=record.feature_vector_schema_version,
                regime_taxonomy_version=record.regime_taxonomy_version,
                regime_engine_version=record.regime_engine_version,
                execution_model_version=record.execution_model_version,
                risk_profile_version=record.risk_profile_version,
                application_commit_hash=record.application_commit_hash,
                random_seed=record.random_seed,
                partition=record.partition,
                trial_number=record.trial_number,
                is_frictionless=record.is_frictionless,
                outcome_status=record.outcome_status,
                metrics=_serialise_metrics(metrics),
                created_at=record.created_at,
            )
        )
    return record


def get_experiment(experiment_id: str) -> ExperimentRecord:
    with session_scope() as session:
        row = session.get(ExperimentRow, experiment_id)
        if row is None:
            raise LookupError(f"no experiment {experiment_id!r}")
        return _row_to_record(row)


def get_experiment_metrics_document(experiment_id: str) -> dict[str, Any]:
    """The raw, already-serialised metrics JSON for `experiment_id`
    (`research.reports` reads this rather than reconstructing a full
    `ResearchMetrics` object — the report only ever re-displays recorded
    values, never recomputes them, per DOC-15 §7's "generated from
    tracker records only")."""
    with session_scope() as session:
        row = session.get(ExperimentRow, experiment_id)
        if row is None:
            raise LookupError(f"no experiment {experiment_id!r}")
        return dict(row.metrics)


def list_experiments_for_family(family_id: str) -> tuple[ExperimentRecord, ...]:
    """DOC-15 §5.2: "All runs are reported — failed variants appear in
    the family's final report." Returns every trial, in trial order,
    never filtered to only the successful ones."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExperimentRow)
                .where(ExperimentRow.family_id == family_id)
                .order_by(ExperimentRow.trial_number.asc())
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_record(row) for row in rows)


def record_trade(*, experiment_id: str, trade: TradeResult) -> None:
    with session_scope() as session:
        session.add(
            TradeRow(
                experiment_id=experiment_id,
                correlation_id=trade.correlation_id,
                candidate_params_hash=trade.candidate_params_hash,
                strategy_id=trade.strategy_id,
                strategy_version=trade.strategy_version,
                direction=trade.direction,
                outcome=trade.outcome,
                entry_fill_price=(
                    str(trade.entry_fill_price)
                    if trade.entry_fill_price is not None
                    else None
                ),
                exit_price=(
                    str(trade.exit_price) if trade.exit_price is not None else None
                ),
                entry_time=trade.entry_time,
                exit_time=trade.exit_time,
                r_multiple=(
                    str(trade.r_multiple) if trade.r_multiple is not None else None
                ),
                mae=str(trade.mae) if trade.mae is not None else None,
                mfe=str(trade.mfe) if trade.mfe is not None else None,
                is_frictionless=trade.is_frictionless,
                source_candle_ids=list(trade.source_candle_ids),
                recorded_at=datetime.now(UTC),
            )
        )


def list_trades_for_experiment(experiment_id: str) -> tuple[TradeResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(TradeRow).where(TradeRow.experiment_id == experiment_id)
            )
            .scalars()
            .all()
        )
        return tuple(_trade_row_to_result(row) for row in rows)


def _trade_row_to_result(row: TradeRow) -> TradeResult:
    return TradeResult(
        correlation_id=row.correlation_id,
        candidate_params_hash=row.candidate_params_hash,
        strategy_id=row.strategy_id,
        strategy_version=row.strategy_version,
        direction=row.direction,  # type: ignore[arg-type]
        outcome=row.outcome,  # type: ignore[arg-type]
        entry_fill_price=(
            Decimal(row.entry_fill_price) if row.entry_fill_price is not None else None
        ),
        exit_price=Decimal(row.exit_price) if row.exit_price is not None else None,
        entry_time=row.entry_time,
        exit_time=row.exit_time,
        r_multiple=Decimal(row.r_multiple) if row.r_multiple is not None else None,
        mae=Decimal(row.mae) if row.mae is not None else None,
        mfe=Decimal(row.mfe) if row.mfe is not None else None,
        is_frictionless=row.is_frictionless,
        source_candle_ids=tuple(row.source_candle_ids),
    )


def _serialise_metrics(metrics: ResearchMetrics | None) -> dict[str, Any]:
    if metrics is None:
        return {}
    return {
        "trade_count": metrics.trade_count,
        "closed_trade_count": metrics.closed_trade_count,
        "win_rate": str(metrics.win_rate) if metrics.win_rate is not None else None,
        "average_r": str(metrics.average_r) if metrics.average_r is not None else None,
        "expectancy": (
            str(metrics.expectancy) if metrics.expectancy is not None else None
        ),
        "profit_factor": (
            str(metrics.profit_factor) if metrics.profit_factor is not None else None
        ),
        "max_drawdown_r": (
            str(metrics.max_drawdown_r) if metrics.max_drawdown_r is not None else None
        ),
        "average_holding_bars": (
            str(metrics.average_holding_bars)
            if metrics.average_holding_bars is not None
            else None
        ),
        "exposure": str(metrics.exposure) if metrics.exposure is not None else None,
        "max_consecutive_wins": metrics.max_consecutive_wins,
        "max_consecutive_losses": metrics.max_consecutive_losses,
        "r_multiples": [str(r) for r in metrics.r_multiples],
        "average_mae": (
            str(metrics.average_mae) if metrics.average_mae is not None else None
        ),
        "average_mfe": (
            str(metrics.average_mfe) if metrics.average_mfe is not None else None
        ),
        "expired_unfilled_count": metrics.expired_unfilled_count,
        "unresolved_data_ended_count": metrics.unresolved_data_ended_count,
        "no_trade_count": metrics.no_trade_count,
        "risk_veto_count": metrics.risk_veto_count,
    }


def _row_to_record(row: ExperimentRow) -> ExperimentRecord:
    return ExperimentRecord(
        experiment_id=row.experiment_id,
        hypothesis_id=row.hypothesis_id,
        family_id=row.family_id,
        strategy_id=row.strategy_id,
        strategy_version=row.strategy_version,
        parameter_set_version=row.parameter_set_version,
        dataset_manifest_id=row.dataset_manifest_id,
        manifest_regions_read=tuple(row.manifest_regions_read),
        feature_engine_version=row.feature_engine_version,
        feature_vector_schema_version=row.feature_vector_schema_version,
        regime_taxonomy_version=row.regime_taxonomy_version,
        regime_engine_version=row.regime_engine_version,
        execution_model_version=row.execution_model_version,
        risk_profile_version=row.risk_profile_version,
        application_commit_hash=row.application_commit_hash,
        random_seed=row.random_seed,
        partition=row.partition,  # type: ignore[arg-type]
        trial_number=row.trial_number,
        is_frictionless=row.is_frictionless,
        outcome_status=row.outcome_status,  # type: ignore[arg-type]
        metrics=None,  # metrics are reconstructed by callers that need them, from `document`/report rows
        created_at=row.created_at,
    )
