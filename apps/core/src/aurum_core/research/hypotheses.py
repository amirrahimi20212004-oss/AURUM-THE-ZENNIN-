"""Hypothesis registration (DOC-15 §4.2-§4.3). "No experiment may touch
data before its hypothesis and metrics are registered" — this module is
the structural gate that makes that true for anything Milestone 3
builds: `snapshots.create_feature_regime_snapshot` and
`snapshots.assert_not_holdout` are the only research-side data accessors
this milestone provides, and neither requires a hypothesis today because
neither runs an experiment — but any future experiment-running code
must resolve a `hypothesis_id` through here first, never invent one.
"""

from datetime import UTC, datetime

from sqlalchemy import select

from aurum_core.research.db import session_scope
from aurum_core.research.models import Hypothesis, HypothesisStatusEvent

VALID_STATUSES = frozenset(
    {
        "draft",
        "registered",
        "in_progress",
        "accepted",
        "rejected",
        "insufficient_evidence",
    }
)


class HypothesisError(ValueError):
    """A hypothesis registration or status transition violated DOC-15
    §4's rules."""


def register_hypothesis(
    *,
    hypothesis_id: str,
    family_id: str,
    statement: str,
    mechanism_reasoning: str,
    source: str,
    registered_by: str,
) -> str:
    """Idempotently register a hypothesis document (DOC-15 §4.2).
    `hypothesis_id` is the natural key — registering the same id twice
    is a no-op read, never a second row (insert-only, P-06); a genuinely
    different hypothesis must use a new id, never overwrite this one.
    Also records the initial `"draft"` status event.
    """
    if not statement.strip():
        raise HypothesisError("statement must be non-empty")
    if not mechanism_reasoning.strip():
        raise HypothesisError(
            "mechanism_reasoning must be non-empty — DOC-15 §4.2 requires a "
            "stated causal mechanism, not just an observed correlation"
        )
    with session_scope() as session:
        existing = session.get(Hypothesis, hypothesis_id)
        if existing is not None:
            return existing.hypothesis_id
        session.add(
            Hypothesis(
                hypothesis_id=hypothesis_id,
                family_id=family_id,
                statement=statement,
                mechanism_reasoning=mechanism_reasoning,
                source=source,
                registered_by=registered_by,
                registered_at=datetime.now(UTC),
            )
        )
        session.add(
            HypothesisStatusEvent(
                hypothesis_id=hypothesis_id,
                status="draft",
                note="Initial registration.",
                occurred_at=datetime.now(UTC),
            )
        )
        session.flush()
        return hypothesis_id


def record_hypothesis_status(*, hypothesis_id: str, status: str, note: str) -> int:
    """Append a status-transition event (DOC-15 §3's lifecycle). Never
    updates the hypothesis row itself — the current status is always
    "the latest event for this id" (P-06)."""
    if status not in VALID_STATUSES:
        raise HypothesisError(
            f"status must be one of {sorted(VALID_STATUSES)}, got {status!r}"
        )
    with session_scope() as session:
        if session.get(Hypothesis, hypothesis_id) is None:
            raise HypothesisError(
                f"cannot record a status for unregistered hypothesis_id {hypothesis_id!r} "
                f"— call register_hypothesis first"
            )
        event = HypothesisStatusEvent(
            hypothesis_id=hypothesis_id,
            status=status,
            note=note,
            occurred_at=datetime.now(UTC),
        )
        session.add(event)
        session.flush()
        return event.id


def get_hypothesis(hypothesis_id: str) -> dict[str, object]:
    with session_scope() as session:
        row = session.get(Hypothesis, hypothesis_id)
        if row is None:
            raise LookupError(f"no hypothesis {hypothesis_id!r}")
        return {
            "hypothesis_id": row.hypothesis_id,
            "family_id": row.family_id,
            "statement": row.statement,
            "mechanism_reasoning": row.mechanism_reasoning,
            "source": row.source,
            "registered_by": row.registered_by,
            "registered_at": row.registered_at,
        }


def latest_status(hypothesis_id: str) -> str | None:
    """The most recent status event for `hypothesis_id`, or `None` if it
    has never been registered."""
    with session_scope() as session:
        row = session.execute(
            select(HypothesisStatusEvent)
            .where(HypothesisStatusEvent.hypothesis_id == hypothesis_id)
            .order_by(
                HypothesisStatusEvent.occurred_at.desc(),
                HypothesisStatusEvent.id.desc(),
            )
            .limit(1)
        ).scalar_one_or_none()
        return row.status if row is not None else None
