"""Migration `0052` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_portfolio_risk_governance_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_decisions_rejects_duplicate_decision_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decisions (decision_id, allocation_set_id, "
        "risk_review_id, version, parameters_version, overall_decision_score, "
        "assessments, outcome, reasoning, created_at) VALUES (:id, 'set-1', "
        "'review-1', 1, 'decision-authorization-v1', 0.8, '{}', 'approved', "
        "'Approved.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": decision_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": decision_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_decision_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_events (decision_id, kind, payload, "
        "recorded_at) VALUES (:id, 'DecisionCreated', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": decision_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": decision_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_decision_reasons_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    reason_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_reasons (decision_reason_id, "
        "decision_id, reason_type, value, narrative, created_at) VALUES "
        "(:id, 'decision-1', 'risk_governance', 0.7, 'A narrative.', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": reason_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": reason_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_decision_snapshots_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    snapshot_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_snapshots (decision_snapshot_id, "
        "decision_id, summary, supporting_evidence, allocation_summary, "
        "risk_summary, decision_reasoning, publication_status, created_at) "
        "VALUES (:id, :decision_id, 'Summary.', '{}', 'alloc', 'risk', "
        "'reasoning', 'approved', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": snapshot_id,
                "decision_id": f"decision-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": snapshot_id,
                    "decision_id": f"decision-{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_decision_snapshots_rejects_duplicate_decision_id() -> None:
    """`decision_snapshots.decision_id` is `unique=True` -- one snapshot
    per decision (docs/68 §4)."""
    engine = create_engine(get_settings().portfolio_database_url)
    shared_decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_snapshots (decision_snapshot_id, "
        "decision_id, summary, supporting_evidence, allocation_summary, "
        "risk_summary, decision_reasoning, publication_status, created_at) "
        "VALUES (:id, :decision_id, 'Summary.', '{}', 'alloc', 'risk', "
        "'reasoning', 'approved', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"snap-{uuid4().hex[:8]}",
                "decision_id": shared_decision_id,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"snap-{uuid4().hex[:8]}",
                    "decision_id": shared_decision_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_decision_history_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_history (decision_history_id, "
        "allocation_set_id, previous_decision_id, new_decision_id, "
        "previous_score, new_score, previous_outcome, new_outcome, "
        "new_version, recorded_at) VALUES (:id, 'set-1', 'decision-1', "
        "'decision-2', 0.6, 0.8, 'approved_with_conditions', 'approved', 2, "
        ":now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_decision_audits_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    audit_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_audits (decision_audit_id, "
        "decision_id, allocation_set_id, allocation_set_version, "
        "risk_review_id, risk_review_version, opportunity_ranking_count, "
        "recorded_at) VALUES (:id, :decision_id, 'set-1', 1, 'review-1', 1, "
        "4, :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": audit_id,
                "decision_id": f"decision-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": audit_id,
                    "decision_id": f"decision-{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_decision_audits_rejects_duplicate_decision_id() -> None:
    """`decision_audits.decision_id` is `unique=True` -- one audit
    record per decision (docs/68 §4)."""
    engine = create_engine(get_settings().portfolio_database_url)
    shared_decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.decision_audits (decision_audit_id, "
        "decision_id, allocation_set_id, allocation_set_version, "
        "risk_review_id, risk_review_version, opportunity_ranking_count, "
        "recorded_at) VALUES (:id, :decision_id, 'set-1', 1, 'review-1', 1, "
        "4, :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"audit-{uuid4().hex[:8]}",
                "decision_id": shared_decision_id,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"audit-{uuid4().hex[:8]}",
                    "decision_id": shared_decision_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_decisions_assessments_round_trips_as_jsonb() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decisions (decision_id, "
                "allocation_set_id, risk_review_id, version, "
                "parameters_version, overall_decision_score, assessments, "
                "outcome, reasoning, created_at) VALUES (:id, 'set-1', "
                "'review-1', 1, 'decision-authorization-v1', 0.8, "
                "'{\"risk_approval\": \"0.7\"}', 'approved', 'Approved.', :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT assessments FROM portfolio.decisions WHERE " "decision_id = :id"
            ),
            {"id": decision_id},
        ).one()
        assert row.assessments == {"risk_approval": "0.7"}
    engine.dispose()


def test_decision_snapshots_supporting_evidence_round_trips_as_jsonb() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    snapshot_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_snapshots "
                "(decision_snapshot_id, decision_id, summary, "
                "supporting_evidence, allocation_summary, risk_summary, "
                "decision_reasoning, publication_status, created_at) VALUES "
                "(:id, :decision_id, 'Summary.', "
                "'{\"risk_governance\": \"0.7\"}', 'alloc', 'risk', "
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
                "SELECT supporting_evidence FROM portfolio.decision_snapshots "
                "WHERE decision_snapshot_id = :id"
            ),
            {"id": snapshot_id},
        ).one()
        assert row.supporting_evidence == {"risk_governance": "0.7"}
    engine.dispose()


def test_decision_reasons_accepts_arbitrary_reason_type_string() -> None:
    """`reason_type` has no database-level `CHECK` constraint --
    closed-set documentation happens in Python (`reasons.py`
    `KNOWN_DECISION_REASON_TYPES`), not the schema, mirroring every
    prior milestone's identical convention."""
    engine = create_engine(get_settings().portfolio_database_url)
    reason_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decision_reasons (decision_reason_id, "
                "decision_id, reason_type, value, narrative, created_at) "
                "VALUES (:id, 'decision-1', 'a_future_reason_type', 0.5, "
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
        assert row.reason_type == "a_future_reason_type"
    engine.dispose()


def test_decisions_accepts_arbitrary_outcome_string() -> None:
    """`outcome` has no database-level `CHECK` constraint either --
    closed-set documentation happens in Python (`lifecycle.py`
    `ALL_DECISION_OUTCOMES`)."""
    engine = create_engine(get_settings().portfolio_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.decisions (decision_id, "
                "allocation_set_id, risk_review_id, version, "
                "parameters_version, overall_decision_score, assessments, "
                "outcome, reasoning, created_at) VALUES (:id, 'set-1', "
                "'review-1', 1, 'decision-authorization-v1', 0.8, '{}', "
                "'a_future_outcome', 'Reasoning.', :now)"
            ),
            {"id": decision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT outcome FROM portfolio.decisions WHERE decision_id = :id"),
            {"id": decision_id},
        ).one()
        assert row.outcome == "a_future_outcome"
    engine.dispose()
