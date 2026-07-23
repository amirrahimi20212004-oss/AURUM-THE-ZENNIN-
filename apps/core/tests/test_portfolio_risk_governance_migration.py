"""Migration `0051` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_portfolio_capital_allocation_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_risk_reviews_rejects_duplicate_risk_review_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    review_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_reviews (risk_review_id, allocation_set_id, "
        "version, parameters_version, overall_governance_score, assessments, "
        "created_at) VALUES (:id, 'set-1', 1, 'risk-governance-v1', 0.8, '{}', "
        ":now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": review_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": review_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_risk_review_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    review_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_review_events (risk_review_id, kind, "
        "payload, recorded_at) VALUES (:id, 'RiskReviewCreated', '{}', :now) "
        "RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": review_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": review_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_risk_constraints_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    constraint_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_constraints (risk_constraint_id, "
        "risk_review_id, constraint_type, target_reference, limit_value, "
        "observed_value, breached, created_at) VALUES (:id, 'review-1', "
        "'max_position_size', 'portfolio', 0.4, 0.3, false, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": constraint_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": constraint_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_risk_violations_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    violation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_violations (risk_violation_id, "
        "risk_review_id, constraint_type, observed_value, threshold, severity, "
        "recommendation, created_at) VALUES (:id, 'review-1', "
        "'max_position_size', 0.5, 0.4, 'medium', 'Reduce it.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": violation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": violation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_risk_decisions_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_decisions (risk_decision_id, risk_review_id, "
        "outcome, reasoning, created_at) VALUES (:id, :review_id, 'approved', "
        "'Approved: no constraint violations.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": decision_id,
                "review_id": f"review-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": decision_id,
                    "review_id": f"review-{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_risk_decisions_rejects_duplicate_risk_review_id() -> None:
    """`risk_decisions.risk_review_id` is `unique=True` -- one decision
    per review (docs/67 §4)."""
    engine = create_engine(get_settings().portfolio_database_url)
    shared_review_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_decisions (risk_decision_id, risk_review_id, "
        "outcome, reasoning, created_at) VALUES (:id, :review_id, 'approved', "
        "'Approved.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"decision-{uuid4().hex[:8]}",
                "review_id": shared_review_id,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"decision-{uuid4().hex[:8]}",
                    "review_id": shared_review_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_risk_review_history_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.risk_review_history (risk_review_history_id, "
        "allocation_set_id, previous_risk_review_id, new_risk_review_id, "
        "previous_governance_score, new_governance_score, previous_outcome, "
        "new_outcome, new_version, recorded_at) VALUES (:id, 'set-1', "
        "'review-1', 'review-2', 0.6, 0.8, 'approved_with_warnings', "
        "'approved', 2, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_risk_reviews_assessments_round_trips_as_jsonb() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    review_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_reviews (risk_review_id, "
                "allocation_set_id, version, parameters_version, "
                "overall_governance_score, assessments, created_at) VALUES "
                "(:id, 'set-1', 1, 'risk-governance-v1', 0.8, "
                '\'{"capital_preservation": "0.7"}\', :now)'
            ),
            {"id": review_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT assessments FROM portfolio.risk_reviews WHERE "
                "risk_review_id = :id"
            ),
            {"id": review_id},
        ).one()
        assert row.assessments == {"capital_preservation": "0.7"}
    engine.dispose()


def test_risk_constraints_accepts_arbitrary_constraint_type_string() -> None:
    """`constraint_type` has no database-level `CHECK` constraint --
    closed-set documentation happens in Python (`scoring.py`
    `KNOWN_RISK_CONSTRAINT_TYPES`), not the schema, mirroring every
    prior milestone's identical convention."""
    engine = create_engine(get_settings().portfolio_database_url)
    constraint_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_constraints (risk_constraint_id, "
                "risk_review_id, constraint_type, target_reference, "
                "limit_value, observed_value, breached, created_at) VALUES "
                "(:id, 'review-1', 'a_future_constraint_type', 'portfolio', "
                "0.5, 0.3, false, :now)"
            ),
            {"id": constraint_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT constraint_type FROM portfolio.risk_constraints "
                "WHERE risk_constraint_id = :id"
            ),
            {"id": constraint_id},
        ).one()
        assert row.constraint_type == "a_future_constraint_type"
    engine.dispose()
