"""Domain events (`docs/53` §3.3) -- `AlphaDiscovered`, `AlphaReviewed`,
`AlphaSubmitted`, `AlphaValidated`, `AlphaApproved`, `AlphaRejected`,
`AlphaArchived`, `AssessmentRecorded`, `EvidenceAttached` are real,
importable dataclasses, not just string labels in a log. All nine of
the instruction's own named events map onto event kinds -- zero
additive kinds needed, the fifth consecutive milestone with this
property (ADR-0037 Consequences item 1). `record_event`/
`list_events_for_candidate` are the low-level append-only primitives
every other function in this package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.alpha_discovery.db import session_scope
from aurum_core.alpha_discovery.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.alpha_discovery.models import AlphaCandidateEventRow


def record_event(
    *,
    alpha_candidate_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            AlphaCandidateEventRow(
                alpha_candidate_id=alpha_candidate_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_candidate(
    alpha_candidate_id: str,
) -> tuple[AlphaCandidateEventRow, ...]:
    """Every event ever recorded for `alpha_candidate_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AlphaCandidateEventRow)
                .where(AlphaCandidateEventRow.alpha_candidate_id == alpha_candidate_id)
                .order_by(AlphaCandidateEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaDiscovered:
    alpha_candidate_id: str
    name: str
    signal_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaReviewed:
    alpha_candidate_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaSubmitted:
    alpha_candidate_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaValidated:
    alpha_candidate_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaApproved:
    alpha_candidate_id: str
    approved_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaRejected:
    alpha_candidate_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaArchived:
    alpha_candidate_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AssessmentRecorded:
    alpha_candidate_id: str
    assessment_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceAttached:
    alpha_candidate_id: str
    evidence_id: str
    at: datetime
