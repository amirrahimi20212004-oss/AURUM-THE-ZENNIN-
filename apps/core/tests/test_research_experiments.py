"""`research.experiments` — versioned, immutable experiment records
(task scope item 5; DOC-15 §9.1, §4.3, §5.2). Requires a real Postgres
with migrations applied.
"""

from typing import Any
from uuid import uuid4

import pytest

from aurum_core.research import (
    create_experiment,
    get_experiment,
    list_experiments_for_family,
    register_hypothesis,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION
from aurum_core.research.experiments import next_trial_number

_BASE_KWARGS: dict[str, Any] = {
    "strategy_id": "fixture-null-effect",
    "strategy_version": "v1",
    "parameter_set_version": "v1",
    "dataset_manifest_id": "test-manifest",
    "manifest_regions_read": ("test-manifest",),
    "feature_engine_version": "v1",
    "feature_vector_schema_version": "fv-v1",
    "regime_taxonomy_version": "v1",
    "regime_engine_version": "v1",
    "execution_model_version": EXECUTION_MODEL_VERSION,
    "risk_profile_version": "test-v1",
    "application_commit_hash": "deadbeef",
    "random_seed": 42,
    "is_frictionless": False,
}


def _register_hypothesis() -> str:
    hypothesis_id = f"H-TEST-{uuid4().hex[:12]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=f"fam-{uuid4().hex[:8]}",
        statement="Test statement.",
        mechanism_reasoning="Test mechanism.",
        source="human",
        registered_by="test-suite",
    )
    return hypothesis_id


def test_create_experiment_refuses_unregistered_hypothesis() -> None:
    with pytest.raises(LookupError, match="unregistered"):
        create_experiment(
            hypothesis_id="H-NEVER-REGISTERED-XYZ",
            family_id="fam-x",
            partition="in_sample",
            **_BASE_KWARGS,
        )


def test_create_experiment_refuses_draft_hypothesis() -> None:
    hypothesis_id = f"H-TEST-DRAFT-{uuid4().hex[:12]}"
    family_id = f"fam-{uuid4().hex[:8]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        statement="Test.",
        mechanism_reasoning="Test.",
        source="human",
        registered_by="test-suite",
    )
    # register_hypothesis leaves the hypothesis in "draft" status.
    with pytest.raises(ValueError, match="draft"):
        create_experiment(
            hypothesis_id=hypothesis_id,
            family_id=family_id,
            partition="in_sample",
            **_BASE_KWARGS,
        )


def test_trial_number_increments_within_a_family() -> None:
    from aurum_core.research import record_hypothesis_status

    hypothesis_id = _register_hypothesis()
    family_id = f"fam-{uuid4().hex[:8]}"
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )

    first = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        partition="in_sample",
        **_BASE_KWARGS,
    )
    second = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        partition="in_sample",
        **_BASE_KWARGS,
    )
    third = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        partition="in_sample",
        **_BASE_KWARGS,
    )

    assert (first.trial_number, second.trial_number, third.trial_number) == (1, 2, 3)
    assert next_trial_number(family_id) == 4


def test_list_experiments_for_family_returns_all_trials_in_order() -> None:
    """DOC-15 §5.2: 'All runs are reported — failed variants appear in
    the family's final report.'"""
    from aurum_core.research import record_hypothesis_status

    hypothesis_id = _register_hypothesis()
    family_id = f"fam-{uuid4().hex[:8]}"
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )

    created = [
        create_experiment(
            hypothesis_id=hypothesis_id,
            family_id=family_id,
            partition="in_sample",
            **_BASE_KWARGS,
        )
        for _ in range(3)
    ]
    listed = list_experiments_for_family(family_id)
    assert [e.experiment_id for e in listed] == [e.experiment_id for e in created]
    assert [e.trial_number for e in listed] == [1, 2, 3]


def test_get_experiment_round_trips() -> None:
    from aurum_core.research import record_hypothesis_status

    hypothesis_id = _register_hypothesis()
    family_id = f"fam-{uuid4().hex[:8]}"
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )

    created = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        partition="holdout",
        **_BASE_KWARGS,
    )
    fetched = get_experiment(created.experiment_id)
    assert fetched.experiment_id == created.experiment_id
    assert fetched.partition == "holdout"
    assert fetched.random_seed == 42


def test_create_experiment_rejects_invalid_partition() -> None:
    from aurum_core.research import record_hypothesis_status

    hypothesis_id = _register_hypothesis()
    family_id = f"fam-{uuid4().hex[:8]}"
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    with pytest.raises(ValueError, match="partition"):
        create_experiment(
            hypothesis_id=hypothesis_id, family_id=family_id, partition="not_a_real_partition", **_BASE_KWARGS  # type: ignore[arg-type]
        )
