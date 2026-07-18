"""T-SCHEMA: proves the `aurum_alpha_discovery` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_strategy_evolution_schema_grants.py`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_alpha_candidates() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    candidate_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_candidates "
                "(alpha_candidate_id, name, source_strategy, source_hypothesis, "
                "source_relationship, experiment_id, signal_type, notes, created_at) "
                "VALUES (:id, 'n', NULL, NULL, NULL, NULL, 'momentum', NULL, :now)"
            ),
            {"id": candidate_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT signal_type FROM alpha_discovery.alpha_candidates "
                "WHERE alpha_candidate_id = :id"
            ),
            {"id": candidate_id},
        ).one()
        assert row.signal_type == "momentum"
    engine.dispose()


def test_role_cannot_update_alpha_candidates() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    candidate_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_candidates "
                "(alpha_candidate_id, name, source_strategy, source_hypothesis, "
                "source_relationship, experiment_id, signal_type, notes, created_at) "
                "VALUES (:id, 'n', NULL, NULL, NULL, NULL, 'momentum', NULL, :now)"
            ),
            {"id": candidate_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE alpha_discovery.alpha_candidates SET name = 'other' "
                    "WHERE alpha_candidate_id = :id"
                ),
                {"id": candidate_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_alpha_candidates() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM alpha_discovery.alpha_candidates"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_alpha_candidate_events() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    candidate_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_candidate_events "
                "(alpha_candidate_id, kind, payload, recorded_at) "
                "VALUES (:id, 'DISCOVERED', '{}', :now)"
            ),
            {"id": candidate_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE alpha_discovery.alpha_candidate_events SET kind = 'other' "
                    "WHERE alpha_candidate_id = :id"
                ),
                {"id": candidate_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_alpha_candidate_events() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM alpha_discovery.alpha_candidate_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_alpha_evidence() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_evidence "
                "(evidence_id, alpha_candidate_id, evidence_type, reference, summary, "
                "created_at) "
                "VALUES (:id, 'cand-1', 'market_universe', 'ref-1', 's', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT evidence_type FROM alpha_discovery.alpha_evidence "
                "WHERE evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.evidence_type == "market_universe"
    engine.dispose()


def test_role_cannot_update_alpha_evidence() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_evidence "
                "(evidence_id, alpha_candidate_id, evidence_type, reference, summary, "
                "created_at) "
                "VALUES (:id, 'cand-1', 'market_universe', 'ref-1', 's', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE alpha_discovery.alpha_evidence SET reference = 'other' "
                    "WHERE evidence_id = :id"
                ),
                {"id": evidence_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_alpha_evidence() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM alpha_discovery.alpha_evidence"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_alpha_assessments() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    assessment_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_assessments "
                "(assessment_id, alpha_candidate_id, validation_reference, "
                "monte_carlo_reference, behavioural_reference, assessment_result, "
                "confidence, summary, created_at) "
                "VALUES (:id, 'cand-1', NULL, NULL, NULL, 'supports', 0.7, 's', :now)"
            ),
            {"id": assessment_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT assessment_result FROM alpha_discovery.alpha_assessments "
                "WHERE assessment_id = :id"
            ),
            {"id": assessment_id},
        ).one()
        assert row.assessment_result == "supports"
    engine.dispose()


def test_role_cannot_update_alpha_assessments() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    assessment_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO alpha_discovery.alpha_assessments "
                "(assessment_id, alpha_candidate_id, validation_reference, "
                "monte_carlo_reference, behavioural_reference, assessment_result, "
                "confidence, summary, created_at) "
                "VALUES (:id, 'cand-1', NULL, NULL, NULL, 'supports', 0.7, 's', :now)"
            ),
            {"id": assessment_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE alpha_discovery.alpha_assessments SET assessment_result = 'other' "
                    "WHERE assessment_id = :id"
                ),
                {"id": assessment_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_alpha_assessments() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM alpha_discovery.alpha_assessments"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_alpha_discovery_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `alpha_discovery`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM alpha_discovery.alpha_candidates"))
    engine.dispose()
