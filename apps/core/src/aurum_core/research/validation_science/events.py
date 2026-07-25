"""Domain events for `ValidationStudy` (`docs/69` §12, ADR-0053) -- six
kinds named directly by the instruction's own Events section
(`ValidationCreated`, `ValidationCompleted`, `ValidationPassed`,
`ValidationConditionallyPassed`, `ValidationRejected`,
`ValidationExpired`) plus two ADR-added lifecycle-completion events
(`ValidationSuperseded`, `ValidationArchived`) -- mirrors
`risk_governance.events`'/`decision_authorization.events`'s identical
"named, plus ADR-added lifecycle-completion events" shape.
`record_event`/`list_events_for_study` are the low-level append-only
primitives every other function in this subpackage writes/reads
through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research.db import session_scope
from aurum_core.research.validation_science.lifecycle import (
    ALL_VALIDATION_EVENT_KINDS,
    ValidationEventKind,
)
from aurum_core.research.validation_science.models import ValidationEventRow


def record_event(
    *,
    validation_study_id: str,
    kind: ValidationEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_VALIDATION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_VALIDATION_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            ValidationEventRow(
                validation_study_id=validation_study_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_study(validation_study_id: str) -> tuple[ValidationEventRow, ...]:
    """Every event ever recorded for `validation_study_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationEventRow)
                .where(ValidationEventRow.validation_study_id == validation_study_id)
                .order_by(ValidationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationCreated:
    validation_study_id: str
    target_type: str
    target_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationCompleted:
    validation_study_id: str
    overall_validation_score: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationPassed:
    validation_study_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationConditionallyPassed:
    validation_study_id: str
    unmet_condition_count: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationRejected:
    validation_study_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationExpired:
    validation_study_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationSuperseded:
    validation_study_id: str
    superseded_by_validation_study_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationArchived:
    validation_study_id: str
    reason: str
    at: datetime
