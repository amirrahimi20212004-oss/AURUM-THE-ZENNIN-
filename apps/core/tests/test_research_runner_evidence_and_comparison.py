"""`research_runner.evidence`/`research_runner.comparison` (task
requirements 1's final stage, 3, and 4). Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DatasetId, FingerprintRef

from aurum_core.common.identifiers import new_id
from aurum_core.marketdata.dataset_certification import DatasetCertificationReport
from aurum_core.research.metrics import compute_metrics
from aurum_core.research.regime_validation import build_regime_validation_report
from aurum_core.research_runner import compare_research_runs, persist_run_evidence
from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.models import (
    ResearchEvidenceRow,
    ResearchReportRow,
    ResearchRunRow,
)

_WINDOW_START = datetime(2026, 6, 30, 20, 0, tzinfo=UTC)
_WINDOW_END = datetime(2026, 7, 15, 0, 0, tzinfo=UTC)


def _fake_certification(
    *, instrument: str, timeframe: str, rows: int, status: str = "CERTIFIED"
) -> DatasetCertificationReport:
    return DatasetCertificationReport(
        dataset_id=DatasetId(f"test-dataset-{uuid4().hex[:8]}"),
        dataset_fingerprint=FingerprintRef("fp"),
        canonical_instrument=instrument,
        timeframe=timeframe,
        source_provider="test",
        source_revision="rev-1",
        first_timestamp=_WINDOW_START,
        last_timestamp=_WINDOW_END,
        total_rows=rows,
        expected_rows=rows,
        missing_bar_count=0,
        duplicate_count=0,
        conflicting_duplicate_count=0,
        out_of_order_count=0,
        invalid_ohlc_count=0,
        invalid_numeric_count=0,
        weekend_anomaly_count=0,
        session_anomaly_count=0,
        max_observed_gap_seconds=None,
        timezone_interpretation="UTC",
        volume_semantics="unknown",
        bid_ask_available=False,
        certification_status=status,  # type: ignore[arg-type]
        certification_reasons=("ALL_CHECKS_PASSED",),
        code_version="v1",
        configuration_version="v1",
        vendor_normalization=None,
        certified_at=_WINDOW_END,
    )


def _insert_run(
    *, run_id: str, campaign_id: str, as_of: datetime, outcome: str = "completed"
) -> None:
    with session_scope() as session:
        session.add(
            ResearchRunRow(
                run_id=run_id,
                campaign_id=campaign_id,
                campaign_definition_id="def-test",
                as_of=as_of,
                started_at=as_of,
                finished_at=as_of,
                outcome=outcome,
                failed_stage=None,
                failure_reason=None,
            )
        )


def test_persist_run_evidence_writes_both_reports_and_one_evidence_row() -> None:
    instrument, timeframe = "EUR/USD", "1h"
    report = build_regime_validation_report(
        instrument=instrument, window_start=_WINDOW_START, window_end=_WINDOW_END
    )
    metrics = compute_metrics(trades=())

    campaign_id = f"test-evidence-{uuid4().hex[:8]}"
    run_id = new_id()
    _insert_run(run_id=run_id, campaign_id=campaign_id, as_of=_WINDOW_END)

    evidence_id = persist_run_evidence(
        run_id=run_id,
        campaign_id=campaign_id,
        instrument=instrument,
        timeframe=timeframe,
        dataset_certification=_fake_certification(
            instrument=instrument, timeframe=timeframe, rows=244
        ),
        dataset_manifest_id="test-manifest-id",
        integrity_state="verified",
        regime_validation_report=report,
        research_metrics=metrics,
        created_at=_WINDOW_END,
    )

    with session_scope() as session:
        evidence = session.get(ResearchEvidenceRow, evidence_id)
        assert evidence is not None
        assert evidence.run_id == run_id
        assert evidence.instrument == instrument
        assert evidence.integrity_state == "verified"
        assert evidence.certification_status == "CERTIFIED"
        assert evidence.confidence_summary["regime_frequency"] == dict(
            report.regime_frequency
        )

        reports = (
            session.query(ResearchReportRow)
            .filter(ResearchReportRow.run_id == run_id)
            .all()
        )
        assert {r.report_type for r in reports} == {
            "regime_validation",
            "research_metrics",
        }


def test_compare_research_runs_reports_first_run_as_having_no_predecessor() -> None:
    campaign_id = f"test-compare-first-{uuid4().hex[:8]}"
    run_id = new_id()
    _insert_run(run_id=run_id, campaign_id=campaign_id, as_of=_WINDOW_END)
    report = build_regime_validation_report(
        instrument="EUR/USD", window_start=_WINDOW_START, window_end=_WINDOW_END
    )
    persist_run_evidence(
        run_id=run_id,
        campaign_id=campaign_id,
        instrument="EUR/USD",
        timeframe="1h",
        dataset_certification=_fake_certification(
            instrument="EUR/USD", timeframe="1h", rows=244
        ),
        dataset_manifest_id="m",
        integrity_state="verified",
        regime_validation_report=report,
        research_metrics=compute_metrics(trades=()),
        created_at=_WINDOW_END,
    )

    comparison = compare_research_runs(run_id)
    assert comparison.previous_run_id is None
    assert comparison.previous_evidence_id is None
    assert "first recorded run" in comparison.narrative


def test_compare_research_runs_diffs_against_immediately_preceding_evidence() -> None:
    campaign_id = f"test-compare-diff-{uuid4().hex[:8]}"
    t1 = _WINDOW_END
    t2 = t1 + timedelta(days=1)

    run1, run2 = new_id(), new_id()
    _insert_run(run_id=run1, campaign_id=campaign_id, as_of=t1)
    with session_scope() as session:
        session.add(
            ResearchEvidenceRow(
                evidence_id=new_id(),
                run_id=run1,
                campaign_id=campaign_id,
                timestamp=t1,
                instrument="EUR/USD",
                timeframe="1h",
                dataset_manifest_id=None,
                dataset_certification_id=None,
                certification_status="CERTIFIED",
                integrity_state="verified",
                feature_engine_version=None,
                regime_engine_version=None,
                regime_taxonomy_version=None,
                report_id=None,
                confidence_summary={
                    "evaluation_count": 100,
                    "regime_frequency": {"uncertain": 100},
                    "insufficient_data_fraction": "1",
                    "marginal_fraction": "0",
                },
                created_at=t1,
            )
        )

    _insert_run(run_id=run2, campaign_id=campaign_id, as_of=t2, outcome="failed")
    with session_scope() as session:
        session.add(
            ResearchEvidenceRow(
                evidence_id=new_id(),
                run_id=run2,
                campaign_id=campaign_id,
                timestamp=t2,
                instrument="EUR/USD",
                timeframe="1h",
                dataset_manifest_id=None,
                dataset_certification_id=None,
                certification_status="CERTIFIED",
                integrity_state="verified",
                feature_engine_version=None,
                regime_engine_version=None,
                regime_taxonomy_version=None,
                report_id=None,
                confidence_summary={
                    "evaluation_count": 90,
                    "regime_frequency": {"uncertain": 70, "bull_trend": 20},
                    "insufficient_data_fraction": "0.8",
                    "marginal_fraction": "0.05",
                },
                created_at=t2,
            )
        )

    comparison = compare_research_runs(run2)
    assert comparison.previous_run_id == run1
    assert comparison.evaluation_count_delta == -10
    assert comparison.insufficient_data_fraction_delta == Decimal("-0.2")
    assert comparison.marginal_fraction_delta == Decimal("0.05")
    assert comparison.newly_available_regimes == ("bull_trend",)
    assert any("evaluation_count dropped" in w for w in comparison.regression_warnings)
    assert any("outcome is 'failed'" in w for w in comparison.regression_warnings)
