"""T-SCHEMA: proves the *existing* `aurum_research` role is genuinely
insert-only against the five new opportunity-ranking tables too (docs/02
P-06/P-10). No new role/schema this milestone -- a second `research`
subpackage alongside `edge_lifecycle`. Mirrors
`test_research_edge_lifecycle_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_opportunities() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunities (opportunity_id, edge_id, "
                "regime_context, created_at) VALUES (:id, 'e-1', NULL, :now)"
            ),
            {"id": opportunity_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT edge_id FROM research.opportunities WHERE opportunity_id = :id"
            ),
            {"id": opportunity_id},
        ).one()
        assert row.edge_id == "e-1"
    engine.dispose()


def test_role_cannot_update_opportunities() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunities (opportunity_id, edge_id, "
                "regime_context, created_at) VALUES (:id, 'e-1', NULL, :now)"
            ),
            {"id": opportunity_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.opportunities SET edge_id = 'e-2' "
                    "WHERE opportunity_id = :id"
                ),
                {"id": opportunity_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_opportunities() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.opportunities"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_opportunity_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_events (opportunity_id, kind, "
                "payload, recorded_at) VALUES (:id, 'OpportunityCreated', '{}', :now)"
            ),
            {"id": opportunity_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM research.opportunity_events WHERE opportunity_id = :id"
            ),
            {"id": opportunity_id},
        ).one()
        assert row.kind == "OpportunityCreated"
    engine.dispose()


def test_role_cannot_update_opportunity_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_events (opportunity_id, kind, "
                "payload, recorded_at) VALUES (:id, 'OpportunityCreated', '{}', :now)"
            ),
            {"id": opportunity_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.opportunity_events SET kind = 'other' "
                    "WHERE opportunity_id = :id"
                ),
                {"id": opportunity_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_opportunity_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.opportunity_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_opportunity_scores() -> None:
    engine = create_engine(get_settings().research_database_url)
    score_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_scores (opportunity_score_id, "
                "opportunity_id, components, weights, overall_score, created_at) "
                'VALUES (:id, \'o-1\', \'{"a": "0.5"}\', \'{"a": "1"}\', 0.5, :now)'
            ),
            {"id": score_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT overall_score FROM research.opportunity_scores WHERE "
                "opportunity_score_id = :id"
            ),
            {"id": score_id},
        ).one()
        assert row.overall_score == 0.5
    engine.dispose()


def test_role_cannot_update_opportunity_scores() -> None:
    engine = create_engine(get_settings().research_database_url)
    score_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_scores (opportunity_score_id, "
                "opportunity_id, components, weights, overall_score, created_at) "
                'VALUES (:id, \'o-1\', \'{"a": "0.5"}\', \'{"a": "1"}\', 0.5, :now)'
            ),
            {"id": score_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.opportunity_scores SET overall_score = 0.9 "
                    "WHERE opportunity_score_id = :id"
                ),
                {"id": score_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_opportunity_scores() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.opportunity_scores"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_opportunity_rankings() -> None:
    engine = create_engine(get_settings().research_database_url)
    ranking_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_rankings (opportunity_ranking_id, "
                "opportunity_id, edge_id, rank, overall_score, confidence, "
                "ranking_version, evaluation_timestamp, created_at) "
                "VALUES (:id, 'o-1', 'e-1', 1, 0.7, 0.8, 1, :now, :now)"
            ),
            {"id": ranking_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT rank FROM research.opportunity_rankings WHERE "
                "opportunity_ranking_id = :id"
            ),
            {"id": ranking_id},
        ).one()
        assert row.rank == 1
    engine.dispose()


def test_role_cannot_update_opportunity_rankings() -> None:
    engine = create_engine(get_settings().research_database_url)
    ranking_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_rankings (opportunity_ranking_id, "
                "opportunity_id, edge_id, rank, overall_score, confidence, "
                "ranking_version, evaluation_timestamp, created_at) "
                "VALUES (:id, 'o-1', 'e-1', 1, 0.7, 0.8, 1, :now, :now)"
            ),
            {"id": ranking_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.opportunity_rankings SET rank = 2 "
                    "WHERE opportunity_ranking_id = :id"
                ),
                {"id": ranking_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_opportunity_rankings() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.opportunity_rankings"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_opportunity_ranking_history() -> None:
    engine = create_engine(get_settings().research_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_ranking_history "
                "(opportunity_ranking_history_id, opportunity_id, "
                "previous_opportunity_ranking_id, new_opportunity_ranking_id, "
                "previous_rank, new_rank, previous_overall_score, "
                "new_overall_score, new_ranking_version, recorded_at) "
                "VALUES (:id, 'o-1', 'r-1', 'r-2', 2, 1, 0.4, 0.6, 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_rank FROM research.opportunity_ranking_history WHERE "
                "opportunity_ranking_history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_rank == 1
    engine.dispose()


def test_role_cannot_update_opportunity_ranking_history() -> None:
    engine = create_engine(get_settings().research_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_ranking_history "
                "(opportunity_ranking_history_id, opportunity_id, "
                "previous_opportunity_ranking_id, new_opportunity_ranking_id, "
                "previous_rank, new_rank, previous_overall_score, "
                "new_overall_score, new_ranking_version, recorded_at) "
                "VALUES (:id, 'o-1', 'r-1', 'r-2', 2, 1, 0.4, 0.6, 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.opportunity_ranking_history SET new_rank = 5 "
                    "WHERE opportunity_ranking_history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_opportunity_ranking_history() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.opportunity_ranking_history"))
        connection.commit()
    engine.dispose()


# --- Cross-schema isolation -------------------------------------------------


def test_research_role_cannot_read_edge_schema() -> None:
    """Unchanged from Milestone 44 -- `aurum_research` genuinely has no
    access to the pre-existing `edge` schema (Milestone 16/17)."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_research_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from every prior milestone extending an existing
    schema -- the `aurum_research` role's own schema-isolation boundary
    is untouched."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_decision_engine_role_cannot_read_opportunity_rankings_table() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new `opportunity_rankings` table either -- schema
    isolation is bidirectional and this milestone adds no new
    exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.opportunity_rankings"))
    engine.dispose()
