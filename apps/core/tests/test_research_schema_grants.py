"""T-SCHEMA: proves the `aurum_research` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10). Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_research_role_cannot_update_hypotheses() -> None:
    engine = create_engine(get_settings().research_database_url)
    hypothesis_id = f"grant-test-hyp-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.hypotheses "
                "(hypothesis_id, family_id, statement, mechanism_reasoning, source, "
                "registered_by, registered_at) "
                "VALUES (:id, 'fam', 's', 'm', 'human', 'tester', :now)"
            ),
            {"id": hypothesis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.hypotheses SET statement = 'tampered' "
                    "WHERE hypothesis_id = :id"
                ),
                {"id": hypothesis_id},
            )
            connection.commit()
    engine.dispose()


def test_research_role_cannot_delete_hypothesis_status_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.hypothesis_status_events"))
        connection.commit()
    engine.dispose()


def test_research_role_cannot_read_registry_schema() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM registry.configuration_versions"))
    engine.dispose()


def test_registry_role_cannot_read_research_schema() -> None:
    engine = create_engine(get_settings().registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.hypotheses"))
    engine.dispose()


def test_research_role_cannot_update_experiments() -> None:
    engine = create_engine(get_settings().research_database_url)
    experiment_id = f"grant-test-exp-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.experiments "
                "(experiment_id, hypothesis_id, family_id, strategy_id, strategy_version, "
                "parameter_set_version, dataset_manifest_id, manifest_regions_read, "
                "feature_engine_version, feature_vector_schema_version, regime_taxonomy_version, "
                "regime_engine_version, execution_model_version, risk_profile_version, "
                "application_commit_hash, random_seed, partition, trial_number, is_frictionless, "
                "outcome_status, metrics, created_at) "
                "VALUES (:id, 'h', 'f', 's', 'v1', 'v1', 'm', '{}', 'v1', 'fv-v1', 'v1', 'v1', "
                "'v1', 'v1', 'deadbeef', 1, 'in_sample', 1, false, 'pending', '{}'::jsonb, :now)"
            ),
            {"id": experiment_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.experiments SET outcome_status = 'invalid' WHERE experiment_id = :id"
                ),
                {"id": experiment_id},
            )
            connection.commit()
    engine.dispose()


def test_research_role_cannot_delete_trades() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.trades"))
        connection.commit()
    engine.dispose()


def test_research_role_cannot_update_reports() -> None:
    engine = create_engine(get_settings().research_database_url)
    report_id = f"grant-test-report-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.reports "
                "(report_id, experiment_id, verdict, reasons, failed_checks, "
                "contamination_status, document, created_at) "
                "VALUES (:id, 'e', 'insufficient_evidence', '{}', '{}', 'clean', '{}'::jsonb, :now)"
            ),
            {"id": report_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.reports SET verdict = 'proceed' WHERE report_id = :id"
                ),
                {"id": report_id},
            )
            connection.commit()
    engine.dispose()


def test_research_role_cannot_update_holdout_unlocks() -> None:
    """Milestone 15 Part G: the holdout-unlock governance record must be
    genuinely append-only at the database level, not merely by
    application-level convention — the same guarantee every other
    `research` table already has."""
    engine = create_engine(get_settings().research_database_url)
    family_id = f"grant-test-holdout-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.holdout_unlocks "
                "(unlock_id, family_id, hypothesis_id, dataset_manifest_id, "
                "reviewer_identity, reason, scope_note, authorized_at, recorded_at) "
                "VALUES (:unlock_id, :family_id, 'h', 'm', 'tester', 'r', 's', :now, :now)"
            ),
            {"unlock_id": family_id, "family_id": family_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.holdout_unlocks SET reason = 'tampered' "
                    "WHERE family_id = :family_id"
                ),
                {"family_id": family_id},
            )
            connection.commit()
    engine.dispose()


def test_research_role_cannot_delete_holdout_unlocks() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.holdout_unlocks"))
        connection.commit()
    engine.dispose()
