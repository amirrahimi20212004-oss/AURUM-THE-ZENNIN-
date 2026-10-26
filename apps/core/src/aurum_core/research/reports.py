"""Machine-readable and human-readable research reports (task scope
item 10; Milestone 11 Part D), generated only from already-persisted
tracker records (DOC-15 §7 AC-15-3: "report template generated from
tracker records only") — never hand-assembled, never restating a
number that isn't already in `research.experiments`/`research.validation`'s
own output.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from json import dumps
from typing import Any

from aurum_core.common.identifiers import new_id
from aurum_core.research.db import session_scope
from aurum_core.research.execution import TradeResult
from aurum_core.research.experiments import (
    ExperimentRecord,
    get_experiment_metrics_document,
    list_experiments_for_family,
    list_trades_for_experiment,
    require_single_execution_model,
)
from aurum_core.research.metrics import (
    compute_r_multiple_distribution,
    compute_regime_breakdown,
    compute_strategy_breakdown,
    serialise_metrics,
)
from aurum_core.research.models import ReportRow
from aurum_core.research.promotion import PromotionAssessment, recommend_promotion
from aurum_core.research.risk_reporting import RiskRunMetrics
from aurum_core.research.validation import StageResult, ValidationReport, Verdict


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchReport:
    report_id: str
    experiment_id: str
    hypothesis_id: str
    family_id: str
    verdict: Verdict
    reasons: tuple[str, ...]
    failed_checks: tuple[str, ...]
    contamination_status: str
    trial_family_count: int
    metrics_document: dict[str, Any]
    dataset_manifest_id: str
    versions: dict[str, str]
    created_at: datetime


def generate_report(
    *, experiment: ExperimentRecord, validation_report: ValidationReport
) -> ResearchReport:
    metrics_document = get_experiment_metrics_document(experiment.experiment_id)
    failed_checks = tuple(
        stage.stage
        for stage in validation_report.stages
        if stage.verdict in ("reject", "revise")
    )
    reasons = tuple(
        reason for stage in validation_report.stages for reason in stage.reasons
    )

    report = ResearchReport(
        report_id=new_id(),
        experiment_id=experiment.experiment_id,
        hypothesis_id=experiment.hypothesis_id,
        family_id=experiment.family_id,
        verdict=validation_report.final_verdict,
        reasons=reasons,
        failed_checks=failed_checks,
        contamination_status=validation_report.contamination_status,
        trial_family_count=validation_report.trial_family_count,
        metrics_document=metrics_document,
        dataset_manifest_id=experiment.dataset_manifest_id,
        versions={
            "strategy_version": experiment.strategy_version,
            "parameter_set_version": experiment.parameter_set_version,
            "feature_engine_version": experiment.feature_engine_version,
            "feature_vector_schema_version": experiment.feature_vector_schema_version,
            "regime_taxonomy_version": experiment.regime_taxonomy_version,
            "regime_engine_version": experiment.regime_engine_version,
            "execution_model_version": experiment.execution_model_version,
            "risk_profile_version": experiment.risk_profile_version,
            "application_commit_hash": experiment.application_commit_hash,
        },
        created_at=datetime.now(UTC),
    )
    with session_scope() as session:
        session.add(
            ReportRow(
                report_id=report.report_id,
                experiment_id=report.experiment_id,
                verdict=report.verdict,
                reasons=list(report.reasons),
                failed_checks=list(report.failed_checks),
                contamination_status=report.contamination_status,
                document={
                    "hypothesis_id": report.hypothesis_id,
                    "family_id": report.family_id,
                    "trial_family_count": report.trial_family_count,
                    "metrics": report.metrics_document,
                    "dataset_manifest_id": report.dataset_manifest_id,
                    "versions": report.versions,
                },
                created_at=report.created_at,
            )
        )
    return report


def get_report(report_id: str) -> ResearchReport:
    with session_scope() as session:
        row = session.get(ReportRow, report_id)
        if row is None:
            raise LookupError(f"no report {report_id!r}")
        document = dict(row.document)
        return ResearchReport(
            report_id=row.report_id,
            experiment_id=row.experiment_id,
            hypothesis_id=document["hypothesis_id"],
            family_id=document["family_id"],
            verdict=row.verdict,  # type: ignore[arg-type]
            reasons=tuple(row.reasons),
            failed_checks=tuple(row.failed_checks),
            contamination_status=row.contamination_status,
            trial_family_count=document["trial_family_count"],
            metrics_document=document["metrics"],
            dataset_manifest_id=document["dataset_manifest_id"],
            versions=document["versions"],
            created_at=row.created_at,
        )


def render_markdown(report: ResearchReport) -> str:
    """Human-readable rendering. Honest-reporting language only (P-14):
    states the verdict and reasons plainly, never implies profitability
    regardless of what the metrics document shows."""
    lines = [
        f"# Research Report {report.report_id}",
        "",
        f"**Verdict: {report.verdict.upper()}**",
        "",
        f"- Hypothesis: `{report.hypothesis_id}` (family `{report.family_id}`, trial count {report.trial_family_count})",
        f"- Dataset manifest: `{report.dataset_manifest_id}`",
        f"- Contamination status: `{report.contamination_status}`",
        "",
        "## Versions",
    ]
    for key, value in report.versions.items():
        lines.append(f"- {key}: `{value}`")
    lines += ["", "## Reasons"]
    for reason in report.reasons:
        lines.append(f"- {reason}")
    if report.failed_checks:
        lines += ["", "## Failed / non-passing checks"]
        for check in report.failed_checks:
            lines.append(f"- {check}")
    lines += [
        "",
        "## Metrics (as recorded — descriptive only, not a profitability claim, P-14)",
        "```json",
        _format_metrics(report.metrics_document),
        "```",
    ]
    return "\n".join(lines)


def _format_metrics(metrics_document: dict[str, Any]) -> str:
    return dumps(metrics_document, indent=2, sort_keys=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class FamilyValidationReport:
    """Milestone 11 Part D — an aggregate, family-scoped validation
    report: in-sample results *and* out-of-sample results side by side,
    regime/strategy performance breakdowns, candidate counts, veto
    reasons, and a trade-distribution histogram, plus the `docs/27` §8
    promotion recommendation. Built entirely from already-persisted
    `research.experiments`/`research.trades` records and an
    already-computed `ValidationReport` — nothing here is recomputed or
    hand-assembled (DOC-15 §7's own rule, applied one level up from the
    single-experiment `ResearchReport`). Not persisted as its own table
    row this milestone — like `ValidationReport` itself, it is generated
    on demand from records that are already durable."""

    family_id: str
    hypothesis_id: str
    validation_stages: tuple[StageResult, ...]
    final_verdict: Verdict
    contamination_status: str
    trial_family_count: int
    promotion: PromotionAssessment
    experiment_ids_by_partition: dict[str, tuple[str, ...]]
    metrics_documents_by_experiment: dict[str, dict[str, Any]]
    strategy_breakdown: dict[str, dict[str, Any]]
    regime_breakdown: dict[str, dict[str, Any]]
    r_multiple_distribution: dict[str, int]
    candidate_counts: dict[str, int]
    veto_counts_by_reason: dict[str, int]
    parameter_set_versions: tuple[str, ...]
    risk_profile_versions: tuple[str, ...]
    dataset_manifest_ids: tuple[str, ...]
    created_at: datetime


def generate_family_validation_report(
    *,
    family_id: str,
    hypothesis_id: str,
    validation_report: ValidationReport,
    resolve_regime: Callable[[str], str | None] | None = None,
    risk_run_metrics: RiskRunMetrics | None = None,
) -> FamilyValidationReport:
    """`docs/27` §8 / Part D. `resolve_regime` (typically
    `intelligence.get_regime_record_by_ref` applied per distinct ref)
    is injected rather than imported directly — keeps this function's
    own I/O to `research`'s own schema, with exactly one caller-chosen
    read per distinct regime reference, and keeps it trivially testable
    without a real regime table. `risk_run_metrics` (`research.risk_reporting`,
    Milestone 10) is optional and caller-supplied — this module has no
    way to reconstruct veto-reason counts from `research.trades` alone,
    since a vetoed candidate never becomes a trade row; omitting it
    means `veto_counts_by_reason`/the risk-side half of `candidate_counts`
    are honestly empty, never fabricated."""
    experiments = list_experiments_for_family(family_id)
    require_single_execution_model(experiments, family_id=family_id)

    experiment_ids_by_partition: dict[str, list[str]] = {}
    metrics_documents_by_experiment: dict[str, dict[str, Any]] = {}
    all_trades: list[TradeResult] = []
    parameter_set_versions: set[str] = set()
    risk_profile_versions: set[str] = set()
    dataset_manifest_ids: set[str] = set()

    for experiment in experiments:
        experiment_ids_by_partition.setdefault(experiment.partition, []).append(
            experiment.experiment_id
        )
        metrics_documents_by_experiment[experiment.experiment_id] = (
            get_experiment_metrics_document(experiment.experiment_id)
        )
        all_trades.extend(list_trades_for_experiment(experiment.experiment_id))
        parameter_set_versions.add(experiment.parameter_set_version)
        risk_profile_versions.add(experiment.risk_profile_version)
        dataset_manifest_ids.add(experiment.dataset_manifest_id)

    strategy_breakdown = {
        strategy_id: serialise_metrics(metrics)
        for strategy_id, metrics in compute_strategy_breakdown(all_trades).items()
    }

    regime_by_ref: dict[str, str] = {}
    if resolve_regime is not None:
        distinct_refs = {t.regime_record_ref for t in all_trades if t.regime_record_ref}
        for ref in distinct_refs:
            label = resolve_regime(ref)
            if label is not None:
                regime_by_ref[ref] = label
    regime_breakdown = {
        label: serialise_metrics(metrics)
        for label, metrics in compute_regime_breakdown(
            all_trades, regime_by_ref=regime_by_ref
        ).items()
    }

    r_multiples = tuple(t.r_multiple for t in all_trades if t.r_multiple is not None)
    r_multiple_distribution = compute_r_multiple_distribution(r_multiples)

    candidate_counts = {"trades": len(all_trades)}
    veto_counts_by_reason: dict[str, int] = {}
    if risk_run_metrics is not None:
        candidate_counts["risk_evaluations"] = risk_run_metrics.evaluation_count
        candidate_counts["risk_approvals"] = risk_run_metrics.approval_count
        candidate_counts["risk_vetoes"] = risk_run_metrics.veto_count
        veto_counts_by_reason = dict(risk_run_metrics.veto_counts_by_reason)

    promotion = recommend_promotion(validation_report)

    return FamilyValidationReport(
        family_id=family_id,
        hypothesis_id=hypothesis_id,
        validation_stages=validation_report.stages,
        final_verdict=validation_report.final_verdict,
        contamination_status=validation_report.contamination_status,
        trial_family_count=validation_report.trial_family_count,
        promotion=promotion,
        experiment_ids_by_partition={
            partition: tuple(ids)
            for partition, ids in experiment_ids_by_partition.items()
        },
        metrics_documents_by_experiment=metrics_documents_by_experiment,
        strategy_breakdown=strategy_breakdown,
        regime_breakdown=regime_breakdown,
        r_multiple_distribution=r_multiple_distribution,
        candidate_counts=candidate_counts,
        veto_counts_by_reason=veto_counts_by_reason,
        parameter_set_versions=tuple(sorted(parameter_set_versions)),
        risk_profile_versions=tuple(sorted(risk_profile_versions)),
        dataset_manifest_ids=tuple(sorted(dataset_manifest_ids)),
        created_at=datetime.now(UTC),
    )
