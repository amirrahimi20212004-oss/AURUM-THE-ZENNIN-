"""Machine-readable and human-readable research reports (task scope
item 10), generated only from already-persisted tracker records (DOC-15
§7 AC-15-3: "report template generated from tracker records only") —
never hand-assembled, never restating a number that isn't already in
`research.experiments`/`research.validation`'s own output.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from json import dumps
from typing import Any

from aurum_core.common.identifiers import new_id
from aurum_core.research.db import session_scope
from aurum_core.research.experiments import (
    ExperimentRecord,
    get_experiment_metrics_document,
)
from aurum_core.research.models import ReportRow
from aurum_core.research.validation import ValidationReport, Verdict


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
