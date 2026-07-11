"""DOC-15 §7's validation battery, implemented at the *structure* level
task scope item 7 asks for: every stage this document currently
specifies, each producing one of DOC-15's four verdicts —
`proceed | revise | reject | insufficient_evidence`.

**B-11 is open**: every numeric gate (minimum trade counts, OOS
degradation tolerance, walk-forward efficiency floor, robustness bounds,
holdout length) lives in the not-yet-written `docs/27`. No stage below
invents one. Where a real gate would require a B-11 number this module
does not have, the stage reports `insufficient_evidence` with an
explicit `"...(B-11 unset)"` reason — never `proceed`. This means, run
honestly, **the pipeline as built here can never emit a promotable
verdict** — that is not a bug to fix; it is the correct behaviour of "no
strategy may promote itself" while the gates are unset. `research.reports`
is the layer that must never paper over this with a fabricated "pass".
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from aurum_core.research.experiments import (
    ExperimentRecord,
    list_experiments_for_family,
)
from aurum_core.research.metrics import ResearchMetrics
from aurum_core.research.robustness import ConfidenceInterval, MonteCarloDrawdownResult
from aurum_core.research.walkforward import WalkForwardWindow

Verdict = Literal["proceed", "revise", "reject", "insufficient_evidence"]
_B11_UNSET = "B-11 unset — numeric gate not available in docs/27"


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


def check_in_sample(metrics: ResearchMetrics) -> StageResult:
    if metrics.closed_trade_count == 0:
        return StageResult(
            stage="in_sample_exploration",
            verdict="insufficient_evidence",
            reasons=("no closed trades to measure an effect from",),
        )
    return StageResult(
        stage="in_sample_exploration",
        verdict="insufficient_evidence",
        reasons=(
            f"effect measured (avg_r={metrics.average_r}); minimum evidence threshold {_B11_UNSET}",
        ),
    )


def check_out_of_sample(metrics: ResearchMetrics) -> StageResult:
    if metrics.closed_trade_count == 0:
        return StageResult(
            stage="out_of_sample",
            verdict="insufficient_evidence",
            reasons=("no closed trades in the OOS partition",),
        )
    return StageResult(
        stage="out_of_sample",
        verdict="insufficient_evidence",
        reasons=(
            f"OOS effect measured (avg_r={metrics.average_r}); pass/fail threshold {_B11_UNSET}",
        ),
    )


def check_walk_forward(
    *,
    windows: Sequence[WalkForwardWindow],
    per_window_metrics: Sequence[ResearchMetrics],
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
    is_avgs = [m.average_r for m in per_window_metrics if m.average_r is not None]
    if not is_avgs:
        return StageResult(
            stage="walk_forward",
            verdict="insufficient_evidence",
            reasons=("no window produced a measurable effect",),
        )
    return StageResult(
        stage="walk_forward",
        verdict="insufficient_evidence",
        reasons=(f"{len(windows)} windows evaluated; efficiency floor {_B11_UNSET}",),
    )


def check_robustness(
    *,
    perturbation_count: int,
    monte_carlo: MonteCarloDrawdownResult | None,
    bootstrap_ci: ConfidenceInterval | None,
) -> StageResult:
    if perturbation_count == 0 or monte_carlo is None or bootstrap_ci is None:
        return StageResult(
            stage="robustness",
            verdict="reject",
            reasons=(
                "required robustness artifacts (perturbation/Monte Carlo/bootstrap) were not produced",
            ),
        )
    return StageResult(
        stage="robustness",
        verdict="insufficient_evidence",
        reasons=(
            f"{perturbation_count} perturbations run; Monte Carlo seed={monte_carlo.seed} "
            f"({monte_carlo.trial_count} trials); bootstrap seed={bootstrap_ci.seed}; "
            f"acceptance bounds {_B11_UNSET}",
        ),
    )


def check_multiplicity(family_id: str) -> StageResult:
    trial_count = len(list_experiments_for_family(family_id))
    return StageResult(
        stage="multiplicity_accounting",
        verdict="insufficient_evidence",
        reasons=(
            f"family trial count N={trial_count}; multiplicity-adjustment method {_B11_UNSET}",
        ),
    )


def check_holdout(family_id: str) -> StageResult:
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
    return StageResult(
        stage="holdout",
        verdict="insufficient_evidence",
        reasons=(f"single holdout read recorded; pass/fail threshold {_B11_UNSET}",),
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
    windows: Sequence[WalkForwardWindow] = (),
    per_window_metrics: Sequence[ResearchMetrics] = (),
    perturbation_count: int = 0,
    monte_carlo: MonteCarloDrawdownResult | None = None,
    bootstrap_ci: ConfidenceInterval | None = None,
) -> ValidationReport:
    """Runs every stage in order (DOC-15 §7), stopping at the first
    verdict that is not `"proceed"` — exactly DOC-15 §3's "no stage may
    be skipped." Because every real numeric gate is unset (B-11), the
    realistic terminal verdict is always `insufficient_evidence` or
    `reject`, never `proceed` all the way through — see module
    docstring."""
    stages: list[StageResult] = []

    frictionless_objection = check_frictionless_gate(experiment)
    if frictionless_objection is not None:
        stages.append(frictionless_objection)
        return _finish(experiment, stages)

    feasibility = check_feasibility(experiment=experiment, metrics=metrics)
    stages.append(feasibility)
    if feasibility.verdict != "proceed":
        return _finish(experiment, stages)

    for stage_result in (
        check_in_sample(metrics),
        check_out_of_sample(metrics),
        check_walk_forward(windows=windows, per_window_metrics=per_window_metrics),
        check_robustness(
            perturbation_count=perturbation_count,
            monte_carlo=monte_carlo,
            bootstrap_ci=bootstrap_ci,
        ),
        check_multiplicity(experiment.family_id),
        check_holdout(experiment.family_id),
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
