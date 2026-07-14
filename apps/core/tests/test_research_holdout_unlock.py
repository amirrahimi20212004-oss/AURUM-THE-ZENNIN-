"""`research.holdout_unlock` tests (Milestone 15 Part G) — the
deterministic, human-authorised holdout-unlock governance record, and
its integration into `research.validation.check_holdout`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from aurum_core.research import (
    HoldoutAlreadyUnlockedError,
    HoldoutUnlockRecord,
    create_experiment,
    get_holdout_unlock,
    record_holdout_unlock,
    record_hypothesis_status,
    register_hypothesis,
)
from aurum_core.research.validation import check_holdout

_AT = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)

_BASE_KWARGS: dict[str, Any] = {
    "strategy_id": "fixture-null-effect",
    "strategy_version": "v1",
    "parameter_set_version": "v1",
    "feature_engine_version": "v1",
    "feature_vector_schema_version": "fv-v1",
    "regime_taxonomy_version": "v1",
    "regime_engine_version": "v1",
    "execution_model_version": "v1",
    "risk_profile_version": "test-v1",
    "application_commit_hash": "deadbeef",
    "random_seed": 1,
    "is_frictionless": False,
}


def _new_family() -> tuple[str, str]:
    hypothesis_id = f"H-HOLDOUT-TEST-{uuid4().hex[:12]}"
    family_id = f"fam-holdout-{uuid4().hex[:8]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        statement="Test.",
        mechanism_reasoning="Test.",
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    return hypothesis_id, family_id


def _unlock(
    *, hypothesis_id: str, family_id: str, dataset_manifest_id: str = "m1"
) -> HoldoutUnlockRecord:
    return record_holdout_unlock(
        family_id=family_id,
        hypothesis_id=hypothesis_id,
        dataset_manifest_id=dataset_manifest_id,
        reviewer_identity="jane.reviewer",
        reason="The family has completed every prior validation stage.",
        scope_note=f"Covers only family {family_id!r}, manifest {dataset_manifest_id!r}.",
        authorized_at=_AT,
    )


def test_record_holdout_unlock_returns_a_populated_record() -> None:
    hypothesis_id, family_id = _new_family()
    record = _unlock(hypothesis_id=hypothesis_id, family_id=family_id)
    assert record.family_id == family_id
    assert record.hypothesis_id == hypothesis_id
    assert record.dataset_manifest_id == "m1"
    assert record.reviewer_identity == "jane.reviewer"
    assert record.authorized_at == _AT
    assert record.unlock_id


@pytest.mark.parametrize(
    "field_name",
    [
        "family_id",
        "hypothesis_id",
        "dataset_manifest_id",
        "reviewer_identity",
        "reason",
        "scope_note",
    ],
)
def test_record_holdout_unlock_rejects_empty_required_fields(field_name: str) -> None:
    hypothesis_id, family_id = _new_family()
    kwargs = {
        "family_id": family_id,
        "hypothesis_id": hypothesis_id,
        "dataset_manifest_id": "m1",
        "reviewer_identity": "jane.reviewer",
        "reason": "A real reason.",
        "scope_note": "A real scope.",
        "authorized_at": _AT,
    }
    kwargs[field_name] = "   "
    with pytest.raises(ValueError, match=field_name):
        record_holdout_unlock(**kwargs)  # type: ignore[arg-type]


def test_record_holdout_unlock_rejects_a_naive_authorized_at() -> None:
    hypothesis_id, family_id = _new_family()
    with pytest.raises(ValueError, match="authorized_at"):
        record_holdout_unlock(
            family_id=family_id,
            hypothesis_id=hypothesis_id,
            dataset_manifest_id="m1",
            reviewer_identity="jane.reviewer",
            reason="A real reason.",
            scope_note="A real scope.",
            authorized_at=datetime(2026, 1, 5, 12, 0),  # naive
        )


def test_get_holdout_unlock_is_none_before_any_unlock() -> None:
    _, family_id = _new_family()
    assert get_holdout_unlock(family_id) is None


def test_get_holdout_unlock_returns_the_recorded_unlock() -> None:
    hypothesis_id, family_id = _new_family()
    _unlock(hypothesis_id=hypothesis_id, family_id=family_id)
    fetched = get_holdout_unlock(family_id)
    assert fetched is not None
    assert fetched.family_id == family_id


def test_a_second_unlock_for_the_same_family_and_manifest_is_rejected() -> None:
    hypothesis_id, family_id = _new_family()
    _unlock(hypothesis_id=hypothesis_id, family_id=family_id, dataset_manifest_id="m1")
    with pytest.raises(HoldoutAlreadyUnlockedError):
        _unlock(
            hypothesis_id=hypothesis_id, family_id=family_id, dataset_manifest_id="m1"
        )


def test_a_second_unlock_with_a_different_manifest_is_still_rejected() -> None:
    """The explicit prohibition this milestone names: a new
    `dataset_manifest_id` is never treated as a permanent substitute for
    the family's one already-consumed holdout unlock."""
    hypothesis_id, family_id = _new_family()
    _unlock(hypothesis_id=hypothesis_id, family_id=family_id, dataset_manifest_id="m1")
    with pytest.raises(HoldoutAlreadyUnlockedError):
        _unlock(
            hypothesis_id=hypothesis_id,
            family_id=family_id,
            dataset_manifest_id="a-totally-different-manifest",
        )
    # The original record is untouched — no re-locking, no erasing history.
    fetched = get_holdout_unlock(family_id)
    assert fetched is not None
    assert fetched.dataset_manifest_id == "m1"


def test_module_exposes_no_update_or_delete_function() -> None:
    """Structural proof of "no re-locking, no erasing history": this
    module has exactly one write function (`record_holdout_unlock`) and
    no function whose name implies mutation of an existing record."""
    import aurum_core.research.holdout_unlock as module

    public_function_names = {
        name
        for name in dir(module)
        if not name.startswith("_") and callable(getattr(module, name))
    }
    mutating_names = {
        name
        for name in public_function_names
        if any(
            keyword in name.lower()
            for keyword in ("update", "delete", "revoke", "relock", "re_lock")
        )
    }
    assert mutating_names == set()


# --- Integration with research.validation.check_holdout ------------------


def test_check_holdout_is_insufficient_evidence_without_a_matching_unlock() -> None:
    hypothesis_id, family_id = _new_family()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="holdout",
        **_BASE_KWARGS,
    )
    result = check_holdout(family_id)
    assert result.verdict == "insufficient_evidence"
    assert "holdout-unlock" in result.reasons[0]


def test_check_holdout_is_insufficient_evidence_when_unlock_manifest_mismatches() -> (
    None
):
    hypothesis_id, family_id = _new_family()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="holdout",
        **_BASE_KWARGS,
    )
    _unlock(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="a-different-manifest-than-the-holdout-run-used",
    )
    result = check_holdout(family_id)
    assert result.verdict == "insufficient_evidence"
    assert "holdout-unlock" in result.reasons[0]
