"""`research.validation_science.lifecycle_ops.expire_validation_study`/
`.archive_validation_study` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.generation import register_validation_study
from aurum_core.research.validation_science.lifecycle import ValidationLifecycleError
from aurum_core.research.validation_science.lifecycle_ops import (
    archive_validation_study,
    expire_validation_study,
)

_NOW = datetime.now(UTC)
D = Decimal
_STRONG_RETURNS = tuple(
    D(v) for v in ["1", "0.8", "1.2", "0.9", "1.1", "1.0", "0.95", "1.05"]
)


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_validated_study() -> str:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("ops-hyp"),
        evidence=ValidationEvidenceInput(
            in_sample_returns=_STRONG_RETURNS,
            out_of_sample_returns=_STRONG_RETURNS,
            walk_forward_start=_NOW - timedelta(days=365),
            walk_forward_end=_NOW,
        ),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.status == "validated"
    return result.study.validation_study_id


def _new_rejected_study() -> str:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("ops-hyp"),
        evidence=ValidationEvidenceInput(
            in_sample_returns=_STRONG_RETURNS,
            out_of_sample_returns=_STRONG_RETURNS,
            look_ahead_safe=False,
        ),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.status == "rejected"
    return result.study.validation_study_id


# --- expire_validation_study -------------------------------------------------


def test_expire_raises_for_blank_reason() -> None:
    study_id = _new_validated_study()
    with pytest.raises(ValueError, match="reason"):
        expire_validation_study(validation_study_id=study_id, at=_NOW, reason="  ")


def test_expire_validated_study_transitions_to_expired() -> None:
    study_id = _new_validated_study()
    result = expire_validation_study(
        validation_study_id=study_id, at=_NOW, reason="evidence window stale"
    )
    assert result.status == "expired"


def test_expire_never_rewrites_outcome() -> None:
    study_id = _new_validated_study()
    result = expire_validation_study(
        validation_study_id=study_id, at=_NOW, reason="stale"
    )
    assert result.outcome == "validated"


def test_expire_rejected_study_raises_lifecycle_error() -> None:
    study_id = _new_rejected_study()
    with pytest.raises(ValidationLifecycleError):
        expire_validation_study(validation_study_id=study_id, at=_NOW, reason="stale")


def test_expire_raises_for_unknown_study() -> None:
    with pytest.raises(LookupError):
        expire_validation_study(
            validation_study_id=f"nonexistent-{uuid4().hex[:12]}",
            at=_NOW,
            reason="stale",
        )


def test_expire_already_expired_study_raises() -> None:
    study_id = _new_validated_study()
    expire_validation_study(validation_study_id=study_id, at=_NOW, reason="stale")
    with pytest.raises(ValidationLifecycleError):
        expire_validation_study(
            validation_study_id=study_id, at=_NOW, reason="stale again"
        )


# --- archive_validation_study -------------------------------------------------


def test_archive_raises_for_blank_reason() -> None:
    study_id = _new_validated_study()
    with pytest.raises(ValueError, match="reason"):
        archive_validation_study(validation_study_id=study_id, at=_NOW, reason="")


def test_archive_validated_study_transitions_to_archived() -> None:
    study_id = _new_validated_study()
    result = archive_validation_study(
        validation_study_id=study_id, at=_NOW, reason="test cleanup"
    )
    assert result.status == "archived"


def test_archive_rejected_study_transitions_to_archived() -> None:
    study_id = _new_rejected_study()
    result = archive_validation_study(
        validation_study_id=study_id, at=_NOW, reason="test cleanup"
    )
    assert result.status == "archived"


def test_archive_expired_study_transitions_to_archived() -> None:
    study_id = _new_validated_study()
    expire_validation_study(validation_study_id=study_id, at=_NOW, reason="stale")
    result = archive_validation_study(
        validation_study_id=study_id, at=_NOW, reason="test cleanup"
    )
    assert result.status == "archived"


def test_archive_already_archived_study_raises() -> None:
    study_id = _new_validated_study()
    archive_validation_study(validation_study_id=study_id, at=_NOW, reason="first")
    with pytest.raises(ValidationLifecycleError):
        archive_validation_study(validation_study_id=study_id, at=_NOW, reason="second")


def test_archive_raises_for_unknown_study() -> None:
    with pytest.raises(LookupError):
        archive_validation_study(
            validation_study_id=f"nonexistent-{uuid4().hex[:12]}",
            at=_NOW,
            reason="cleanup",
        )


def test_archive_never_rewrites_outcome() -> None:
    study_id = _new_rejected_study()
    result = archive_validation_study(
        validation_study_id=study_id, at=_NOW, reason="test cleanup"
    )
    assert result.outcome == "rejected"
