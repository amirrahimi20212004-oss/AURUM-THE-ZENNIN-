"""`research_registry.experiments` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.research_registry.experiments import create_experiment

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"rr-exp-test-{uuid4().hex[:12]}"


def test_create_experiment_always_reaches_created_status() -> None:
    experiment = create_experiment(
        experiment_name="test",
        experiment_type="correlation_retest",
        source_module="relationship_discovery",
        created_at=_NOW,
        experiment_id=_id(),
    )
    assert experiment.status == "created"


def test_create_experiment_generates_id_when_not_supplied() -> None:
    experiment = create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    assert experiment.experiment_id


def test_create_experiment_stores_related_fields() -> None:
    experiment = create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="market_universe",
        created_at=_NOW,
        related_hypothesis="hyp-1",
        related_relationship="rel-1",
        related_strategy="strat-1",
        dataset_reference="ds-1",
        parameter_reference="param-1",
        experiment_id=_id(),
        notes="registered via smoke path",
    )
    assert experiment.related_hypothesis == "hyp-1"
    assert experiment.related_relationship == "rel-1"
    assert experiment.related_strategy == "strat-1"
    assert experiment.dataset_reference == "ds-1"
    assert experiment.parameter_reference == "param-1"
    assert experiment.notes == "registered via smoke path"


def test_create_experiment_starts_with_no_started_or_completed_timestamps() -> None:
    experiment = create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="behavioural_finance",
        created_at=_NOW,
        experiment_id=_id(),
    )
    assert experiment.started_at is None
    assert experiment.completed_at is None
    assert experiment.evidence_references == ()


def test_create_experiment_accepts_unknown_source_module() -> None:
    """`source_module` is a deliberately open string -- unknown modules
    are permitted, mirroring `market_universe.relationship_type`'s own
    resolution (ADR-0035 Context)."""
    experiment = create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="a_brand_new_future_module",
        created_at=_NOW,
        experiment_id=_id(),
    )
    assert experiment.source_module == "a_brand_new_future_module"


def test_create_experiment_accepts_unknown_experiment_type() -> None:
    experiment = create_experiment(
        experiment_name="test",
        experiment_type="a_brand_new_experiment_type",
        source_module="hypothesis_engine",
        created_at=_NOW,
        experiment_id=_id(),
    )
    assert experiment.experiment_type == "a_brand_new_experiment_type"
