"""T-SCHEMA for Milestone 5's new `decisions` tables (migration 0013):
`aurum_pipeline` can insert/select `eligibility_results`/
`validation_results`/`ranking_results` (including their sequences) but
cannot update or delete them. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_pipeline_role_can_insert_and_select_eligibility_results() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    correlation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decisions.eligibility_results "
                "(correlation_id, strategy_id, strategy_version, status, reason_codes, recorded_at) "
                "VALUES (:correlation_id, 's', 'v1', 'eligible', '{ALL_CHECKS_PASSED}', :now)"
            ),
            {"correlation_id": correlation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT status FROM decisions.eligibility_results WHERE correlation_id = :correlation_id"
            ),
            {"correlation_id": correlation_id},
        ).one()
        assert row.status == "eligible"
    engine.dispose()


def test_pipeline_role_cannot_update_eligibility_results() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    correlation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decisions.eligibility_results "
                "(correlation_id, strategy_id, strategy_version, status, reason_codes, recorded_at) "
                "VALUES (:correlation_id, 's', 'v1', 'eligible', '{ALL_CHECKS_PASSED}', :now)"
            ),
            {"correlation_id": correlation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE decisions.eligibility_results SET status = 'unavailable' "
                    "WHERE correlation_id = :correlation_id"
                ),
                {"correlation_id": correlation_id},
            )
            connection.commit()
    engine.dispose()


def test_pipeline_role_can_insert_validation_results_using_its_sequence() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    correlation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decisions.validation_results "
                "(correlation_id, setup_id, strategy_id, strategy_version, status, reason_codes, recorded_at) "
                "VALUES (:correlation_id, 'hash', 's', 'v1', 'accepted', '{ALL_CHECKS_PASSED}', :now)"
            ),
            {"correlation_id": correlation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
    engine.dispose()


def test_pipeline_role_cannot_delete_validation_results() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM decisions.validation_results"))
        connection.commit()
    engine.dispose()


def test_pipeline_role_can_insert_ranking_results_using_its_sequence() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    correlation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO decisions.ranking_results "
                "(correlation_id, setup_id, strategy_id, strategy_version, status, rank, "
                "reason_codes, ranking_policy_version, recorded_at) "
                "VALUES (:correlation_id, 'hash', 's', 'v1', 'published', 1, "
                "'{BEST_RANKED}', 'v0-deterministic-tiebreak-baseline', :now)"
            ),
            {"correlation_id": correlation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
    engine.dispose()


def test_pipeline_role_cannot_delete_ranking_results() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM decisions.ranking_results"))
        connection.commit()
    engine.dispose()
