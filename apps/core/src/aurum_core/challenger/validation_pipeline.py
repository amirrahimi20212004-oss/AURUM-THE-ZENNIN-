"""Orchestrates a challenger through the task brief's "Validation
Pipeline": Backtest -> Walk Forward -> Robustness -> Validation Gates
-> Promotion Gates -> Shadow Eligibility -> Paper Eligibility.

Every stage reuses an existing implementation directly — this module
adds no new statistics, no new fill model, no new gate math:
`research.backtest.run_backtest` (backtest), caller-supplied
`WalkForwardWindow`s re-run through the same backtest (walk forward),
`research.robustness` (perturbation/Monte Carlo/bootstrap), `research.gates`/
`research.validation` (validation gates), `research.promotion` (the
research-progression promotion gate), and this package's own
`eligibility` module (shadow/paper eligibility, new — task brief names
no existing implementation for these two, see `eligibility.py`'s own
docstring for why they are pure, no-launch checks).

Every backtest run is recorded through `research.experiments`/`.record_trade`
exactly as any other research run would be — `family_id` is always this
challenger's own `challenger_id` (DOC-15 §5.2's trial-accounting unit:
every partition run of *one* challenger configuration counts as that
family's trials).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.challenger.challengers import Challenger, get_challenger
from aurum_core.challenger.db import session_scope
from aurum_core.challenger.eligibility import (
    EligibilityAssessment,
    evaluate_paper_eligibility,
    evaluate_shadow_eligibility,
)
from aurum_core.challenger.lifecycle import (
    LifecycleStatus,
    record_initial_draft,
    record_status_change,
)
from aurum_core.challenger.models import ChallengerEventRow
from aurum_core.common.rng import SeededRng
from aurum_core.registry import get_latest_strategy_state, record_strategy_state_event
from aurum_core.research.backtest import run_backtest
from aurum_core.research.execution import CostModel, TradeResult
from aurum_core.research.experiments import (
    create_experiment,
    get_experiment,
    record_trade,
)
from aurum_core.research.gates import ValidationGates, research_validation_gates
from aurum_core.research.metrics import ResearchMetrics, compute_metrics
from aurum_core.research.promotion import PromotionAssessment, recommend_promotion
from aurum_core.research.robustness import (
    bootstrap_confidence_interval,
    monte_carlo_trade_order_drawdown,
    perturb_parameter,
)
from aurum_core.research.validation import ValidationReport, run_validation_pipeline
from aurum_core.research.walkforward import WalkForwardWindow
from aurum_core.risk import RiskEvaluator
from aurum_core.strategies.framework import StrategyInterface

_PERTURBATION_MAX_FRACTION = "0.10"
"""A conservative +/-10% perturbation band around the challenger's own
varied value — the same order of magnitude `docs/27`'s own robustness
discipline (VG-08/VG-09) treats as "still the same plateau region", not
a re-derived research constant."""


class ChallengerValidationError(RuntimeError):
    """A genuine failure during validation orchestration (never a normal
    reject/insufficient_evidence verdict, which is not an error) —
    mirrors `shadow`/`paper`'s own halt-on-exception discipline: the
    challenger is marked `failed` and the original exception re-raised."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentVersions:
    """Bundles the version fields `research.experiments.create_experiment`
    requires on every run — caller-supplied, never invented here (exactly
    as every existing caller of `create_experiment` already supplies
    them directly)."""

    feature_engine_version: str
    feature_vector_schema_version: str
    regime_taxonomy_version: str
    regime_engine_version: str
    risk_profile_version: str
    application_commit_hash: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ChallengerValidationResult:
    challenger_id: str
    in_sample_experiment_id: str
    out_of_sample_experiment_id: str
    walk_forward_experiment_ids: tuple[str, ...]
    holdout_experiment_id: str | None
    in_sample_metrics: ResearchMetrics
    out_of_sample_metrics: ResearchMetrics
    validation_report: ValidationReport
    research_promotion: PromotionAssessment
    shadow_eligibility: EligibilityAssessment
    paper_eligibility: EligibilityAssessment
    final_status: LifecycleStatus


def _run_partition_backtest(
    *,
    challenger: Challenger,
    strategy: StrategyInterface,
    instrument: str,
    timeframe: str,
    start: datetime,
    end: datetime,
    dataset_manifest_id: str,
    risk_evaluator: RiskEvaluator,
    cost_model: CostModel,
    versions: ExperimentVersions,
    partition: str,
    random_seed: int,
) -> tuple[str, tuple[TradeResult, ...]]:
    summary = run_backtest(
        instrument=instrument,
        timeframe=timeframe,
        start=start,
        end=end,
        dataset_manifest_id=dataset_manifest_id,
        strategy_registry={challenger.strategy_id: strategy},
        risk_evaluator=risk_evaluator,
        cost_model=cost_model,
        strategy_parameters={challenger.strategy_id: dict(challenger.parameter_values)},
    )
    experiment = create_experiment(
        hypothesis_id=challenger.hypothesis_id,
        family_id=challenger.challenger_id,
        strategy_id=challenger.strategy_id,
        strategy_version=challenger.strategy_version,
        parameter_set_version=f"challenger:{challenger.challenger_id}",
        dataset_manifest_id=dataset_manifest_id,
        manifest_regions_read=(dataset_manifest_id,),
        feature_engine_version=versions.feature_engine_version,
        feature_vector_schema_version=versions.feature_vector_schema_version,
        regime_taxonomy_version=versions.regime_taxonomy_version,
        regime_engine_version=versions.regime_engine_version,
        execution_model_version=summary.execution_model_version,
        risk_profile_version=versions.risk_profile_version,
        application_commit_hash=versions.application_commit_hash,
        random_seed=random_seed,
        partition=partition,  # type: ignore[arg-type]
        is_frictionless=(
            cost_model.spread.to_decimal() == 0
            and cost_model.slippage.to_decimal() == 0
        ),
        outcome_status="completed",
        metrics=compute_metrics(summary.trades),
    )
    for trade in summary.trades:
        record_trade(experiment_id=experiment.experiment_id, trade=trade)
    return experiment.experiment_id, summary.trades


def run_challenger_validation(
    *,
    challenger_id: str,
    strategy: StrategyInterface,
    instrument: str,
    timeframe: str,
    in_sample: tuple[datetime, datetime],
    out_of_sample: tuple[datetime, datetime],
    dataset_manifest_id: str,
    risk_evaluator: RiskEvaluator,
    cost_model: CostModel,
    versions: ExperimentVersions,
    rng: SeededRng,
    gates: ValidationGates | None = None,
    walk_forward_windows: Sequence[WalkForwardWindow] = (),
    holdout: tuple[datetime, datetime] | None = None,
    holdout_dataset_manifest_id: str | None = None,
    perturbation_trial_count: int | None = None,
) -> ChallengerValidationResult:
    """Runs `challenger_id` through every Validation Pipeline stage
    (module docstring) and advances its lifecycle from `draft` through
    `validated` to either `rejected` or `promotion_candidate`. Raises
    `ChallengerValidationError` (challenger marked `failed`) on any
    genuine failure — never on an honest `reject`/`insufficient_evidence`
    verdict, which is not an error.

    `holdout_dataset_manifest_id` (required whenever `holdout` is
    supplied) is deliberately a **separate** manifest from
    `dataset_manifest_id`: `research.validation.check_contamination`
    flags a family as contaminated whenever any non-holdout partition's
    own `dataset_manifest_id` matches the holdout partition's — exactly
    `research.snapshots.assert_not_holdout`'s own manifest-scoped
    holdout gate, mirrored one level up. A real holdout campaign already
    needs its own manifest for this reason (see
    `test_research_validation.py`'s own contamination fixtures); this is
    not a workaround invented for this module."""
    challenger = get_challenger(challenger_id)
    effective_gates = gates if gates is not None else research_validation_gates()
    now = datetime.now(UTC)

    record_initial_draft(challenger_id=challenger_id, at=now)
    record_status_change(
        challenger_id=challenger_id,
        status="queued",
        reason="validation requested",
        at=now,
    )
    record_status_change(
        challenger_id=challenger_id,
        status="running",
        reason="validation pipeline started",
        at=now,
    )

    try:
        is_start, is_end = in_sample
        oos_start, oos_end = out_of_sample

        is_experiment_id, is_trades = _run_partition_backtest(
            challenger=challenger,
            strategy=strategy,
            instrument=instrument,
            timeframe=timeframe,
            start=is_start,
            end=is_end,
            dataset_manifest_id=dataset_manifest_id,
            risk_evaluator=risk_evaluator,
            cost_model=cost_model,
            versions=versions,
            partition="in_sample",
            random_seed=rng.seed,
        )
        in_sample_metrics = compute_metrics(is_trades)

        oos_experiment_id, oos_trades = _run_partition_backtest(
            challenger=challenger,
            strategy=strategy,
            instrument=instrument,
            timeframe=timeframe,
            start=oos_start,
            end=oos_end,
            dataset_manifest_id=dataset_manifest_id,
            risk_evaluator=risk_evaluator,
            cost_model=cost_model,
            versions=versions,
            partition="out_of_sample",
            random_seed=rng.seed,
        )
        out_of_sample_metrics = compute_metrics(oos_trades)

        walk_forward_experiment_ids: list[str] = []
        per_window_metrics: list[ResearchMetrics] = []
        for window in walk_forward_windows:
            wf_experiment_id, wf_trades = _run_partition_backtest(
                challenger=challenger,
                strategy=strategy,
                instrument=instrument,
                timeframe=timeframe,
                start=window.test_start,
                end=window.test_end,
                dataset_manifest_id=dataset_manifest_id,
                risk_evaluator=risk_evaluator,
                cost_model=cost_model,
                versions=versions,
                partition="walk_forward",
                random_seed=rng.seed,
            )
            walk_forward_experiment_ids.append(wf_experiment_id)
            per_window_metrics.append(compute_metrics(wf_trades))

        holdout_experiment_id: str | None = None
        holdout_metrics: ResearchMetrics | None = None
        if holdout is not None:
            if holdout_dataset_manifest_id is None:
                raise ValueError(
                    "holdout_dataset_manifest_id is required whenever holdout is "
                    "supplied — it must be a manifest distinct from dataset_manifest_id "
                    "(see this function's own docstring)"
                )
            holdout_start, holdout_end = holdout
            holdout_experiment_id, holdout_trades = _run_partition_backtest(
                challenger=challenger,
                strategy=strategy,
                instrument=instrument,
                timeframe=timeframe,
                start=holdout_start,
                end=holdout_end,
                dataset_manifest_id=holdout_dataset_manifest_id,
                risk_evaluator=risk_evaluator,
                cost_model=cost_model,
                versions=versions,
                partition="holdout",
                random_seed=rng.seed,
            )
            holdout_metrics = compute_metrics(holdout_trades)

        trial_count = (
            perturbation_trial_count
            if perturbation_trial_count is not None
            else effective_gates.robustness_min_perturbation_trials
        )
        perturbation_trials: list[dict[str, str | None]] = []
        for _ in range(trial_count):
            perturbation = perturb_parameter(
                parameter_id=challenger.varied_parameter_id,
                base_value=challenger.challenger_value.to_decimal(),
                max_fraction=Decimal(_PERTURBATION_MAX_FRACTION),
                rng=rng,
            )
            perturbed_params = dict(challenger.parameter_values)
            perturbed_params[challenger.varied_parameter_id] = (
                DecimalValue.from_decimal(
                    perturbation.perturbed_value,
                    scale=challenger.challenger_value.scale,
                )
            )
            perturbed_summary = run_backtest(
                instrument=instrument,
                timeframe=timeframe,
                start=is_start,
                end=is_end,
                dataset_manifest_id=dataset_manifest_id,
                strategy_registry={challenger.strategy_id: strategy},
                risk_evaluator=risk_evaluator,
                cost_model=cost_model,
                strategy_parameters={challenger.strategy_id: perturbed_params},
            )
            perturbed_metrics = compute_metrics(perturbed_summary.trades)
            perturbation_trials.append(
                {
                    "perturbed_value": str(perturbation.perturbed_value),
                    "average_r": (
                        str(perturbed_metrics.average_r)
                        if perturbed_metrics.average_r is not None
                        else None
                    ),
                }
            )

        perturbation_count = len(perturbation_trials)
        with session_scope() as db:
            db.add(
                ChallengerEventRow(
                    subject_id=challenger_id,
                    correlation_id=None,
                    kind="parameter_sensitivity_recorded",
                    payload={
                        "varied_parameter_id": challenger.varied_parameter_id,
                        "base_value": str(challenger.challenger_value.to_decimal()),
                        "trials": perturbation_trials,
                    },
                    recorded_at=datetime.now(UTC),
                )
            )
        monte_carlo = (
            monte_carlo_trade_order_drawdown(in_sample_metrics.r_multiples, rng=rng)
            if in_sample_metrics.r_multiples
            else None
        )
        bootstrap_ci = (
            bootstrap_confidence_interval(in_sample_metrics.r_multiples, rng=rng)
            if in_sample_metrics.r_multiples
            else None
        )

        # `create_experiment`/`record_trade` above already persisted the
        # in-sample run; `run_validation_pipeline` needs its `ExperimentRecord`
        # (not just the id) for the frictionless/feasibility checks.
        is_experiment = get_experiment(is_experiment_id)

        validation_report = run_validation_pipeline(
            experiment=is_experiment,
            metrics=in_sample_metrics,
            out_of_sample_metrics=out_of_sample_metrics,
            windows=walk_forward_windows,
            per_window_metrics=per_window_metrics,
            perturbation_count=perturbation_count,
            monte_carlo=monte_carlo,
            bootstrap_ci=bootstrap_ci,
            gates=effective_gates,
            historical_max_drawdown_r=in_sample_metrics.max_drawdown_r,
            holdout_metrics=holdout_metrics,
        )
        research_promotion = recommend_promotion(validation_report)

        strategy_state = get_latest_strategy_state(
            strategy_id=challenger.strategy_id, version=challenger.strategy_version
        )
        shadow_eligibility = evaluate_shadow_eligibility(
            validation_report=validation_report,
            research_promotion=research_promotion,
            strategy_state=strategy_state,
        )
        paper_eligibility = evaluate_paper_eligibility(
            shadow_eligibility=shadow_eligibility
        )

    except Exception as exc:
        failure_time = datetime.now(UTC)
        record_status_change(
            challenger_id=challenger_id,
            status="failed",
            reason=f"validation pipeline raised: {exc}",
            at=failure_time,
        )
        with session_scope() as db:
            db.add(
                ChallengerEventRow(
                    subject_id=challenger_id,
                    correlation_id=None,
                    kind="validation_failed",
                    payload={"error": str(exc), "error_type": type(exc).__name__},
                    recorded_at=failure_time,
                )
            )
        raise ChallengerValidationError(
            f"challenger {challenger_id!r} validation pipeline failed: {exc}"
        ) from exc

    completion_time = datetime.now(UTC)
    record_status_change(
        challenger_id=challenger_id,
        status="completed",
        reason="every backtest partition ran",
        at=completion_time,
    )
    record_status_change(
        challenger_id=challenger_id,
        status="validated",
        reason=f"validation pipeline verdict: {validation_report.final_verdict}",
        at=completion_time,
    )

    # `research.promotion.recommend_promotion` has four possible outcomes
    # (`docs/27` §8), not two — only two of them are *decisive* enough to
    # advance this challenger's own lifecycle past `validated`:
    #
    # - `candidate_for_validation` -> every stage this run through
    #   holdout proceeded: `promotion_candidate`.
    # - `reject` -> a stage genuinely failed (or the holdout region is
    #   contaminated): `rejected`.
    # - `needs_more_evidence`/`continue_research` -> honestly
    #   inconclusive (a stage reported `insufficient_evidence`/`revise`,
    #   or later stages simply have not run yet) — neither a pass nor a
    #   failure, so the challenger stays at `validated`: a further
    #   `run_challenger_validation` call (more walk-forward windows, a
    #   holdout unlock) may still move it, exactly `docs/15` §3's "no
    #   backward arrow except through more registered evidence."
    if research_promotion.recommendation == "candidate_for_validation":
        final_status: LifecycleStatus = "promotion_candidate"
        record_status_change(
            challenger_id=challenger_id,
            status="promotion_candidate",
            reason=f"research promotion recommendation: {research_promotion.recommendation}",
            at=completion_time,
        )
        latest_state = strategy_state or {
            "research_status": "research_in_progress",
            "health_state": "healthy",
            "activation_state": "research_only",
        }
        record_strategy_state_event(
            strategy_id=challenger.strategy_id,
            version=challenger.strategy_version,
            validation_status="challenger",
            research_status=latest_state["research_status"],
            health_state=latest_state["health_state"],
            activation_state=latest_state["activation_state"],
            note=(
                f"challenger {challenger_id!r} reached promotion_candidate via the "
                "champion-challenger research laboratory"
            ),
        )
    elif research_promotion.recommendation == "reject":
        final_status = "rejected"
        record_status_change(
            challenger_id=challenger_id,
            status="rejected",
            reason="research promotion recommendation is 'reject'",
            at=completion_time,
        )
    else:
        final_status = "validated"

    with session_scope() as db:
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="validation_completed",
                payload={
                    "final_verdict": validation_report.final_verdict,
                    "research_promotion": research_promotion.recommendation,
                    "shadow_eligibility": shadow_eligibility.status,
                    "paper_eligibility": paper_eligibility.status,
                },
                recorded_at=completion_time,
            )
        )

    return ChallengerValidationResult(
        challenger_id=challenger_id,
        in_sample_experiment_id=is_experiment_id,
        out_of_sample_experiment_id=oos_experiment_id,
        walk_forward_experiment_ids=tuple(walk_forward_experiment_ids),
        holdout_experiment_id=holdout_experiment_id,
        in_sample_metrics=in_sample_metrics,
        out_of_sample_metrics=out_of_sample_metrics,
        validation_report=validation_report,
        research_promotion=research_promotion,
        shadow_eligibility=shadow_eligibility,
        paper_eligibility=paper_eligibility,
        final_status=final_status,
    )
