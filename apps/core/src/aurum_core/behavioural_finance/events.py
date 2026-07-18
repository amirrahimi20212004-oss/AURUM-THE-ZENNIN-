"""Domain events (`docs/49` §3.5) -- `BehaviourObserved`,
`BehaviourReviewed`, `BehaviourAccepted`, `BehaviourRejected`,
`BehaviourArchived` are real, importable dataclasses, not just string
labels in a log. Unlike every prior module in this arc, **no additive
creation event is needed** -- `OBSERVED` is itself the instruction's
own first named event (ADR-0033 Consequences item 1). `EVIDENCE_
ASSOCIATED` remains the one additive, disclosed kind, gets no named
dataclass -- mirrors `hypothesis_engine`'s own precedent.
`record_event`/`list_events_for_observation` are the low-level
append-only primitives every other function in this package
writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.behavioural_finance.db import session_scope
from aurum_core.behavioural_finance.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.behavioural_finance.models import ObservationEventRow


def record_event(
    *,
    observation_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            ObservationEventRow(
                observation_id=observation_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_observation(observation_id: str) -> tuple[ObservationEventRow, ...]:
    """Every event ever recorded for `observation_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ObservationEventRow)
                .where(ObservationEventRow.observation_id == observation_id)
                .order_by(ObservationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class BehaviourObserved:
    observation_id: str
    observation_type: str
    description: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class BehaviourReviewed:
    observation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class BehaviourAccepted:
    observation_id: str
    accepted_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class BehaviourRejected:
    observation_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class BehaviourArchived:
    observation_id: str
    reason: str
    at: datetime
