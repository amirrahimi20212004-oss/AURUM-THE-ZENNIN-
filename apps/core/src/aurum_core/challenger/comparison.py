"""Comparison reports (task brief "Comparison Reports"): champion vs.
challenger, structured data only — "no AI-written conclusions" (task
brief). Every figure here is either an already-persisted metric
(`research.metrics`/this package's own `metrics.compute_session_breakdown`)
or a pure reduction over already-persisted `research.experiments`/`.trades`
records — nothing is hand-assembled, mirroring `research.reports`'s own
"generated from tracker records only" discipline (DOC-15 §7 AC-15-3)
applied to a champion/challenger pair instead of one family.

Two fields need an explicit, honest definition since neither `docs/15`
nor `docs/27` names a number for them:

- **Calibration** — this framework makes no probability predictions (no
  ML, NG-03), so "calibration" cannot mean the usual "predicted
  probability vs. realised frequency". Defined here as the challenger's
  own out-of-sample/in-sample average-R ratio — identical quantity to
  `docs/27` VG-03's walk-forward efficiency ratio, computed once at the
  whole-challenger level rather than per window: `1.0` reads as "OOS
  matched IS exactly", further from `1.0` (particularly below it) reads
  as the classic overfitting signature. Descriptive only, not a
  pass/fail threshold (that is VG-03/`research.validation`'s job).
- **Stability** — the fraction of walk-forward windows (if any were
  run) whose own `average_r` was positive, plus the raw window count —
  a plain, auditable summary of `per_window_metrics`, not a new
  statistic.

Parameter sensitivity is read back from the `parameter_sensitivity_recorded`
event `challenger.validation_pipeline.run_challenger_validation` already
persisted — never recomputed.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.challenger.challengers import get_challenger
from aurum_core.challenger.champions import get_champion
from aurum_core.challenger.db import session_scope
from aurum_core.challenger.metrics import compute_session_breakdown
from aurum_core.challenger.models import ChallengerEventRow
from aurum_core.research.execution import TradeResult
from aurum_core.research.experiments import (
    list_experiments_for_family,
    list_trades_for_experiment,
    require_single_execution_model,
)
from aurum_core.research.metrics import (
    ResearchMetrics,
    compute_metrics,
    compute_regime_breakdown,
    serialise_metrics,
)

_HEADLINE_FIELDS = (
    "expectancy",
    "profit_factor",
    "sharpe_ratio",
    "recovery_factor",
    "max_drawdown_r",
    "win_rate",
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ComparisonReport:
    champion_id: str
    challenger_id: str
    champion_metrics: dict[str, Any] | None
    """`None` when the champion has no recorded research evidence of its
    own (a `source="seed"` champion, never run through this laboratory) —
    honestly absent, never a fabricated zero/tie."""
    challenger_metrics: dict[str, Any]
    champion_trade_count: int | None
    challenger_trade_count: int
    deltas: dict[str, str | None]
    champion_regime_breakdown: dict[str, dict[str, Any]]
    challenger_regime_breakdown: dict[str, dict[str, Any]]
    champion_session_breakdown: dict[str, dict[str, Any]]
    challenger_session_breakdown: dict[str, dict[str, Any]]
    confidence_interval: dict[str, Any] | None
    calibration_ratio: str | None
    stability: dict[str, Any]
    parameter_sensitivity: tuple[dict[str, Any], ...]
    created_at: datetime


def _family_trades_and_metrics(
    family_id: str,
) -> tuple[tuple[TradeResult, ...], ResearchMetrics]:
    all_trades: list[TradeResult] = []
    experiments = list_experiments_for_family(family_id)
    require_single_execution_model(experiments, family_id=family_id)
    for experiment in experiments:
        all_trades.extend(list_trades_for_experiment(experiment.experiment_id))
    return tuple(all_trades), compute_metrics(all_trades)


def _partition_metrics(family_id: str, *, partition: str) -> ResearchMetrics | None:
    for experiment in list_experiments_for_family(family_id):
        if experiment.partition == partition:
            trades = list_trades_for_experiment(experiment.experiment_id)
            return compute_metrics(trades)
    return None


def _delta(
    challenger_value: Decimal | None, champion_value: Decimal | None
) -> str | None:
    if challenger_value is None or champion_value is None:
        return None
    return str(challenger_value - champion_value)


def generate_comparison_report(
    *, champion_id: str, challenger_id: str, resolve_regime: Any = None
) -> ComparisonReport:
    champion = get_champion(champion_id)
    challenger = get_challenger(challenger_id)
    if challenger.champion_id != champion_id:
        raise ValueError(
            f"challenger {challenger_id!r} is not a challenger of champion {champion_id!r} "
            f"(its actual champion is {challenger.champion_id!r})"
        )

    champion_trades: tuple[TradeResult, ...] = ()
    champion_metrics_obj: ResearchMetrics | None = None
    if champion.source == "promoted_from_challenger" and champion.source_challenger_id:
        champion_trades, champion_metrics_obj = _family_trades_and_metrics(
            champion.source_challenger_id
        )

    challenger_trades, challenger_metrics_obj = _family_trades_and_metrics(
        challenger_id
    )

    deltas: dict[str, str | None] = {}
    if champion_metrics_obj is not None:
        for field_name in _HEADLINE_FIELDS:
            deltas[field_name] = _delta(
                getattr(challenger_metrics_obj, field_name),
                getattr(champion_metrics_obj, field_name),
            )
        deltas["trade_count"] = str(
            challenger_metrics_obj.trade_count - champion_metrics_obj.trade_count
        )
    else:
        deltas = dict.fromkeys((*_HEADLINE_FIELDS, "trade_count"))

    regime_by_ref: dict[str, str] = {}
    if resolve_regime is not None:
        distinct_refs = {
            t.regime_record_ref
            for t in (*champion_trades, *challenger_trades)
            if t.regime_record_ref
        }
        for ref in distinct_refs:
            label = resolve_regime(ref)
            if label is not None:
                regime_by_ref[ref] = label

    champion_regime_breakdown = {
        label: serialise_metrics(metrics)
        for label, metrics in compute_regime_breakdown(
            champion_trades, regime_by_ref=regime_by_ref
        ).items()
    }
    challenger_regime_breakdown = {
        label: serialise_metrics(metrics)
        for label, metrics in compute_regime_breakdown(
            challenger_trades, regime_by_ref=regime_by_ref
        ).items()
    }
    champion_session_breakdown = {
        label: serialise_metrics(metrics)
        for label, metrics in compute_session_breakdown(champion_trades).items()
    }
    challenger_session_breakdown = {
        label: serialise_metrics(metrics)
        for label, metrics in compute_session_breakdown(challenger_trades).items()
    }

    is_metrics = _partition_metrics(challenger_id, partition="in_sample")
    oos_metrics = _partition_metrics(challenger_id, partition="out_of_sample")
    calibration_ratio: str | None = None
    if (
        is_metrics is not None
        and oos_metrics is not None
        and is_metrics.average_r is not None
        and is_metrics.average_r != 0
        and oos_metrics.average_r is not None
    ):
        calibration_ratio = str(oos_metrics.average_r / is_metrics.average_r)

    walk_forward_windows = [
        e
        for e in list_experiments_for_family(challenger_id)
        if e.partition == "walk_forward"
    ]
    positive_windows = 0
    for experiment in walk_forward_windows:
        window_metrics = compute_metrics(
            list_trades_for_experiment(experiment.experiment_id)
        )
        if window_metrics.average_r is not None and window_metrics.average_r > 0:
            positive_windows += 1
    stability = {
        "walk_forward_window_count": len(walk_forward_windows),
        "windows_with_positive_average_r": positive_windows,
    }

    confidence_interval: dict[str, Any] | None = None
    if challenger_metrics_obj.r_multiples:
        # Confidence is read back from whatever bootstrap the validation
        # pipeline already ran — this function never runs its own
        # resampling (that would be a second, possibly-differently-seeded
        # source of the same number).
        confidence_interval = {
            "note": (
                "see the challenger's own 'validation_completed' event / "
                "ChallengerValidationResult for the bootstrap confidence "
                "interval computed during validation — not recomputed here"
            )
        }

    parameter_sensitivity: tuple[dict[str, Any], ...] = ()
    with session_scope() as db:
        row = db.execute(
            select(ChallengerEventRow)
            .where(
                ChallengerEventRow.subject_id == challenger_id,
                ChallengerEventRow.kind == "parameter_sensitivity_recorded",
            )
            .order_by(
                ChallengerEventRow.recorded_at.desc(), ChallengerEventRow.id.desc()
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is not None:
            parameter_sensitivity = tuple(row.payload["trials"])

    report = ComparisonReport(
        champion_id=champion_id,
        challenger_id=challenger_id,
        champion_metrics=(
            serialise_metrics(champion_metrics_obj)
            if champion_metrics_obj is not None
            else None
        ),
        challenger_metrics=serialise_metrics(challenger_metrics_obj),
        champion_trade_count=(
            champion_metrics_obj.trade_count
            if champion_metrics_obj is not None
            else None
        ),
        challenger_trade_count=challenger_metrics_obj.trade_count,
        deltas=deltas,
        champion_regime_breakdown=champion_regime_breakdown,
        challenger_regime_breakdown=challenger_regime_breakdown,
        champion_session_breakdown=champion_session_breakdown,
        challenger_session_breakdown=challenger_session_breakdown,
        confidence_interval=confidence_interval,
        calibration_ratio=calibration_ratio,
        stability=stability,
        parameter_sensitivity=parameter_sensitivity,
        created_at=datetime.now(UTC),
    )

    with session_scope() as db:
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="comparison_report_generated",
                payload=_report_document(report),
                recorded_at=report.created_at,
            )
        )
    return report


def _report_document(report: ComparisonReport) -> dict[str, Any]:
    return {
        "champion_id": report.champion_id,
        "challenger_id": report.challenger_id,
        "champion_metrics": report.champion_metrics,
        "challenger_metrics": report.challenger_metrics,
        "champion_trade_count": report.champion_trade_count,
        "challenger_trade_count": report.challenger_trade_count,
        "deltas": report.deltas,
        "champion_regime_breakdown": report.champion_regime_breakdown,
        "challenger_regime_breakdown": report.challenger_regime_breakdown,
        "champion_session_breakdown": report.champion_session_breakdown,
        "challenger_session_breakdown": report.challenger_session_breakdown,
        "confidence_interval": report.confidence_interval,
        "calibration_ratio": report.calibration_ratio,
        "stability": report.stability,
        "parameter_sensitivity": list(report.parameter_sensitivity),
    }


def get_latest_comparison_report(challenger_id: str) -> ComparisonReport:
    with session_scope() as db:
        row = db.execute(
            select(ChallengerEventRow)
            .where(
                ChallengerEventRow.subject_id == challenger_id,
                ChallengerEventRow.kind == "comparison_report_generated",
            )
            .order_by(
                ChallengerEventRow.recorded_at.desc(), ChallengerEventRow.id.desc()
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no comparison report recorded for challenger {challenger_id!r}"
            )
        document = dict(row.payload)
        return ComparisonReport(
            champion_id=document["champion_id"],
            challenger_id=document["challenger_id"],
            champion_metrics=document["champion_metrics"],
            challenger_metrics=document["challenger_metrics"],
            champion_trade_count=document["champion_trade_count"],
            challenger_trade_count=document["challenger_trade_count"],
            deltas=document["deltas"],
            champion_regime_breakdown=document["champion_regime_breakdown"],
            challenger_regime_breakdown=document["challenger_regime_breakdown"],
            champion_session_breakdown=document["champion_session_breakdown"],
            challenger_session_breakdown=document["challenger_session_breakdown"],
            confidence_interval=document["confidence_interval"],
            calibration_ratio=document["calibration_ratio"],
            stability=document["stability"],
            parameter_sensitivity=tuple(document["parameter_sensitivity"]),
            created_at=row.recorded_at,
        )
