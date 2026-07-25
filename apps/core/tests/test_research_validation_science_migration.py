"""Migration `0053` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_portfolio_decision_authorization_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_validation_studies_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    study_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_studies (validation_study_id, "
        "target_type, target_id, version, parameters_version, "
        "overall_validation_score, assessments, outcome, reasoning, "
        "created_at) VALUES (:id, 'hypothesis', 'target-1', 1, "
        "'validation-science-v1', 0.8, '{}', 'validated', 'Validated.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": study_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": study_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_validation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_database_url)
    study_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_events (validation_study_id, kind, "
        "payload, recorded_at) VALUES (:id, 'ValidationCreated', '{}', :now) "
        "RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(insert, {"id": study_id, "now": now}).scalar_one()
        second_id = connection.execute(
            insert, {"id": study_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_validation_results_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_results (validation_result_id, "
        "validation_study_id, metric_type, value, narrative, created_at) "
        "VALUES (:id, 'study-1', 'sharpe_ratio', 1.2, 'A narrative.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": result_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": result_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_validation_results_allows_null_value() -> None:
    """`value` is nullable -- an undefined metric is honestly recorded
    as `NULL` (models.py `ValidationResultRow`)."""
    engine = create_engine(get_settings().research_database_url)
    result_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_results "
                "(validation_result_id, validation_study_id, metric_type, "
                "value, narrative, created_at) VALUES (:id, 'study-1', "
                "'exposure', NULL, 'Undefined.', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT value FROM research.validation_results WHERE "
                "validation_result_id = :id"
            ),
            {"id": result_id},
        ).one()
        assert row.value is None
    engine.dispose()


def test_validation_scores_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    score_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_scores (validation_score_id, "
        "validation_study_id, dimension_type, value, narrative, "
        "created_at) VALUES (:id, 'study-1', 'overall', 0.7, "
        "'A narrative.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": score_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": score_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_validation_evidence_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_evidence (validation_evidence_id, "
        "validation_study_id, category, evidence_type, value, detected, "
        "narrative, created_at) VALUES (:id, 'study-1', 'bias', "
        "'look_ahead_bias', NULL, false, 'Clear.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_validation_evidence_allows_null_detected() -> None:
    """`detected` is nullable -- overfitting/scientific-test findings
    don't always have a boolean pass/fail (models.py
    `ValidationEvidenceRow`)."""
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_evidence "
                "(validation_evidence_id, validation_study_id, category, "
                "evidence_type, value, detected, narrative, created_at) "
                "VALUES (:id, 'study-1', 'overfitting', "
                "'deflated_sharpe_ratio', 0.5, NULL, 'A narrative.', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT detected FROM research.validation_evidence WHERE "
                "validation_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.detected is None
    engine.dispose()


def test_validation_snapshots_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    snapshot_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_snapshots (validation_snapshot_id, "
        "validation_study_id, summary, statistical_findings, "
        "bias_findings, robustness_findings, failure_conditions, "
        "confidence_assessment, recommendation, created_at) VALUES "
        "(:id, :study_id, 'Summary.', 'Stats.', 'Bias.', 'Robustness.', "
        "'None.', 'Confidence.', 'Recommendation.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": snapshot_id,
                "study_id": f"study-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": snapshot_id,
                    "study_id": f"study-{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_validation_snapshots_rejects_duplicate_validation_study_id() -> None:
    """`validation_snapshots.validation_study_id` is `unique=True` --
    one snapshot per study (docs/69 §4)."""
    engine = create_engine(get_settings().research_database_url)
    shared_study_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_snapshots (validation_snapshot_id, "
        "validation_study_id, summary, statistical_findings, "
        "bias_findings, robustness_findings, failure_conditions, "
        "confidence_assessment, recommendation, created_at) VALUES "
        "(:id, :study_id, 'Summary.', 'Stats.', 'Bias.', 'Robustness.', "
        "'None.', 'Confidence.', 'Recommendation.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"snap-{uuid4().hex[:8]}",
                "study_id": shared_study_id,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"snap-{uuid4().hex[:8]}",
                    "study_id": shared_study_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_validation_history_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_history (validation_history_id, "
        "target_type, target_id, previous_validation_study_id, "
        "new_validation_study_id, previous_score, new_score, "
        "previous_outcome, new_outcome, new_version, recorded_at) VALUES "
        "(:id, 'hypothesis', 'target-1', 'study-1', 'study-2', 0.6, 0.8, "
        "'conditionally_validated', 'validated', 2, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_validation_reports_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    report_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_reports (validation_report_id, "
        "validation_study_id, report_text, metrics_summary, "
        "scores_summary, evidence_summary, created_at) VALUES "
        "(:id, :study_id, 'Report text.', '{}', '{}', '{}', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": report_id,
                "study_id": f"study-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": report_id,
                    "study_id": f"study-{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_validation_reports_rejects_duplicate_validation_study_id() -> None:
    """`validation_reports.validation_study_id` is `unique=True` -- one
    report per study (docs/69 §4.8)."""
    engine = create_engine(get_settings().research_database_url)
    shared_study_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.validation_reports (validation_report_id, "
        "validation_study_id, report_text, metrics_summary, "
        "scores_summary, evidence_summary, created_at) VALUES "
        "(:id, :study_id, 'Report text.', '{}', '{}', '{}', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"report-{uuid4().hex[:8]}",
                "study_id": shared_study_id,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"report-{uuid4().hex[:8]}",
                    "study_id": shared_study_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_validation_studies_assessments_round_trips_as_jsonb() -> None:
    engine = create_engine(get_settings().research_database_url)
    study_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_studies "
                "(validation_study_id, target_type, target_id, version, "
                "parameters_version, overall_validation_score, "
                "assessments, outcome, reasoning, created_at) VALUES "
                "(:id, 'hypothesis', 'target-1', 1, 'validation-science-v1', "
                "0.8, '{\"historical_robustness\": \"0.7\"}', 'validated', "
                "'Validated.', :now)"
            ),
            {"id": study_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT assessments FROM research.validation_studies WHERE "
                "validation_study_id = :id"
            ),
            {"id": study_id},
        ).one()
        assert row.assessments == {"historical_robustness": "0.7"}
    engine.dispose()


def test_validation_evidence_accepts_arbitrary_evidence_type_string() -> None:
    """`evidence_type` has no database-level `CHECK` constraint --
    closed-set documentation happens in Python (`bias.py
    KNOWN_BIAS_TYPES`/`overfitting.py KNOWN_OVERFITTING_METRIC_TYPES`/
    `scientific_tests.py KNOWN_SCIENTIFIC_TEST_TYPES`), not the schema,
    mirroring every prior milestone's identical convention."""
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_evidence "
                "(validation_evidence_id, validation_study_id, category, "
                "evidence_type, value, detected, narrative, created_at) "
                "VALUES (:id, 'study-1', 'bias', 'a_future_bias_type', "
                "NULL, false, 'A narrative.', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT evidence_type FROM research.validation_evidence "
                "WHERE validation_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.evidence_type == "a_future_bias_type"
    engine.dispose()


def test_validation_studies_accepts_arbitrary_outcome_string() -> None:
    """`outcome` has no database-level `CHECK` constraint either --
    closed-set documentation happens in Python (`lifecycle.py
    ALL_VALIDATION_OUTCOMES`)."""
    engine = create_engine(get_settings().research_database_url)
    study_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_studies "
                "(validation_study_id, target_type, target_id, version, "
                "parameters_version, overall_validation_score, "
                "assessments, outcome, reasoning, created_at) VALUES "
                "(:id, 'hypothesis', 'target-1', 1, 'validation-science-v1', "
                "0.8, '{}', 'a_future_outcome', 'Reasoning.', :now)"
            ),
            {"id": study_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT outcome FROM research.validation_studies WHERE "
                "validation_study_id = :id"
            ),
            {"id": study_id},
        ).one()
        assert row.outcome == "a_future_outcome"
    engine.dispose()
