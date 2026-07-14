"""Challenger lifecycle (task brief "Experiment Lifecycle"): `draft ->
queued -> running -> {completed, failed} -> completed -> validated ->
{rejected, promotion_candidate} -> promotion_candidate -> {promoted,
rejected} -> {promoted, rejected, failed} -> archived`.

The task brief's own ASCII diagram lists every reachable status in one
downward chain, but `rejected` cannot literally sit *before*
`promotion_candidate` on every path (a rejected challenger does not
also become a promotion candidate afterwards) — read together with the
surrounding "Promotion" section's own binary
`PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE` branch, the honest reading is
that `rejected` is a terminal branch *from* `validated` (and, more
rarely, from `promotion_candidate` itself, if a human declines a
recommended promotion), not a mandatory waypoint before promotion. This
module enforces that reading structurally via `_LEGAL_TRANSITIONS`
— "nothing may skip stages" — rather than merely documenting it.

Status is never a mutable column: exactly `shadow`/`paper`'s own
"current state is always the latest event" pattern, applied to
`ChallengerEventRow` rows of `kind="lifecycle_status_changed"`.
"""

from datetime import datetime
from typing import Literal

from sqlalchemy import select

from aurum_core.challenger.db import session_scope
from aurum_core.challenger.models import ChallengerEventRow
from aurum_core.common.time import require_utc

LifecycleStatus = Literal[
    "draft",
    "queued",
    "running",
    "completed",
    "validated",
    "rejected",
    "promotion_candidate",
    "promoted",
    "failed",
    "archived",
]

Disposition = Literal["accepted", "rejected", "abandoned", "superseded", "failed"]
"""task brief "Audit Trail": the final disposition recorded when a
challenger is archived — distinct from `LifecycleStatus` itself
("archived" is a status every disposition eventually reaches; the
disposition says *why*)."""

_VALID_STATUSES = frozenset(
    {
        "draft",
        "queued",
        "running",
        "completed",
        "validated",
        "rejected",
        "promotion_candidate",
        "promoted",
        "failed",
        "archived",
    }
)

_VALID_DISPOSITIONS = frozenset(
    {"accepted", "rejected", "abandoned", "superseded", "failed"}
)

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"queued"}),
    "queued": frozenset({"running"}),
    "running": frozenset({"completed", "failed"}),
    "completed": frozenset({"validated"}),
    "validated": frozenset({"rejected", "promotion_candidate"}),
    "promotion_candidate": frozenset({"promoted", "rejected"}),
    "rejected": frozenset({"archived"}),
    "promoted": frozenset({"archived"}),
    "failed": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal lifecycle transition was attempted — "nothing may
    skip stages" (task brief), enforced here, not merely documented."""


def record_initial_draft(*, challenger_id: str, at: datetime) -> None:
    """The one event every challenger's history always starts with —
    mirrors `research.hypotheses.register_hypothesis`'s own explicit
    initial `"draft"` event (not an absence-means-draft convention)."""
    require_utc(at, field_name="at")
    with session_scope() as db:
        existing = get_status(challenger_id, _allow_missing=True)
        if existing is not None:
            raise LifecycleError(
                f"challenger {challenger_id!r} already has a lifecycle history — "
                "record_initial_draft may only be called once, at creation"
            )
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="lifecycle_status_changed",
                payload={
                    "status": "draft",
                    "reason": "challenger created",
                    "at": at.isoformat(),
                },
                recorded_at=at,
            )
        )


def record_status_change(
    *, challenger_id: str, status: LifecycleStatus, reason: str, at: datetime
) -> None:
    """Appends a `"lifecycle_status_changed"` event after checking the
    transition against `_LEGAL_TRANSITIONS` — raises `LifecycleError`
    rather than silently recording an impossible jump."""
    if status not in _VALID_STATUSES:
        raise LifecycleError(
            f"status must be one of {sorted(_VALID_STATUSES)}, got {status!r}"
        )
    require_utc(at, field_name="at")
    current = get_status(challenger_id)
    if status not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal lifecycle transition for challenger {challenger_id!r}: "
            f"{current!r} -> {status!r} is not permitted "
            f"(legal next states: {sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
    with session_scope() as db:
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="lifecycle_status_changed",
                payload={"status": status, "reason": reason, "at": at.isoformat()},
                recorded_at=at,
            )
        )


def get_status(challenger_id: str, *, _allow_missing: bool = False) -> LifecycleStatus:
    """The latest `"lifecycle_status_changed"` event's status. Every
    challenger has one from the moment it is created
    (`record_initial_draft`) — `_allow_missing` exists only for
    `record_initial_draft` itself to check "has this challenger ever
    had a status recorded", never for ordinary callers."""
    with session_scope() as db:
        row = db.execute(
            select(ChallengerEventRow)
            .where(
                ChallengerEventRow.subject_id == challenger_id,
                ChallengerEventRow.kind == "lifecycle_status_changed",
            )
            .order_by(
                ChallengerEventRow.recorded_at.desc(), ChallengerEventRow.id.desc()
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            if _allow_missing:
                return None  # type: ignore[return-value]
            raise LookupError(
                f"challenger {challenger_id!r} has no lifecycle history — "
                "record_initial_draft was never called for it"
            )
        status = str(row.payload["status"])
        if status not in _VALID_STATUSES:
            raise LifecycleError(f"persisted status {status!r} is not a known status")
        return status  # type: ignore[return-value]


def list_status_history(challenger_id: str) -> tuple[dict[str, str], ...]:
    """Every lifecycle transition this challenger has ever recorded, in
    order — "nothing disappears" (task brief)."""
    with session_scope() as db:
        rows = (
            db.execute(
                select(ChallengerEventRow)
                .where(
                    ChallengerEventRow.subject_id == challenger_id,
                    ChallengerEventRow.kind == "lifecycle_status_changed",
                )
                .order_by(
                    ChallengerEventRow.recorded_at.asc(), ChallengerEventRow.id.asc()
                )
            )
            .scalars()
            .all()
        )
        return tuple(dict(row.payload) for row in rows)


def archive_challenger(
    *, challenger_id: str, disposition: Disposition, reason: str, at: datetime
) -> None:
    """Moves a terminal-status challenger (`rejected`/`promoted`/`failed`)
    to `archived`, recording *why* via `disposition` (task brief's Audit
    Trail vocabulary: accepted/rejected/abandoned/superseded/failed) —
    `disposition` is independent of the lifecycle status a challenger
    already reached (e.g. a `rejected` challenger may be archived as
    `"rejected"`, `"abandoned"`, or `"superseded"`, but never `"accepted"`
    — that disposition requires the `promoted` status)."""
    if disposition not in _VALID_DISPOSITIONS:
        raise LifecycleError(
            f"disposition must be one of {sorted(_VALID_DISPOSITIONS)}, got {disposition!r}"
        )
    current = get_status(challenger_id)
    if disposition == "accepted" and current != "promoted":
        raise LifecycleError(
            "disposition 'accepted' requires the challenger to already be "
            f"'promoted' (current status: {current!r})"
        )
    record_status_change(
        challenger_id=challenger_id, status="archived", reason=reason, at=at
    )
    with session_scope() as db:
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="disposition_recorded",
                payload={
                    "disposition": disposition,
                    "reason": reason,
                    "at": at.isoformat(),
                },
                recorded_at=at,
            )
        )


def get_disposition(challenger_id: str) -> Disposition | None:
    """The disposition recorded at archive time, or `None` if this
    challenger has not been archived yet."""
    with session_scope() as db:
        row = db.execute(
            select(ChallengerEventRow)
            .where(
                ChallengerEventRow.subject_id == challenger_id,
                ChallengerEventRow.kind == "disposition_recorded",
            )
            .order_by(
                ChallengerEventRow.recorded_at.desc(), ChallengerEventRow.id.desc()
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        return row.payload["disposition"]  # type: ignore[no-any-return]
