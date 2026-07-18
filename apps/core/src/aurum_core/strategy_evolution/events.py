"""Domain events (`docs/52` §3.3) -- `StrategyCreated`,
`StrategyRevised`, `StrategySubmitted`, `StrategyValidated`,
`StrategyPromoted`, `StrategyRejected`, `StrategyArchived`,
`EvaluationRecorded`, `EvidenceAttached` are real, importable
dataclasses, not just string labels in a log. All nine of the
instruction's own named events map onto event kinds -- zero additive
kinds needed, the fourth consecutive milestone with this property
(ADR-0036 Consequences item 1; see `lifecycle.py`/`revisions.py` for
`REVISED`'s dual role). `record_event`/`list_events_for_strategy` are
the low-level append-only primitives every other function in this
package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.strategy_evolution.db import session_scope
from aurum_core.strategy_evolution.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.strategy_evolution.models import StrategyEventRow


def record_event(
    *,
    strategy_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            StrategyEventRow(
                strategy_id=strategy_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_strategy(strategy_id: str) -> tuple[StrategyEventRow, ...]:
    """Every event ever recorded for `strategy_id`, in `id` (insertion)
    order -- the same "append order is the natural, honest order"
    convention every other module's `list_events_for_*` already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(StrategyEventRow)
                .where(StrategyEventRow.strategy_id == strategy_id)
                .order_by(StrategyEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyCreated:
    strategy_id: str
    name: str
    version: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyRevised:
    strategy_id: str
    revision_id: str
    revision_number: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategySubmitted:
    strategy_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyValidated:
    strategy_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyPromoted:
    strategy_id: str
    promoted_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyRejected:
    strategy_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyArchived:
    strategy_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvaluationRecorded:
    strategy_id: str
    evaluation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceAttached:
    strategy_id: str
    reference_count: int
    at: datetime
