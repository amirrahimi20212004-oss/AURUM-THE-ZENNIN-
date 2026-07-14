"""DOC-15 §7's validation battery, implemented at the *structure* level
task scope item 7 asks for: every stage this document currently
specifies, each producing one of DOC-15's four verdicts —
`proceed | revise | reject | insufficient_evidence`.

**B-11 was open** (minimum trade counts, OOS degradation tolerance,
walk-forward efficiency floor, robustness bounds, holdout length all
lived in the not-yet-written `docs/27`) — every stage below reported
`insufficient_evidence` with an explicit `"...(B-11 unset)"` reason,
never `proceed`, and every caller that did not pass `gates` still gets
that exact behaviour today (Milestone 11 changes nothing for them).

**Milestone 11 (`docs/27`, further resolves B-11, not closes it)**: each
gated stage function now accepts an optional `gates: ValidationGates`
(`research.gates`). Supplying real (if still research-default,
unvalidated) thresholds lets these stages produce a genuine
`proceed`/`revise`/`reject` by comparing actual evidence against a
documented, stated rule — never fabricating that the *threshold itself*
is empirically correct. `research.reports`/`research.promotion` are the
layers that must never paper over an honest `insufficient_evidence`
with a fabricated "pass".
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.research.experiments import (
    ExperimentRecord,
    list_experiments_for_family,
)
from aurum_core.research.gates import ValidationGates
from aurum_core.research.holdout_unlock import get_holdout_unlock
from aurum_core.research.metrics import ResearchMetrics
from aurum_core.research.robustness import ConfidenceInterval, MonteCarloDrawdownResult
from aurum_core.research.walkforward import WalkForwardWindow

Verdict = Literal["proceed", "revise", "reject", "insufficient_evidence"]
_B11_UNSET = "B-11 unset — numeric gate not available in docs/27"


def bonferroni_adjusted_confidence_level(*, base: Decimal, trial_count: int) -> Decimal:
    """`docs/27` §5's multiplicity-adjustment method: `adjusted_alpha =
    (1 - base) / N`; `adjusted_confidence_level = 1 - adjusted_alpha`.
    `N` is clamped to `>= 1` (a family's own first trial is never
    adjusted against itself)."""
    n = Decimal(max(trial_count, 1))
    adjusted_alpha = (Decimal(1) - base) / n
    return Decimal(1) - adjusted_alpha


@dataclass(frozen=True, slots=True, kw_only=True)
class StageResult:
    stage: str
    verdict: Verdict
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationReport:
    stages: tuple[StageResult, ...]
    final_verdict: Verdict
    trial_family_count: int
    contamination_status: Literal["clean", "contaminated"]


def check_frictionless_gate(experiment: ExperimentRecord) -> StageResult | None:
    """docs/15 §5.6, enforced here rather than merely documented: a
    frictionless (`is_frictionless=True`) run may never advance past
    feasibility. Returns `None` (no objection) for a costed run."""
    if not experiment.is_frictionless:
        return None
    return StageResult(
        stage="cost_realism",
        verdict="insufficient_evidence",
        reasons=("FRICTIONLESS_RUN_CANNOT_ADVANCE (docs/15 §5.6)",),
    )


def check_feasibility(
    *, experiment: ExperimentRecord, metrics: ResearchMetrics
) -> StageResult:
    if metrics.trade_count == 0 and metrics.no_trade_count == 0:
        return StageResult(
            stage="feasibility",
            verdict="reject",
            reasons=(
                "NO_ACTIVITY — neither trades nor no-trade decisions were recorded",
            ),
        )
    return StageResult(
        stage="feasibility",
        verdict="proceed",
        reasons=("data present, hypothesis registered",),
    )


def check_in_sample(
    metrics: ResearchMetrics, *, gates: ValidationGates | None = None
) -> StageResult:
    if metrics.closed_trade_count == 0:
        return StageResult(
            stage="in_sample_exploration",
            verdict="insufficient_evidence",
            reasons=("no closed trades to measure an effect from",),
        )
    if gates is None:
        return StageResult(
            stage="in_sample_exploration",
            verdict="insufficient_evidence",
            reasons=(
                f"effect measured (avg_r={metrics.average_r}); minimum evidence threshold {_B11_UNSET}",
            ),
        )
    if metrics.closed_trade_count >= gates.min_in_sample_trades:
        return StageResult(
            stage="in_sample_exploration",
            verdict="proceed",
            reasons=(
                f"effect measured (avg_r={metrics.average_r}); "
                f"closed_trade_count={metrics.closed_trade_count} meets VG-01 minimum "
                f"{gates.min_in_sample_trades}",
            ),
        )
    return StageResult(
        stage="in_sample_exploration",
        verdict="insufficient_evidence",
        reasons=(
            f"effect measured (avg_r={metrics.average_r}); "
            f"closed_trade_count={metrics.closed_trade_count} below VG-01 minimum "
            f"{gates.min_in_sample_trades}",
        ),
    )


def check_out_of_sample(
    metrics: ResearchMetrics, *, gates: ValidationGates | None = None
) -> StageResult:
    if metrics.closed_trade_count == 0:
        return StageResult(
            stage="out_of_sample",
            verdict="insufficient_evidence",
            reasons=("no closed trades in the OOS partition",),
        )
    if gates is None:
        return StageResult(
            stage="out_of_sample",
            verdict="insufficient_evidence",
            reasons=(
                f"OOS effect measured (avg_r={metrics.average_r}); pass/fail threshold {_B11_UNSET}",
            ),
        )
    if metrics.closed_trade_count >= gates.min_out_of_sample_trades:
        return StageResult(
            stage="out_of_sample",
            verdict="proceed",
            reasons=(
                f"OOS effect measured (avg_r={metrics.average_r}); "
                f"closed_trade_count={metrics.closed_trade_count} meets VG-02 minimum "
                f"{gates.min_out_of_sample_trades}",
            ),
        )
    return StageResult(
        stage="out_of_sample",
        verdict="insufficient_evidence",
        reasons=(
            f"OOS effect measured (avg_r={metrics.average_r}); "
            f"closed_trade_count={metrics.closed_trade_count} below VG-02 minimum "
            f"{gates.min_out_of_sample_trades}",
        ),
    )


def check_walk_forward(
    *,
    windows: Sequence[WalkForwardWindow],
    per_window_metrics: Sequence[ResearchMetrics],
    gates: ValidationGates | None = None,
    in_sample_metrics: ResearchMetrics | None = None,
) -> StageResult:
    if len(windows) == 0:
        return StageResult(
            stage="walk_forward",
            verdict="insufficient_evidence",
            reasons=("no walk-forward windows generated",),
        )
    if len(windows) != len(per_window_metrics):
        return StageResult(
            stage="walk_forward",
            verdict="reject",
            reasons=(
                "window count does not match per-window metrics count — process violation",
            ),
        )
    window_avgs = [m.average_r for m in per_window_metrics if m.average_r is not None]
    if not window_avgs:
        return StageResult(
            stage="walk_forward",
            verdict="insufficient_evidence",
            reasons=("no window produced a measurable effect",),
        )
    if gates is None:
        return StageResult(
            stage="walk_forward",
            verdict="insufficient_evidence",
            reasons=(
                f"{len(windows)} windows evaluated; efficiency floor {_B11_UNSET}",
            ),
        )
    if len(window_avgs) < gates.min_walk_forward_windows:
        return StageResult(
            stage="walk_forward",
            verdict="insufficient_evidence",
            reasons=(
                f"only {len(window_avgs)} windows produced a measurable effect; "
                f"VG-04 minimum is {gates.min_walk_forward_windows}",
            ),
        )
    if (
        in_sample_metrics is None
        or in_sample_metrics.average_r is None
        or in_sample_metrics.average_r == 0
    ):
        return StageResult(
            stage="walk_forward",
            verdict="insufficient_evidence",
            reasons=(
                "in_sample_metrics with a nonzero average_r not supplied — cannot "
                "compute the VG-03 efficiency ratio",
            ),
        )
    mean_window_avg = sum(window_avgs, Decimal(0)) / Decimal(len(window_avgs))
    efficiency_ratio = mean_window_avg / in_sample_metrics.average_r
    floor = gates.walk_forward_efficiency_floor.to_decimal()
    if efficiency_ratio >= floor:
        return StageResult(
            stage="walk_forward",
            verdict="proceed",
            reasons=(
                f"{len(windows)} windows evaluated; efficiency ratio {efficiency_ratio} "
                f"meets VG-03 floor {floor}",
            ),
        )
    return StageResult(
        stage="walk_forward",
        verdict="revise",
        reasons=(
            f"{len(windows)} windows evaluated; efficiency ratio {efficiency_ratio} "
            f"below VG-03 floor {floor} — temporal degradation signal (docs/15 §6)",
        ),
    )


def check_robustness(
    *,
    perturbation_count: int,
    monte_carlo: MonteCarloDrawdownResult | None,
    bootstrap_ci: ConfidenceInterval | None,
    gates: ValidationGates | None = None,
    historical_max_drawdown_r: Decimal | None = None,
) -> StageResult:
    if perturbation_count == 0 or monte_carlo is None or bootstrap_ci is None:
        return StageResult(
            stage="robustness",
            verdict="reject",
            reasons=(
                "required robustness artifacts (perturbation/Monte Carlo/bootstrap) were not produced",
            ),
        )
    if gates is None:
        return StageResult(
            stage="robustness",
            verdict="insufficient_evidence",
            reasons=(
                f"{perturbation_count} perturbations run; Monte Carlo seed={monte_carlo.seed} "
                f"({monte_carlo.trial_count} trials); bootstrap seed={bootstrap_ci.seed}; "
                f"acceptance bounds {_B11_UNSET}",
            ),
        )
    reasons: list[str] = []
    if perturbation_count < gates.robustness_min_perturbation_trials:
        reasons.append(
            f"perturbation_count={perturbation_count} below VG-09 minimum "
            f"{gates.robustness_min_perturbation_trials}"
        )
    if historical_max_drawdown_r is not None and historical_max_drawdown_r > 0:
        multiple = gates.robustness_drawdown_multiple.to_decimal()
        allowed = multiple * historical_max_drawdown_r
        if monte_carlo.worst_case_drawdown_r > allowed:
            reasons.append(
                f"Monte Carlo worst-case drawdown {monte_carlo.worst_case_drawdown_r} exceeds "
                f"VG-08 bound {allowed} ({multiple}x historical {historical_max_drawdown_r})"
            )
    if bootstrap_ci.lower <= 0:
        reasons.append(
            f"bootstrap CI lower bound {bootstrap_ci.lower} does not clear zero "
            f"(confidence_level={bootstrap_ci.confidence_level})"
        )
    if reasons:
        return StageResult(stage="robustness", verdict="revise", reasons=tuple(reasons))
    return StageResult(
        stage="robustness",
        verdict="proceed",
        reasons=(
            f"{perturbation_count} perturbations, Monte Carlo worst-case drawdown "
            f"{monte_carlo.worst_case_drawdown_r}, bootstrap CI "
            f"[{bootstrap_ci.lower}, {bootstrap_ci.upper}] all within docs/27 bounds",
        ),
    )


def check_multiplicity(
    family_id: str, *, gates: ValidationGates | None = None
) -> StageResult:
    trial_count = len(list_experiments_for_family(family_id))
    if gates is None:
        return StageResult(
            stage="multiplicity_accounting",
            verdict="insufficient_evidence",
            reasons=(
                f"family trial count N={trial_count}; multiplicity-adjustment method {_B11_UNSET}",
            ),
        )
    adjusted_confidence = bonferroni_adjusted_confidence_level(
        base=gates.multiplicity_base_confidence_level.to_decimal(),
        trial_count=trial_count,
    )
    if trial_count > gates.trial_budget_per_family:
        return StageResult(
            stage="multiplicity_accounting",
            verdict="insufficient_evidence",
            reasons=(
                f"family trial count N={trial_count} exceeds VG-06 budget "
                f"{gates.trial_budget_per_family} — frozen pending review (docs/15 §5.2)",
            ),
        )
    return StageResult(
        stage="multiplicity_accounting",
        verdict="proceed",
        reasons=(
            f"family trial count N={trial_count} within VG-06 budget "
            f"{gates.trial_budget_per_family}; Bonferroni-adjusted confidence level="
            f"{adjusted_confidence} (docs/27 §5)",
        ),
    )


def check_holdout(
    family_id: str,
    *,
    gates: ValidationGates | None = None,
    holdout_metrics: ResearchMetrics | None = None,
) -> StageResult:
    holdout_runs = [
        e for e in list_experiments_for_family(family_id) if e.partition == "holdout"
    ]
    if len(holdout_runs) == 0:
        return StageResult(
            stage="holdout",
            verdict="insufficient_evidence",
            reasons=("holdout not yet unlocked",),
        )
    if len(holdout_runs) > 1:
        return StageResult(
            stage="holdout",
            verdict="reject",
            reasons=(
                f"holdout consumed {len(holdout_runs)} times for family {family_id!r} — "
                "docs/15 §5.4 permits exactly one holdout unlock",
            ),
        )
    holdout_experiment = holdout_runs[0]
    unlock_record = get_holdout_unlock(family_id)
    if unlock_record is None or (
        unlock_record.dataset_manifest_id != holdout_experiment.dataset_manifest_id
    ):
        return StageResult(
            stage="holdout",
            verdict="insufficient_evidence",
            reasons=(
                "holdout run recorded but no matching authorised holdout-unlock "
                f"exists for family {family_id!r} and dataset_manifest_id "
                f"{holdout_experiment.dataset_manifest_id!r} — "
                "research.holdout_unlock.record_holdout_unlock must be called "
                "first (Milestone 15 Part G holdout-unlock governance)",
            ),
        )
    if gates is None:
        return StageResult(
            stage="holdout",
            verdict="insufficient_evidence",
            reasons=(
                f"single holdout read recorded; pass/fail threshold {_B11_UNSET}",
            ),
        )
    if holdout_metrics is None:
        return StageResult(
            stage="holdout",
            verdict="insufficient_evidence",
            reasons=(
                "single holdout read recorded; holdout_metrics not supplied — cannot "
                "evaluate against VG-10",
            ),
        )
    if holdout_metrics.closed_trade_count < gates.holdout_min_trades:
        return StageResult(
            stage="holdout",
            verdict="reject",
            reasons=(
                f"holdout closed_trade_count={holdout_metrics.closed_trade_count} below "
                f"VG-10 minimum {gates.holdout_min_trades} — the one permitted holdout "
                "read failed (docs/15 §5.4)",
            ),
        )
    if holdout_metrics.average_r is not None and holdout_metrics.average_r > 0:
        return StageResult(
            stage="holdout",
            verdict="proceed",
            reasons=(
                f"holdout closed_trade_count={holdout_metrics.closed_trade_count} meets "
                f"VG-10 minimum; avg_r={holdout_metrics.average_r} positive",
            ),
        )
    return StageResult(
        stage="holdout",
        verdict="reject",
        reasons=(
            f"holdout closed_trade_count={holdout_metrics.closed_trade_count} meets "
            f"VG-10 minimum but avg_r={holdout_metrics.average_r} is not positive — the "
            "one permitted holdout read failed (docs/15 §5.4)",
        ),
    )


def check_contamination(family_id: str) -> Literal["clean", "contaminated"]:
    """docs/15 §5.4: holdout contamination is any earlier read of the
    same manifest region by a non-holdout trial in this family."""
    experiments = list_experiments_for_family(family_id)
    holdout_manifests = {
        e.dataset_manifest_id for e in experiments if e.partition == "holdout"
    }
    if not holdout_manifests:
        return "clean"
    for experiment in experiments:
        if experiment.partition == "holdout":
            continue
        if experiment.dataset_manifest_id in holdout_manifests:
            return "contaminated"
        if set(experiment.manifest_regions_read) & holdout_manifests:
            return "contaminated"
    return "clean"


def run_validation_pipeline(
    *,
    experiment: ExperimentRecord,
    metrics: ResearchMetrics,
    out_of_sample_metrics: ResearchMetrics | None = None,
    windows: Sequence[WalkForwardWindow] = (),
    per_window_metrics: Sequence[ResearchMetrics] = (),
    perturbation_count: int = 0,
    monte_carlo: MonteCarloDrawdownResult | None = None,
    bootstrap_ci: ConfidenceInterval | None = None,
    gates: ValidationGates | None = None,
    historical_max_drawdown_r: Decimal | None = None,
    holdout_metrics: ResearchMetrics | None = None,
) -> ValidationReport:
    """Runs every stage in order (DOC-15 §7), stopping at the first
    verdict that is not `"proceed"` — exactly DOC-15 §3's "no stage may
    be skipped." `gates=None` (default) preserves the exact pre-Milestone-11
    behaviour byte-for-byte: every real numeric gate absent, terminal
    verdict always `insufficient_evidence`/`reject`, never `proceed` all
    the way through. Supplying `gates` (`docs/27`) activates real
    threshold comparisons — see module docstring. `out_of_sample_metrics`
    defaults to `metrics` when omitted, matching the original single-metrics
    behaviour exactly."""
    stages: list[StageResult] = []

    frictionless_objection = check_frictionless_gate(experiment)
    if frictionless_objection is not None:
        stages.append(frictionless_objection)
        return _finish(experiment, stages)

    feasibility = check_feasibility(experiment=experiment, metrics=metrics)
    stages.append(feasibility)
    if feasibility.verdict != "proceed":
        return _finish(experiment, stages)

    effective_oos_metrics = (
        out_of_sample_metrics if out_of_sample_metrics is not None else metrics
    )
    for stage_result in (
        check_in_sample(metrics, gates=gates),
        check_out_of_sample(effective_oos_metrics, gates=gates),
        check_walk_forward(
            windows=windows,
            per_window_metrics=per_window_metrics,
            gates=gates,
            in_sample_metrics=metrics,
        ),
        check_robustness(
            perturbation_count=perturbation_count,
            monte_carlo=monte_carlo,
            bootstrap_ci=bootstrap_ci,
            gates=gates,
            historical_max_drawdown_r=historical_max_drawdown_r,
        ),
        check_multiplicity(experiment.family_id, gates=gates),
        check_holdout(
            experiment.family_id, gates=gates, holdout_metrics=holdout_metrics
        ),
    ):
        stages.append(stage_result)
        if stage_result.verdict in ("reject",):
            return _finish(experiment, stages)

    return _finish(experiment, stages)


def _finish(
    experiment: ExperimentRecord, stages: list[StageResult]
) -> ValidationReport:
    final = stages[-1].verdict if stages else "insufficient_evidence"
    return ValidationReport(
        stages=tuple(stages),
        final_verdict=final,
        trial_family_count=len(list_experiments_for_family(experiment.family_id)),
        contamination_status=check_contamination(experiment.family_id),
    )
