"""Migration tests for the `intelligence` schema: proves the unique
constraints migration `0007` declares are real, DB-enforced facts (not
just ORM-level `unique=True` hints that could silently not correspond to
an actual index) — same spirit as `test_marketdata_migration.py`.
Requires a real Postgres with migrations applied.

Each test uses a fresh `uuid4()` suffix on the column the constraint
actually covers, so repeated runs against a persistent Postgres (this is
not a throwaway test database) never collide with a previous run's rows
— only the *second insert within the same test* is meant to violate the
constraint.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_feature_definitions_rejects_duplicate_feature_id_and_version() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    feature_id = f"migration-test-feature-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO intelligence.feature_definitions "
        "(id, feature_id, version, name, purpose, description, inputs, "
        "output_type, units, parameters, config_owner, research_status, "
        "epistemic_tier, status, created_at) "
        "VALUES (:id, :feature_id, 'v1', 'n', 'p', 'd', '[]'::jsonb, "
        "'decimal', 'price', '[]'::jsonb, 'intelligence', 'descriptive', "
        "'F', 'active', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {"id": str(uuid4()), "feature_id": feature_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": str(uuid4()),
                    "feature_id": feature_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_feature_vectors_rejects_duplicate_feature_vector_ref() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    feature_vector_ref = f"migration-test-vector-ref-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO intelligence.feature_vectors "
        "(feature_vector_ref, instrument, evaluation_time, vector_schema_version, "
        "content_hash, feature_value_ids, source_candle_ids, dataset_versions, created_at) "
        "VALUES (:ref, 'MIGTEST', :now, 'fv-v1', 'hash', '{}', '{}', 'test', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"ref": feature_vector_ref, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"ref": feature_vector_ref, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_regime_records_rejects_duplicate_classification_ref() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    classification_ref = f"migration-test-classification-ref-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO intelligence.regime_records "
        "(classification_ref, instrument, regime, taxonomy_version, engine_version, "
        "config_version, feature_vector_schema_version, evaluation_time, "
        "feature_vector_ref, condition_trace, scores, previous_regime, dwell_count, "
        "from_regime, created_at) "
        "VALUES (:ref, 'MIGTEST', 'uncertain', 'v1', "
        "'v1', 'v0-unconfigured', 'fv-v1', :now, 'ref', '{reason}', '{}'::jsonb, "
        "NULL, 0, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"ref": classification_ref, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"ref": classification_ref, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()
