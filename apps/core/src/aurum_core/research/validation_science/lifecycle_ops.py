"""`expire_validation_study`/`archive_validation_study` -- the two
lifecycle operations beyond `register_validation_study` itself
(`docs/69` §5.1/§5.5, ADR-0053). Mirrors `decision_authorization
.publish_decision`/`.archive_decision`'s identical two-operation shape:
each is a distinct, separately-invoked act, never decided automatically
inside `register_validation_study`. `expire_validation_study` only ever
advances *status* -- `ValidationStudyRow.outcome`/`.reasoning` are never
touched (`lifecycle` module docstring, ADR-0053 Context: the original
scientific verdict is permanent). `archive_validation_study` is the
universal escape hatch, legal from any non-terminal status.
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.research.validation_science import events, repository
from aurum_core.research.validation_science.lifecycle import (
    assert_legal_validation_transition,
)


def expire_validation_study(
    *, validation_study_id: str, at: datetime, reason: str
) -> repository.ValidationStudy:
    """`docs/69` §5.1. Requires the study to exist and be in status
    `validated` or `conditionally_validated` (`lifecycle
    ._VALIDATION_TRANSITIONS`). Requires a non-blank `reason`. Never
    rewrites `outcome` -- the study remains, historically,
    `validated`/`conditionally_validated`, it is simply no longer
    current."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    study = repository.assemble_validation_study(validation_study_id)
    assert_legal_validation_transition(study.status, "expired")
    events.record_event(
        validation_study_id=validation_study_id,
        kind="ValidationExpired",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_validation_study(validation_study_id)


def archive_validation_study(
    *, validation_study_id: str, at: datetime, reason: str
) -> repository.ValidationStudy:
    """`docs/69` §5.5. Legal from any non-terminal status. Requires a
    non-blank `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    study = repository.assemble_validation_study(validation_study_id)
    assert_legal_validation_transition(study.status, "archived")
    events.record_event(
        validation_study_id=validation_study_id,
        kind="ValidationArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_validation_study(validation_study_id)
