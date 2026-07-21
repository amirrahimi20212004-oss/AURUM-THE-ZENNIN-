"""Domain events for `Explanation` (`docs/65` §3.4, ADR-0049) -- all
four kinds are named directly by the instruction's own Events section:
`ExplanationGenerated`, `ExplanationPublished`, `ExplanationSuperseded`,
`ExplanationArchived` -- real, importable dataclasses.
`record_event`/`list_events_for_explanation` are the low-level
append-only primitives every other function in this subpackage
writes/reads through -- reusing `research.db.session_scope` directly
(same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research.db import session_scope
from aurum_core.research.explainability.lifecycle import (
    ALL_EXPLANATION_EVENT_KINDS,
    ExplanationEventKind,
)
from aurum_core.research.explainability.models import ExplanationEventRow


def record_event(
    *,
    explanation_id: str,
    kind: ExplanationEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EXPLANATION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_EXPLANATION_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            ExplanationEventRow(
                explanation_id=explanation_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_explanation(
    explanation_id: str,
) -> tuple[ExplanationEventRow, ...]:
    """Every event ever recorded for `explanation_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExplanationEventRow)
                .where(ExplanationEventRow.explanation_id == explanation_id)
                .order_by(ExplanationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationGenerated:
    explanation_id: str
    target_type: str
    target_id: str
    version: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationPublished:
    explanation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationSuperseded:
    explanation_id: str
    superseded_by_explanation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationArchived:
    explanation_id: str
    reason: str
    at: datetime
