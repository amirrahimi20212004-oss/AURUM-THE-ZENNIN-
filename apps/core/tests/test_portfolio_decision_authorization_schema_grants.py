"""T-SCHEMA: proves the *existing* `aurum_portfolio` role is genuinely
insert-only against the six new decision-authorization tables too
(docs/02 P-06/P-10). No new role/schema this milestone. Mirrors
`test_portfolio_risk_governance_schema_grants.py`. Requires a real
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


# --- decisions -------------------------------------------------


def test_role_can_insert_and_select_decisions() -> None:
    engine = _engine()
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decisions (decision_id, "
                "allocation_set_id, risk_review_id, version, "
                "parameters_version, overall_decision_score, assessments, "
                "outcome, reasoning, created_at) VALUES (:id, 'set-1', "
                "'review-1', 1, 'decision-authorization-v1', 0.8, '{}', "
                "'approved', 'Approved.', :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT parameters_version FROM portfolio.decisions WHERE "
                "decision_id = :id"
            ),
            {"id": decision_id},
        ).one()
        assert row.parameters_version == "decision-authorization-v1"
    engine.dispose()


def test_role_cannot_update_decisions() -> None:
    engine = _engine()
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decisions (decision_id, "
                "allocation_set_id, risk_review_id, version, "
                "parameters_version, overall_decision_score, assessments, "
                "outcome, reasoning, created_at) VALUES (:id, 'set-1', "
                "'review-1', 1, 'decision-authorization-v1', 0.8, '{}', "
                "'approved', 'Approved.', :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.decisions SET version = 2 WHERE "
                    "decision_id = :id"
                ),
                {"id": decision_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decisions() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.decisions"))
        connection.commit()
    engine.dispose()


# --- decision_events -------------------------------------------------


def test_role_can_insert_and_select_decision_events() -> None:
    engine = _engine()
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_events (decision_id, kind, "
                "payload, recorded_at) VALUES (:id, 'DecisionCreated', '{}', "
                ":now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM portfolio.decision_events WHERE " "decision_id = :id"
            ),
            {"id": decision_id},
        ).one()
        assert row.kind == "DecisionCreated"
    engine.dispose()


def test_role_cannot_update_decision_events() -> None:
    engine = _engine()
    decision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_events (decision_id, kind, "
                "payload, recorded_at) VALUES (:id, 'DecisionCreated', '{}', "
                ":now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.decision_events SET kind = 'x' WHERE "
                    "decision_id = :id"
                ),
                {"id": decision_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_events() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.decision_events"))
        connection.commit()
    engine.dispose()


# --- decision_reasons -------------------------------------------------


def test_role_can_insert_and_select_decision_reasons() -> None:
    engine = _engine()
    reason_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_reasons (decision_reason_id, "
                "decision_id, reason_type, value, narrative, created_at) "
                "VALUES (:id, 'decision-1', 'risk_governance', 0.7, "
                "'A narrative.', :now)"
            ),
            {"id": reason_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT reason_type FROM portfolio.decision_reasons WHERE "
                "decision_reason_id = :id"
            ),
            {"id": reason_id},
        ).one()
        assert row.reason_type == "risk_governance"
    engine.dispose()


def test_role_cannot_update_decision_reasons() -> None:
    engine = _engine()
    reason_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_reasons (decision_reason_id, "
                "decision_id, reason_type, value, narrative, created_at) "
                "VALUES (:id, 'decision-1', 'risk_governance', 0.7, "
                "'A narrative.', :now)"
            ),
            {"id": reason_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.decision_reasons SET value = 0.9 WHERE "
                    "decision_reason_id = :id"
                ),
                {"id": reason_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_reasons() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.decision_reasons"))
        connection.commit()
    engine.dispose()


# --- decision_snapshots -------------------------------------------------


def test_role_can_insert_and_select_decision_snapshots() -> None:
    engine = _engine()
    snapshot_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_snapshots "
                "(decision_snapshot_id, decision_id, summary, "
                "supporting_evidence, allocation_summary, risk_summary, "
                "decision_reasoning, publication_status, created_at) VALUES "
                "(:id, :decision_id, 'Summary.', '{}', 'alloc', 'risk', "
                "'reasoning', 'approved', :now)"
            ),
            {
                "id": snapshot_id,
                "decision_id": f"decision-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT publication_status FROM portfolio.decision_snapshots "
                "WHERE decision_snapshot_id = :id"
            ),
            {"id": snapshot_id},
        ).one()
        assert row.publication_status == "approved"
    engine.dispose()


def test_role_cannot_update_decision_snapshots() -> None:
    engine = _engine()
    snapshot_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_snapshots "
                "(decision_snapshot_id, decision_id, summary, "
                "supporting_evidence, allocation_summary, risk_summary, "
                "decision_reasoning, publication_status, created_at) VALUES "
                "(:id, :decision_id, 'Summary.', '{}', 'alloc', 'risk', "
                "'reasoning', 'approved', :now)"
            ),
            {
                "id": snapshot_id,
                "decision_id": f"decision-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.decision_snapshots SET "
                    "publication_status = 'rejected' WHERE "
                    "decision_snapshot_id = :id"
                ),
                {"id": snapshot_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_snapshots() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.decision_snapshots"))
        connection.commit()
    engine.dispose()


# --- decision_history -------------------------------------------------


def test_role_can_insert_and_select_decision_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_history "
                "(decision_history_id, allocation_set_id, "
                "previous_decision_id, new_decision_id, previous_score, "
                "new_score, previous_outcome, new_outcome, new_version, "
                "recorded_at) VALUES (:id, 'set-1', 'decision-1', "
                "'decision-2', 0.6, 0.8, 'approved_with_conditions', "
                "'approved', 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_version FROM portfolio.decision_history WHERE "
                "decision_history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_version == 2
    engine.dispose()


def test_role_cannot_update_decision_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_history "
                "(decision_history_id, allocation_set_id, "
                "previous_decision_id, new_decision_id, previous_score, "
                "new_score, previous_outcome, new_outcome, new_version, "
                "recorded_at) VALUES (:id, 'set-1', 'decision-1', "
                "'decision-2', 0.6, 0.8, 'approved_with_conditions', "
                "'approved', 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.decision_history SET new_version = 5 "
                    "WHERE decision_history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_history() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.decision_history"))
        connection.commit()
    engine.dispose()


# --- decision_audits -------------------------------------------------


def test_role_can_insert_and_select_decision_audits() -> None:
    engine = _engine()
    audit_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_audits (decision_audit_id, "
                "decision_id, allocation_set_id, allocation_set_version, "
                "risk_review_id, risk_review_version, "
                "opportunity_ranking_count, recorded_at) VALUES (:id, "
                ":decision_id, 'set-1', 1, 'review-1', 1, 4, :now)"
            ),
            {
                "id": audit_id,
                "decision_id": f"decision-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT opportunity_ranking_count FROM portfolio.decision_audits "
                "WHERE decision_audit_id = :id"
            ),
            {"id": audit_id},
        ).one()
        assert row.opportunity_ranking_count == 4
    engine.dispose()


def test_role_cannot_update_decision_audits() -> None:
    engine = _engine()
    audit_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_audits (decision_audit_id, "
                "decision_id, allocation_set_id, allocation_set_version, "
                "risk_review_id, risk_review_version, "
                "opportunity_ranking_count, recorded_at) VALUES (:id, "
                ":decision_id, 'set-1', 1, 'review-1', 1, 4, :now)"
            ),
            {
                "id": audit_id,
                "decision_id": f"decision-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.decision_audits SET "
                    "opportunity_ranking_count = 99 WHERE "
                    "decision_audit_id = :id"
                ),
                {"id": audit_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_decision_audits() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.decision_audits"))
        connection.commit()
    engine.dispose()
