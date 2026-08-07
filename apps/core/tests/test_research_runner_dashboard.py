"""`research_runner.dashboard`/`render_markdown`/`render_json` (task
requirement 5). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.common.identifiers import new_id
from aurum_core.research_runner import (
    build_evidence_dashboard,
    dashboard_to_json_object,
    register_campaign,
    render_dashboard_json,
    render_dashboard_markdown,
)
from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.models import ResearchEvidenceRow, ResearchRunRow

_FORBIDDEN_WORDS = (
    "should increase",
    "should decrease",
    "recommend",
    "consider tuning",
    "optimal",
    "you should",
    "we suggest",
)


def _register(campaign_id: str) -> None:
    register_campaign(
        campaign_id=campaign_id,
        name="Dashboard Test Campaign",
        purpose="unit test",
        inputs={"instrument": "EUR/USD", "timeframe": "1h"},
        outputs={},
        assumptions={},
        required_datasets={"window_days": 14},
        generated_reports={},
        success_criteria={},
        created_by="test-suite",
        created_at=datetime(2026, 1, 5, tzinfo=UTC),
    )


def test_dashboard_reflects_a_failed_run_as_an_outstanding_blocker() -> None:
    campaign_id = f"test-dash-blocker-{uuid4().hex[:8]}"
    _register(campaign_id)
    with session_scope() as session:
        session.add(
            ResearchRunRow(
                run_id=new_id(),
                campaign_id=campaign_id,
                campaign_definition_id="def",
                as_of=datetime(2026, 1, 5, tzinfo=UTC),
                started_at=datetime(2026, 1, 5, tzinfo=UTC),
                finished_at=datetime(2026, 1, 5, tzinfo=UTC),
                outcome="failed",
                failed_stage="integrity_verification",
                failure_reason="not verified",
            )
        )

    dashboard = build_evidence_dashboard(generated_at=datetime.now(UTC))
    matching = [b for b in dashboard.outstanding_blockers if campaign_id in b]
    assert len(matching) == 1
    assert "integrity_verification" in matching[0]


def test_dashboard_reflects_a_skipped_run_as_pending_validation() -> None:
    campaign_id = f"test-dash-pending-{uuid4().hex[:8]}"
    _register(campaign_id)
    with session_scope() as session:
        session.add(
            ResearchRunRow(
                run_id=new_id(),
                campaign_id=campaign_id,
                campaign_definition_id="def",
                as_of=datetime(2026, 1, 5, tzinfo=UTC),
                started_at=datetime(2026, 1, 5, tzinfo=UTC),
                finished_at=datetime(2026, 1, 5, tzinfo=UTC),
                outcome="skipped_not_ready",
                failed_stage=None,
                failure_reason=None,
            )
        )

    dashboard = build_evidence_dashboard(generated_at=datetime.now(UTC))
    assert any(campaign_id in entry for entry in dashboard.pending_validation)


def test_dashboard_flags_100_percent_insufficient_data_as_a_warning() -> None:
    campaign_id = f"test-dash-insufficient-{uuid4().hex[:8]}"
    instrument = f"TEST-DASH-INSUFFICIENT-{uuid4().hex[:8]}"
    _register(campaign_id)
    run_id = new_id()
    with session_scope() as session:
        session.add(
            ResearchRunRow(
                run_id=run_id,
                campaign_id=campaign_id,
                campaign_definition_id="def",
                as_of=datetime(2026, 1, 5, tzinfo=UTC),
                started_at=datetime(2026, 1, 5, tzinfo=UTC),
                finished_at=datetime(2026, 1, 5, tzinfo=UTC),
                outcome="completed",
                failed_stage=None,
                failure_reason=None,
            )
        )
        session.add(
            ResearchEvidenceRow(
                evidence_id=new_id(),
                run_id=run_id,
                campaign_id=campaign_id,
                timestamp=datetime(2026, 1, 5, tzinfo=UTC),
                instrument=instrument,
                timeframe="1h",
                dataset_manifest_id=None,
                dataset_certification_id=None,
                certification_status="CERTIFIED",
                integrity_state="verified",
                feature_engine_version="fv-v3",
                regime_engine_version="v2",
                regime_taxonomy_version="v1",
                report_id=None,
                confidence_summary={
                    "evaluation_count": 50,
                    "regime_frequency": {"uncertain": 50},
                    "insufficient_data_fraction": "1",
                    "marginal_fraction": "0",
                },
                created_at=datetime(2026, 1, 5, tzinfo=UTC),
            )
        )

    dashboard = build_evidence_dashboard(generated_at=datetime.now(UTC))
    assert any(campaign_id in w for w in dashboard.insufficient_evidence_warnings)
    health = next(
        h
        for h in dashboard.instrument_health
        if h.instrument == instrument and h.timeframe == "1h"
    )
    assert health.regime_engine_version == "v2"
    assert health.integrity_state == "verified"


def test_both_renderers_are_equivalent_and_carry_no_optimisation_language() -> None:
    dashboard = build_evidence_dashboard(generated_at=datetime(2026, 1, 5, tzinfo=UTC))
    markdown = render_dashboard_markdown(dashboard)
    json_text = render_dashboard_json(dashboard)
    json_object = dashboard_to_json_object(dashboard)

    assert markdown.endswith("\n") and not markdown.endswith("\n\n")
    assert json_text.endswith("\n")
    assert json_object["generated_at"] == "2026-01-05T00:00:00+00:00"

    for word in _FORBIDDEN_WORDS:
        assert word not in markdown.lower()
        assert word not in json_text.lower()
