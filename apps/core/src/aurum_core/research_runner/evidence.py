"""Report persistence and evidence logging (task requirement 1's final
pipeline stage, "persist reports and metadata"; task requirement 3,
"automatic evidence accumulation... never overwrite previous
findings").

Two distinct, both append-only, both mirroring `research.reports.
ReportRow`'s JSONB-document pattern (fresh id every call, never an
UPDATE -- the `aurum_research_runner` role has no UPDATE/DELETE grant
regardless):

- `ResearchReportRow` -- the full report document(s) a run produced
  (`research.regime_validation.serialise_regime_validation_report`'s
  own output, and `research.metrics.serialise_metrics`'s own output),
  verbatim, never re-derived or summarised here.
- `ResearchEvidenceRow` -- one compact, queryable summary row per run,
  carrying exactly the fields task requirement 3 names (timestamp,
  datasets used, feature/regime/report versions, a confidence-
  progression summary) plus a `report_id` reference back to the full
  document above. This is the row `comparison.py` (task phase 6) reads
  to diff one run against its predecessor.

Deliberately takes plain, already-computed values rather than
`runner.PipelineResult` directly, so this module has no import-time
dependency on `runner` -- `runner.run_campaign` imports and calls
*this* module as its own final stage, not the other way around.
"""

from datetime import datetime
from typing import Any

from aurum_core.common.identifiers import new_id
from aurum_core.intelligence import (
    CURRENT_FEATURE_ENGINE_VERSION,
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
)
from aurum_core.marketdata.dataset_certification import DatasetCertificationReport
from aurum_core.research.metrics import ResearchMetrics, serialise_metrics
from aurum_core.research.regime_validation import (
    RegimeValidationReport,
    serialise_regime_validation_report,
)
from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.models import ResearchEvidenceRow, ResearchReportRow


def _confidence_summary(report: RegimeValidationReport) -> dict[str, Any]:
    """The "confidence progression" field task requirement 3 names --
    every value taken verbatim from `RegimeValidationReport`, nothing
    re-derived (`research.regime_validation`'s own descriptive-only
    discipline, docs/10 Milestone 68, applies unchanged here)."""
    return {
        "evaluation_count": report.evaluation_count,
        "regime_frequency": dict(report.regime_frequency),
        "insufficient_data_fraction": (
            str(report.insufficient_data_fraction)
            if report.insufficient_data_fraction is not None
            else None
        ),
        "marginal_fraction": (
            str(report.marginal_fraction)
            if report.marginal_fraction is not None
            else None
        ),
        "flip_rate": str(report.flip_rate) if report.flip_rate is not None else None,
    }


def persist_run_evidence(
    *,
    run_id: str,
    campaign_id: str,
    instrument: str,
    timeframe: str,
    dataset_certification: DatasetCertificationReport,
    dataset_manifest_id: str,
    integrity_state: str,
    regime_validation_report: RegimeValidationReport,
    research_metrics: ResearchMetrics,
    created_at: datetime,
) -> str:
    """Persists both report documents and the one evidence row for this
    run. Returns the `evidence_id` (the new `ResearchEvidenceRow`'s
    PK). Never overwrites a prior run's rows -- every id here is freshly
    minted, matching `ReportRow`'s own "no idempotency key, a re-run is
    always a new row" precedent (this project's discipline, restated
    for evidence rather than research reports)."""
    regime_report_id = new_id()
    metrics_report_id = new_id()

    with session_scope() as session:
        session.add(
            ResearchReportRow(
                report_id=regime_report_id,
                run_id=run_id,
                report_type="regime_validation",
                document=serialise_regime_validation_report(regime_validation_report),
                created_at=created_at,
            )
        )
        session.add(
            ResearchReportRow(
                report_id=metrics_report_id,
                run_id=run_id,
                report_type="research_metrics",
                document=serialise_metrics(research_metrics),
                created_at=created_at,
            )
        )

    evidence_id = new_id()
    with session_scope() as session:
        session.add(
            ResearchEvidenceRow(
                evidence_id=evidence_id,
                run_id=run_id,
                campaign_id=campaign_id,
                timestamp=created_at,
                instrument=instrument,
                timeframe=timeframe,
                dataset_manifest_id=dataset_manifest_id,
                dataset_certification_id=str(dataset_certification.dataset_id),
                certification_status=dataset_certification.certification_status,
                integrity_state=integrity_state,
                feature_engine_version=CURRENT_FEATURE_ENGINE_VERSION,
                regime_engine_version=CURRENT_REGIME_ENGINE_VERSION,
                regime_taxonomy_version=CURRENT_TAXONOMY_VERSION,
                report_id=regime_report_id,
                confidence_summary=_confidence_summary(regime_validation_report),
                created_at=created_at,
            )
        )
    return evidence_id
