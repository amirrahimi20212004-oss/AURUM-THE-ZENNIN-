"""Migration/grant test for `registry.strategy_registrations` /
`strategy_state_events` (Milestone 5, migration 0012): the unique
constraint on `(strategy_id, version)` is DB-enforced, and the
`aurum_registry` role can insert/select but not update/delete. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from aurum_core.common.config import get_settings


def test_strategy_registrations_rejects_duplicate_strategy_id_and_version() -> None:
    engine = create_engine(get_settings().registry_database_url)
    strategy_id = f"migration-test-strategy-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO registry.strategy_registrations "
        "(id, strategy_id, version, implementation_status, supported_regimes, "
        "prohibited_regimes, supported_sessions, required_features, "
        "required_market_context, required_news_context, created_at) "
        "VALUES (:id, :strategy_id, 'v1', 'implemented', '{}', '{}', '{}', '{}', '{}', '{}', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {"id": str(uuid4()), "strategy_id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": str(uuid4()),
                    "strategy_id": strategy_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_registry_role_cannot_update_strategy_registrations() -> None:
    engine = create_engine(get_settings().registry_database_url)
    strategy_id = f"grant-test-strategy-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO registry.strategy_registrations "
                "(id, strategy_id, version, implementation_status, supported_regimes, "
                "prohibited_regimes, supported_sessions, required_features, "
                "required_market_context, required_news_context, created_at) "
                "VALUES (:id, :strategy_id, 'v1', 'implemented', '{}', '{}', '{}', '{}', '{}', '{}', :now)"
            ),
            {"id": str(uuid4()), "strategy_id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE registry.strategy_registrations SET implementation_status = 'not_implemented' "
                    "WHERE strategy_id = :strategy_id"
                ),
                {"strategy_id": strategy_id},
            )
            connection.commit()
    engine.dispose()


def test_registry_role_can_insert_strategy_state_events_using_its_sequence() -> None:
    """Proves the `strategy_state_events_id_seq` USAGE grant is present —
    the exact grant Milestone 4's migration 0010 initially forgot (see
    project memory); this test would fail with `InsufficientPrivilege`
    if migration 0012 repeated that mistake."""
    engine = create_engine(get_settings().registry_database_url)
    strategy_id = f"seq-grant-test-strategy-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO registry.strategy_registrations "
                "(id, strategy_id, version, implementation_status, supported_regimes, "
                "prohibited_regimes, supported_sessions, required_features, "
                "required_market_context, required_news_context, created_at) "
                "VALUES (:id, :strategy_id, 'v1', 'implemented', '{}', '{}', '{}', '{}', '{}', '{}', :now)"
            ),
            {"id": str(uuid4()), "strategy_id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.execute(
            text(
                "INSERT INTO registry.strategy_state_events "
                "(strategy_id, version, validation_status, research_status, health_state, "
                "activation_state, note, occurred_at) "
                "VALUES (:strategy_id, 'v1', 'not_yet_validated', 'not_yet_researched', "
                "'healthy', 'unavailable', 'seq grant check', :now)"
            ),
            {"strategy_id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
    engine.dispose()
