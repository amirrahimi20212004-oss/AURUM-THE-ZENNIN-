"""Migration `0047` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_edge_lifecycle_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_opportunities_rejects_duplicate_opportunity_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.opportunities (opportunity_id, edge_id, "
        "regime_context, created_at) VALUES (:id, 'e-1', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": opportunity_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": opportunity_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_opportunity_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.opportunity_events (opportunity_id, kind, payload, "
        "recorded_at) VALUES (:id, 'OpportunityCreated', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": opportunity_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": opportunity_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_opportunity_scores_rejects_duplicate_opportunity_score_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    score_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.opportunity_scores (opportunity_score_id, "
        "opportunity_id, components, weights, overall_score, created_at) "
        'VALUES (:id, \'o-1\', \'{"a": "0.5"}\', \'{"a": "1"}\', 0.5, :now)'
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": score_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": score_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_opportunity_rankings_rejects_duplicate_opportunity_ranking_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    ranking_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.opportunity_rankings (opportunity_ranking_id, "
        "opportunity_id, edge_id, rank, overall_score, confidence, "
        "ranking_version, evaluation_timestamp, created_at) "
        "VALUES (:id, 'o-1', 'e-1', 1, 0.7, 0.8, 1, :now, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": ranking_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": ranking_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_opportunity_ranking_history_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.opportunity_ranking_history "
        "(opportunity_ranking_history_id, opportunity_id, "
        "previous_opportunity_ranking_id, new_opportunity_ranking_id, "
        "previous_rank, new_rank, previous_overall_score, new_overall_score, "
        "new_ranking_version, recorded_at) "
        "VALUES (:id, 'o-1', 'r-1', 'r-2', 2, 1, 0.4, 0.6, 2, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_opportunities_accepts_null_regime_context() -> None:
    engine = create_engine(get_settings().research_database_url)
    opportunity_id = f"migration-test-{uuid4().hex[:12]}"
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
                "SELECT regime_context FROM research.opportunities WHERE "
                "opportunity_id = :id"
            ),
            {"id": opportunity_id},
        ).one()
        assert row.regime_context is None
    engine.dispose()


def test_opportunity_scores_accepts_jsonb_components_and_weights() -> None:
    engine = create_engine(get_settings().research_database_url)
    score_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.opportunity_scores (opportunity_score_id, "
                "opportunity_id, components, weights, overall_score, created_at) "
                "VALUES (:id, 'o-1', '{\"edge_health\": \"0.7\"}', "
                '\'{"edge_health": "1"}\', 0.7, :now)'
            ),
            {"id": score_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT components FROM research.opportunity_scores WHERE "
                "opportunity_score_id = :id"
            ),
            {"id": score_id},
        ).one()
        assert row.components == {"edge_health": "0.7"}
    engine.dispose()
