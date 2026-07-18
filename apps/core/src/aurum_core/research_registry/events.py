"""Domain events (`docs/51` §3.4) -- `ExperimentCreated`,
`ExperimentStarted`, `ExperimentCompleted`, `ExperimentReviewed`,
`ExperimentApproved`, `ExperimentRejected`, `ExperimentArchived`,
`ResultRecorded`, `EvidenceAttached` are real, importable dataclasses,
not just string labels in a log. All nine of the instruction's own
named events map directly onto event kinds -- zero additive kinds
needed, the third consecutive milestone with this property (ADR-0035
Consequences item 1). `record_event`/`list_events_for_experiment` are
the low-level append-only primitives every other function in this
package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research_registry.db import session_scope
from aurum_core.research_registry.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.research_registry.models import ExperimentEventRow


def record_event(
    *,
    experiment_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            ExperimentEventRow(
                experiment_id=experiment_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_experiment(experiment_id: str) -> tuple[ExperimentEventRow, ...]:
    """Every event ever recorded for `experiment_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExperimentEventRow)
                .where(ExperimentEventRow.experiment_id == experiment_id)
                .order_by(ExperimentEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentCreated:
    experiment_id: str
    experiment_name: str
    experiment_type: str
    source_module: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentStarted:
    experiment_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentCompleted:
    experiment_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentReviewed:
    experiment_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentApproved:
    experiment_id: str
    approved_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentRejected:
    experiment_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentArchived:
    experiment_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResultRecorded:
    experiment_id: str
    result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceAttached:
    experiment_id: str
    reference_count: int
    at: datetime
