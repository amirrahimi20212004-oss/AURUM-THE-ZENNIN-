"""T-SCHEMA: proves the `aurum_decision_engine` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_portfolio_intelligence_schema_grants.py`. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_decisions() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decisions "
                "(decision_id, decision_name, decision_type, priority, "
                "overall_confidence, evidence_grade, notes, created_at) "
                "VALUES (:id, 'n', 'x', 1, 0.5, 'grade_b', NULL, :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT decision_type FROM decision_engine.decisions "
                "WHERE decision_id = :id"
            ),
            {"id": decision_id},
        ).one()
        assert row.decision_type == "x"
    engine.dispose()


def test_role_cannot_update_decisions() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decisions "
                "(decision_id, decision_name, decision_type, priority, "
                "overall_confidence, evidence_grade, notes, created_at) "
                "VALUES (:id, 'n', 'x', 1, 0.5, 'grade_b', NULL, :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE decision_engine.decisions SET decision_name = 'other' "
                    "WHERE decision_id = :id"
                ),
                {"id": decision_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decisions() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM decision_engine.decisions"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_decision_events() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decision_events "
                "(decision_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE decision_engine.decision_events SET kind = 'other' "
                    "WHERE decision_id = :id"
                ),
                {"id": decision_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_events() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM decision_engine.decision_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_decision_evidence() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decision_evidence "
                "(evidence_id, decision_id, source_module, source_reference, "
                "evidence_type, weight, created_at) "
                "VALUES (:id, 'dec-1', 'alpha_discovery', 'ref-1', "
                "'signal_strength', 0.8, :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT source_module FROM decision_engine.decision_evidence "
                "WHERE evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.source_module == "alpha_discovery"
    engine.dispose()


def test_role_cannot_update_decision_evidence() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decision_evidence "
                "(evidence_id, decision_id, source_module, source_reference, "
                "evidence_type, weight, created_at) "
                "VALUES (:id, 'dec-1', 'alpha_discovery', 'ref-1', "
                "'signal_strength', 0.8, :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE decision_engine.decision_evidence "
                    "SET source_module = 'other' WHERE evidence_id = :id"
                ),
                {"id": evidence_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_evidence() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM decision_engine.decision_evidence"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_decision_recommendations() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    recommendation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decision_recommendations "
                "(recommendation_id, decision_id, portfolio_id, alpha_candidate_id, "
                "strategy_id, recommendation, suggested_allocation, notes, created_at) "
                "VALUES (:id, 'dec-1', NULL, 'alpha-1', NULL, 'increase', 5.0, NULL, "
                ":now)"
            ),
            {"id": recommendation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT recommendation FROM "
                "decision_engine.decision_recommendations "
                "WHERE recommendation_id = :id"
            ),
            {"id": recommendation_id},
        ).one()
        assert row.recommendation == "increase"
    engine.dispose()


def test_role_cannot_update_decision_recommendations() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    recommendation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decision_engine.decision_recommendations "
                "(recommendation_id, decision_id, portfolio_id, alpha_candidate_id, "
                "strategy_id, recommendation, suggested_allocation, notes, created_at) "
                "VALUES (:id, 'dec-1', NULL, 'alpha-1', NULL, 'increase', 5.0, NULL, "
                ":now)"
            ),
            {"id": recommendation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE decision_engine.decision_recommendations "
                    "SET recommendation = 'other' WHERE recommendation_id = :id"
                ),
                {"id": recommendation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_recommendations() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM decision_engine.decision_recommendations"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_portfolio_intelligence_schema() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM portfolio_intelligence.portfolios"))
    engine.dispose()


def test_other_roles_cannot_read_decision_engine_schema() -> None:
    """The reverse boundary: `portfolio_intelligence`'s own role must
    not gain access to `decision_engine`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()
