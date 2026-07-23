"""T-SCHEMA: proves the *existing* `aurum_portfolio` role is genuinely
insert-only against the six new risk-governance tables too (docs/02
P-06/P-10). No new role/schema this milestone. Mirrors
`test_portfolio_capital_allocation_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def _engine() -> Engine:
    return create_engine(get_settings().portfolio_database_url)


# --- risk_reviews -------------------------------------------------


def test_role_can_insert_and_select_risk_reviews() -> None:
    engine = _engine()
    review_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_reviews (risk_review_id, "
                "allocation_set_id, version, parameters_version, "
                "overall_governance_score, assessments, created_at) VALUES "
                "(:id, 'set-1', 1, 'risk-governance-v1', 0.8, '{}', :now)"
            ),
            {"id": review_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT parameters_version FROM portfolio.risk_reviews WHERE "
                "risk_review_id = :id"
            ),
            {"id": review_id},
        ).one()
        assert row.parameters_version == "risk-governance-v1"
    engine.dispose()


def test_role_cannot_update_risk_reviews() -> None:
    engine = _engine()
    review_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_reviews (risk_review_id, "
                "allocation_set_id, version, parameters_version, "
                "overall_governance_score, assessments, created_at) VALUES "
                "(:id, 'set-1', 1, 'risk-governance-v1', 0.8, '{}', :now)"
            ),
            {"id": review_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.risk_reviews SET version = 2 WHERE "
                    "risk_review_id = :id"
                ),
                {"id": review_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_risk_reviews() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.risk_reviews"))
        connection.commit()
    engine.dispose()


# --- risk_review_events -------------------------------------------------


def test_role_can_insert_and_select_risk_review_events() -> None:
    engine = _engine()
    review_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_review_events (risk_review_id, "
                "kind, payload, recorded_at) VALUES (:id, 'RiskReviewCreated', "
                "'{}', :now)"
            ),
            {"id": review_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM portfolio.risk_review_events WHERE "
                "risk_review_id = :id"
            ),
            {"id": review_id},
        ).one()
        assert row.kind == "RiskReviewCreated"
    engine.dispose()


def test_role_cannot_update_risk_review_events() -> None:
    engine = _engine()
    review_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_review_events (risk_review_id, "
                "kind, payload, recorded_at) VALUES (:id, 'RiskReviewCreated', "
                "'{}', :now)"
            ),
            {"id": review_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.risk_review_events SET kind = 'x' WHERE "
                    "risk_review_id = :id"
                ),
                {"id": review_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_risk_review_events() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.risk_review_events"))
        connection.commit()
    engine.dispose()


# --- risk_constraints -------------------------------------------------


def test_role_can_insert_and_select_risk_constraints() -> None:
    engine = _engine()
    constraint_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_constraints (risk_constraint_id, "
                "risk_review_id, constraint_type, target_reference, "
                "limit_value, observed_value, breached, created_at) VALUES "
                "(:id, 'review-1', 'max_position_size', 'portfolio', 0.4, 0.3, "
                "false, :now)"
            ),
            {"id": constraint_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT constraint_type FROM portfolio.risk_constraints WHERE "
                "risk_constraint_id = :id"
            ),
            {"id": constraint_id},
        ).one()
        assert row.constraint_type == "max_position_size"
    engine.dispose()


def test_role_cannot_update_risk_constraints() -> None:
    engine = _engine()
    constraint_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_constraints (risk_constraint_id, "
                "risk_review_id, constraint_type, target_reference, "
                "limit_value, observed_value, breached, created_at) VALUES "
                "(:id, 'review-1', 'max_position_size', 'portfolio', 0.4, 0.3, "
                "false, :now)"
            ),
            {"id": constraint_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.risk_constraints SET breached = true "
                    "WHERE risk_constraint_id = :id"
                ),
                {"id": constraint_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_risk_constraints() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.risk_constraints"))
        connection.commit()
    engine.dispose()


# --- risk_violations -------------------------------------------------


def test_role_can_insert_and_select_risk_violations() -> None:
    engine = _engine()
    violation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_violations (risk_violation_id, "
                "risk_review_id, constraint_type, observed_value, threshold, "
                "severity, recommendation, created_at) VALUES (:id, "
                "'review-1', 'max_position_size', 0.5, 0.4, 'medium', "
                "'Reduce it.', :now)"
            ),
            {"id": violation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT severity FROM portfolio.risk_violations WHERE "
                "risk_violation_id = :id"
            ),
            {"id": violation_id},
        ).one()
        assert row.severity == "medium"
    engine.dispose()


def test_role_cannot_update_risk_violations() -> None:
    engine = _engine()
    violation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_violations (risk_violation_id, "
                "risk_review_id, constraint_type, observed_value, threshold, "
                "severity, recommendation, created_at) VALUES (:id, "
                "'review-1', 'max_position_size', 0.5, 0.4, 'medium', "
                "'Reduce it.', :now)"
            ),
            {"id": violation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.risk_violations SET severity = 'critical' "
                    "WHERE risk_violation_id = :id"
                ),
                {"id": violation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_risk_violations() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.risk_violations"))
        connection.commit()
    engine.dispose()


# --- risk_decisions -------------------------------------------------


def test_role_can_insert_and_select_risk_decisions() -> None:
    engine = _engine()
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_decisions (risk_decision_id, "
                "risk_review_id, outcome, reasoning, created_at) VALUES "
                "(:id, :review_id, 'approved', 'Approved.', :now)"
            ),
            {
                "id": decision_id,
                "review_id": f"review-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT outcome FROM portfolio.risk_decisions WHERE "
                "risk_decision_id = :id"
            ),
            {"id": decision_id},
        ).one()
        assert row.outcome == "approved"
    engine.dispose()


def test_role_cannot_update_risk_decisions() -> None:
    engine = _engine()
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_decisions (risk_decision_id, "
                "risk_review_id, outcome, reasoning, created_at) VALUES "
                "(:id, :review_id, 'approved', 'Approved.', :now)"
            ),
            {
                "id": decision_id,
                "review_id": f"review-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.risk_decisions SET outcome = 'rejected' "
                    "WHERE risk_decision_id = :id"
                ),
                {"id": decision_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_risk_decisions() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.risk_decisions"))
        connection.commit()
    engine.dispose()


# --- risk_review_history -------------------------------------------------


def test_role_can_insert_and_select_risk_review_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_review_history "
                "(risk_review_history_id, allocation_set_id, "
                "previous_risk_review_id, new_risk_review_id, "
                "previous_governance_score, new_governance_score, "
                "previous_outcome, new_outcome, new_version, recorded_at) "
                "VALUES (:id, 'set-1', 'review-1', 'review-2', 0.6, 0.8, "
                "'approved_with_warnings', 'approved', 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_version FROM portfolio.risk_review_history WHERE "
                "risk_review_history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_version == 2
    engine.dispose()


def test_role_cannot_update_risk_review_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.risk_review_history "
                "(risk_review_history_id, allocation_set_id, "
                "previous_risk_review_id, new_risk_review_id, "
                "previous_governance_score, new_governance_score, "
                "previous_outcome, new_outcome, new_version, recorded_at) "
                "VALUES (:id, 'set-1', 'review-1', 'review-2', 0.6, 0.8, "
                "'approved_with_warnings', 'approved', 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.risk_review_history SET new_version = 5 "
                    "WHERE risk_review_history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_risk_review_history() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.risk_review_history"))
        connection.commit()
    engine.dispose()
