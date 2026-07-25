"""T-SCHEMA: proves the *existing* `aurum_research` role is genuinely
insert-only against the eight new validation-science tables too (docs/02
P-06/P-10). No new role/schema this milestone. Mirrors
`test_portfolio_decision_authorization_schema_grants.py`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def _engine() -> Engine:
    return create_engine(get_settings().research_database_url)


# --- validation_studies -------------------------------------------------


def test_role_can_insert_and_select_validation_studies() -> None:
    engine = _engine()
    study_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_studies (validation_study_id, "
                "target_type, target_id, version, parameters_version, "
                "overall_validation_score, assessments, outcome, reasoning, "
                "created_at) VALUES (:id, 'hypothesis', 'target-1', 1, "
                "'validation-science-v1', 0.8, '{}', 'validated', "
                "'Validated.', :now)"
            ),
            {"id": study_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT parameters_version FROM research.validation_studies "
                "WHERE validation_study_id = :id"
            ),
            {"id": study_id},
        ).one()
        assert row.parameters_version == "validation-science-v1"
    engine.dispose()


def test_role_cannot_update_validation_studies() -> None:
    engine = _engine()
    study_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_studies (validation_study_id, "
                "target_type, target_id, version, parameters_version, "
                "overall_validation_score, assessments, outcome, reasoning, "
                "created_at) VALUES (:id, 'hypothesis', 'target-1', 1, "
                "'validation-science-v1', 0.8, '{}', 'validated', "
                "'Validated.', :now)"
            ),
            {"id": study_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_studies SET version = 2 "
                    "WHERE validation_study_id = :id"
                ),
                {"id": study_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_studies() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_studies"))
        connection.commit()
    engine.dispose()


# --- validation_events -------------------------------------------------


def test_role_can_insert_and_select_validation_events() -> None:
    engine = _engine()
    study_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_events (validation_study_id, "
                "kind, payload, recorded_at) VALUES (:id, 'ValidationCreated', "
                "'{}', :now)"
            ),
            {"id": study_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM research.validation_events WHERE "
                "validation_study_id = :id"
            ),
            {"id": study_id},
        ).one()
        assert row.kind == "ValidationCreated"
    engine.dispose()


def test_role_cannot_update_validation_events() -> None:
    engine = _engine()
    study_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_events (validation_study_id, "
                "kind, payload, recorded_at) VALUES (:id, 'ValidationCreated', "
                "'{}', :now)"
            ),
            {"id": study_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_events SET kind = "
                    "'ValidationRejected' WHERE validation_study_id = :id"
                ),
                {"id": study_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_events() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_events"))
        connection.commit()
    engine.dispose()


# --- validation_results -------------------------------------------------


def test_role_can_insert_and_select_validation_results() -> None:
    engine = _engine()
    result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_results (validation_result_id, "
                "validation_study_id, metric_type, value, narrative, "
                "created_at) VALUES (:id, 'study-1', 'sharpe_ratio', 1.2, "
                "'A narrative.', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT metric_type FROM research.validation_results WHERE "
                "validation_result_id = :id"
            ),
            {"id": result_id},
        ).one()
        assert row.metric_type == "sharpe_ratio"
    engine.dispose()


def test_role_cannot_update_validation_results() -> None:
    engine = _engine()
    result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_results (validation_result_id, "
                "validation_study_id, metric_type, value, narrative, "
                "created_at) VALUES (:id, 'study-1', 'sharpe_ratio', 1.2, "
                "'A narrative.', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_results SET value = 2.0 "
                    "WHERE validation_result_id = :id"
                ),
                {"id": result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_results() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_results"))
        connection.commit()
    engine.dispose()


# --- validation_scores -------------------------------------------------


def test_role_can_insert_and_select_validation_scores() -> None:
    engine = _engine()
    score_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_scores (validation_score_id, "
                "validation_study_id, dimension_type, value, narrative, "
                "created_at) VALUES (:id, 'study-1', 'overall', 0.7, "
                "'A narrative.', :now)"
            ),
            {"id": score_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT dimension_type FROM research.validation_scores WHERE "
                "validation_score_id = :id"
            ),
            {"id": score_id},
        ).one()
        assert row.dimension_type == "overall"
    engine.dispose()


def test_role_cannot_update_validation_scores() -> None:
    engine = _engine()
    score_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_scores (validation_score_id, "
                "validation_study_id, dimension_type, value, narrative, "
                "created_at) VALUES (:id, 'study-1', 'overall', 0.7, "
                "'A narrative.', :now)"
            ),
            {"id": score_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_scores SET value = 0.9 "
                    "WHERE validation_score_id = :id"
                ),
                {"id": score_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_scores() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_scores"))
        connection.commit()
    engine.dispose()


# --- validation_evidence -------------------------------------------------


def test_role_can_insert_and_select_validation_evidence() -> None:
    engine = _engine()
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_evidence "
                "(validation_evidence_id, validation_study_id, category, "
                "evidence_type, value, detected, narrative, created_at) "
                "VALUES (:id, 'study-1', 'bias', 'look_ahead_bias', NULL, "
                "false, 'Clear.', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT category FROM research.validation_evidence WHERE "
                "validation_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.category == "bias"
    engine.dispose()


def test_role_cannot_update_validation_evidence() -> None:
    engine = _engine()
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_evidence "
                "(validation_evidence_id, validation_study_id, category, "
                "evidence_type, value, detected, narrative, created_at) "
                "VALUES (:id, 'study-1', 'bias', 'look_ahead_bias', NULL, "
                "false, 'Clear.', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_evidence SET detected = true "
                    "WHERE validation_evidence_id = :id"
                ),
                {"id": evidence_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_evidence() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_evidence"))
        connection.commit()
    engine.dispose()


# --- validation_snapshots -------------------------------------------------


def test_role_can_insert_and_select_validation_snapshots() -> None:
    engine = _engine()
    snapshot_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_snapshots "
                "(validation_snapshot_id, validation_study_id, summary, "
                "statistical_findings, bias_findings, robustness_findings, "
                "failure_conditions, confidence_assessment, recommendation, "
                "created_at) VALUES (:id, :study_id, 'Summary.', 'Stats.', "
                "'Bias.', 'Robustness.', 'None.', 'Confidence.', "
                "'Recommendation.', :now)"
            ),
            {
                "id": snapshot_id,
                "study_id": f"study-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT summary FROM research.validation_snapshots WHERE "
                "validation_snapshot_id = :id"
            ),
            {"id": snapshot_id},
        ).one()
        assert row.summary == "Summary."
    engine.dispose()


def test_role_cannot_update_validation_snapshots() -> None:
    engine = _engine()
    snapshot_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_snapshots "
                "(validation_snapshot_id, validation_study_id, summary, "
                "statistical_findings, bias_findings, robustness_findings, "
                "failure_conditions, confidence_assessment, recommendation, "
                "created_at) VALUES (:id, :study_id, 'Summary.', 'Stats.', "
                "'Bias.', 'Robustness.', 'None.', 'Confidence.', "
                "'Recommendation.', :now)"
            ),
            {
                "id": snapshot_id,
                "study_id": f"study-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_snapshots SET summary = "
                    "'Changed.' WHERE validation_snapshot_id = :id"
                ),
                {"id": snapshot_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_snapshots() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_snapshots"))
        connection.commit()
    engine.dispose()


# --- validation_history -------------------------------------------------


def test_role_can_insert_and_select_validation_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_history "
                "(validation_history_id, target_type, target_id, "
                "previous_validation_study_id, new_validation_study_id, "
                "previous_score, new_score, previous_outcome, new_outcome, "
                "new_version, recorded_at) VALUES (:id, 'hypothesis', "
                "'target-1', 'study-1', 'study-2', 0.6, 0.8, "
                "'conditionally_validated', 'validated', 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_outcome FROM research.validation_history WHERE "
                "validation_history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_outcome == "validated"
    engine.dispose()


def test_role_cannot_update_validation_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_history "
                "(validation_history_id, target_type, target_id, "
                "previous_validation_study_id, new_validation_study_id, "
                "previous_score, new_score, previous_outcome, new_outcome, "
                "new_version, recorded_at) VALUES (:id, 'hypothesis', "
                "'target-1', 'study-1', 'study-2', 0.6, 0.8, "
                "'conditionally_validated', 'validated', 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_history SET new_version = 3 "
                    "WHERE validation_history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_history() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_history"))
        connection.commit()
    engine.dispose()


# --- validation_reports -------------------------------------------------


def test_role_can_insert_and_select_validation_reports() -> None:
    engine = _engine()
    report_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_reports "
                "(validation_report_id, validation_study_id, report_text, "
                "metrics_summary, scores_summary, evidence_summary, "
                "created_at) VALUES (:id, :study_id, 'Report text.', '{}', "
                "'{}', '{}', :now)"
            ),
            {
                "id": report_id,
                "study_id": f"study-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT report_text FROM research.validation_reports WHERE "
                "validation_report_id = :id"
            ),
            {"id": report_id},
        ).one()
        assert row.report_text == "Report text."
    engine.dispose()


def test_role_cannot_update_validation_reports() -> None:
    engine = _engine()
    report_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.validation_reports "
                "(validation_report_id, validation_study_id, report_text, "
                "metrics_summary, scores_summary, evidence_summary, "
                "created_at) VALUES (:id, :study_id, 'Report text.', '{}', "
                "'{}', '{}', :now)"
            ),
            {
                "id": report_id,
                "study_id": f"study-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.validation_reports SET report_text = "
                    "'Changed.' WHERE validation_report_id = :id"
                ),
                {"id": report_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_reports() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.validation_reports"))
        connection.commit()
    engine.dispose()
