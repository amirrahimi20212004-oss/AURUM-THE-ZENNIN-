"""Domain events (`docs/47` §3.5) -- `ValidationStarted`,
`ValidationPassed`, `ValidationFailed`, `ValidationRejected`,
`EvidenceGradeAssigned`, `ValidationArchived` are real, importable
dataclasses, not just string labels in a log. `CREATED` is an
additive, disclosed event kind (ADR-0031 Decision) -- none of the six
named events reaches the *first* status (`pending`), so this module
needs one of its own, mirroring `hypothesis_engine`'s/
`relationship_discovery`'s/`research_scheduler`'s own additive
creation-event precedent. `CREATED` gets no named dataclass.
`record_event`/`list_events_for_validation` are the low-level
append-only primitives every other function in this package
writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.validation_evidence_engine.db import session_scope
from aurum_core.validation_evidence_engine.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.validation_evidence_engine.models import ValidationEventRow


def record_event(
    *,
    validation_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            ValidationEventRow(
                validation_id=validation_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_validation(validation_id: str) -> tuple[ValidationEventRow, ...]:
    """Every event ever recorded for `validation_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationEventRow)
                .where(ValidationEventRow.validation_id == validation_id)
                .order_by(ValidationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationStarted:
    validation_id: str
    reviewer: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationPassed:
    validation_id: str
    statistical_score: str
    robustness_score: str
    confidence_score: str
    sample_size: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationFailed:
    validation_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationRejected:
    validation_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceGradeAssigned:
    validation_id: str
    evidence_grade: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationArchived:
    validation_id: str
    reason: str
    at: datetime
