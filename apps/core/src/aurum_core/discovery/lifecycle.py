"""Research-unit promotion lifecycle (Milestone 20 task brief "Promotion
Workflow"): `draft -> backtested -> validated -> shadow -> candidate ->
approved -> archived`, with `rejected` reachable as a terminal branch
from any pre-`approved` stage and `archived` reachable from either
`approved` or `rejected` -- exactly the reading `challenger.lifecycle`'s
own module docstring already established for its own, differently-named
stage list ("`rejected` is a terminal branch *from* `validated`, not a
mandatory waypoint before promotion"), applied here to discovery's own
eight stages. Enforced structurally via `_LEGAL_TRANSITIONS` -- "nothing
may skip stages" -- never merely documented.

Status is never a mutable column: exactly `challenger.champions`/
`challenger.lifecycle`'s own "current state is always the latest event"
pattern, applied to `DiscoveryEventRow` rows of
`kind="lifecycle_status_changed"`.

**Reaching `approved` is human-gated, never autonomous** (task brief:
"Manual promotion shortcuts are not permitted" read together with NG-06
"no autonomous promotion, ever"): `approve_research_unit` is the *only*
function in this package that may record an `"approved"` transition,
and it structurally refuses without both a stored `ADVANCE_RECOMMENDED`
promotion recommendation and a non-empty human `approved_by` identity --
mirrors `challenger.promotion.promote_challenger`'s exact precedent.
"""

from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select

from aurum_core.discovery.db import session_scope
from aurum_core.discovery.models import DiscoveryEventRow
from aurum_core.discovery.vocabulary import ALL_PROMOTION_STATUSES, PromotionStatus

PromotionRecommendation = Literal[
    "ADVANCE_RECOMMENDED", "HOLD_RECOMMENDED", "REJECT_RECOMMENDED"
]
"""`discovery.evidence`'s own evidence-driven synthesis -- recorded here
(not there) so `approve_research_unit` can check it without importing
`discovery.evidence` back (that module legitimately needs to import
this one, to record a recommendation; a cycle would otherwise result)."""

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"backtested", "rejected"}),
    "backtested": frozenset({"validated", "rejected"}),
    "validated": frozenset({"shadow", "rejected"}),
    "shadow": frozenset({"candidate", "rejected"}),
    "candidate": frozenset({"approved", "rejected"}),
    "approved": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal lifecycle transition, or an attempt to approve a
    research unit without a recorded evidence-driven recommendation and
    a human identity, was attempted -- enforced here, not merely
    documented."""


def record_initial_draft(*, unit_id: str, at: datetime) -> None:
    """The one event every research unit's history always starts with --
    mirrors `challenger.lifecycle.record_initial_draft`'s own explicit
    initial `"draft"` event (not an absence-means-draft convention)."""
    existing = _get_status_or_none(unit_id)
    if existing is not None:
        raise LifecycleError(
            f"research unit {unit_id!r} already has a lifecycle history -- "
            "record_initial_draft may only be called once, at creation"
        )
    with session_scope() as db:
        db.add(
            DiscoveryEventRow(
                subject_id=unit_id,
                correlation_id=None,
                kind="lifecycle_status_changed",
                payload={
                    "status": "draft",
                    "reason": "research unit created",
                    "at": at.isoformat(),
                },
                recorded_at=at,
            )
        )


def record_status_change(
    *, unit_id: str, status: PromotionStatus, reason: str, at: datetime
) -> None:
    """Appends a `"lifecycle_status_changed"` event after checking the
    transition against `_LEGAL_TRANSITIONS` -- raises `LifecycleError`
    rather than silently recording an impossible jump. Never used to
    reach `"approved"` -- use `approve_research_unit` for that, the only
    function permitted to record it."""
    if status not in ALL_PROMOTION_STATUSES:
        raise LifecycleError(
            f"status must be one of {sorted(ALL_PROMOTION_STATUSES)}, got {status!r}"
        )
    if status == "approved":
        raise LifecycleError(
            "record_status_change may never record 'approved' -- "
            "use approve_research_unit, which enforces the human-gated evidence check"
        )
    current = get_status(unit_id)
    if status not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal lifecycle transition for research unit {unit_id!r}: "
            f"{current!r} -> {status!r} is not permitted "
            f"(legal next states: {sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
    with session_scope() as db:
        db.add(
            DiscoveryEventRow(
                subject_id=unit_id,
                correlation_id=None,
                kind="lifecycle_status_changed",
                payload={"status": status, "reason": reason, "at": at.isoformat()},
                recorded_at=at,
            )
        )


def _get_status_or_none(unit_id: str) -> PromotionStatus | None:
    with session_scope() as db:
        row = db.execute(
            select(DiscoveryEventRow)
            .where(
                DiscoveryEventRow.subject_id == unit_id,
                DiscoveryEventRow.kind == "lifecycle_status_changed",
            )
            .order_by(DiscoveryEventRow.recorded_at.desc(), DiscoveryEventRow.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        status = str(row.payload["status"])
        if status not in ALL_PROMOTION_STATUSES:
            raise LifecycleError(f"persisted status {status!r} is not a known status")
        return status  # type: ignore[return-value]


def get_status(unit_id: str) -> PromotionStatus:
    """The latest `"lifecycle_status_changed"` event's status. Every
    research unit has one from the moment it is registered
    (`record_initial_draft`)."""
    status = _get_status_or_none(unit_id)
    if status is None:
        raise LookupError(
            f"research unit {unit_id!r} has no lifecycle history -- "
            "record_initial_draft was never called for it"
        )
    return status


def list_status_history(unit_id: str) -> tuple[dict[str, str], ...]:
    """Every lifecycle transition this research unit has ever recorded,
    in order -- "nothing disappears"."""
    with session_scope() as db:
        rows = (
            db.execute(
                select(DiscoveryEventRow)
                .where(
                    DiscoveryEventRow.subject_id == unit_id,
                    DiscoveryEventRow.kind == "lifecycle_status_changed",
                )
                .order_by(
                    DiscoveryEventRow.recorded_at.asc(), DiscoveryEventRow.id.asc()
                )
            )
            .scalars()
            .all()
        )
        return tuple(dict(row.payload) for row in rows)


def record_promotion_recommendation(
    *,
    unit_id: str,
    recommendation: PromotionRecommendation,
    reasons: tuple[str, ...],
    at: datetime,
) -> None:
    """Called by `discovery.evidence.generate_evidence_report` after
    computing an evidence-driven recommendation -- never by ordinary
    callers directly. Mirrors `challenger.promotion.record_promotion_decision`."""
    with session_scope() as db:
        db.add(
            DiscoveryEventRow(
                subject_id=unit_id,
                correlation_id=None,
                kind="promotion_recommendation_issued",
                payload={
                    "recommendation": recommendation,
                    "reasons": list(reasons),
                    "at": at.isoformat(),
                },
                recorded_at=at,
            )
        )


def get_latest_promotion_recommendation(
    unit_id: str,
) -> tuple[PromotionRecommendation, tuple[str, ...]] | None:
    with session_scope() as db:
        row = db.execute(
            select(DiscoveryEventRow)
            .where(
                DiscoveryEventRow.subject_id == unit_id,
                DiscoveryEventRow.kind == "promotion_recommendation_issued",
            )
            .order_by(DiscoveryEventRow.recorded_at.desc(), DiscoveryEventRow.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        return row.payload["recommendation"], tuple(row.payload["reasons"])


def approve_research_unit(
    *, unit_id: str, approved_by: str, approval_note: str, at: datetime | None = None
) -> None:
    """The mechanical act of reaching `"approved"` -- human-gated, never
    autonomous (task brief: "Manual promotion shortcuts are not
    permitted" + NG-06). Refuses unless:

    - the research unit's current lifecycle status is `"candidate"`
      (defense in depth -- an already-`approved`/`rejected`/`archived`
      unit cannot be approved again or after the fact);
    - the latest recorded promotion recommendation is
      `"ADVANCE_RECOMMENDED"` (never re-evaluated here -- this function
      trusts only what is already on record, `docs/15` §7's "generated
      from tracker records only" applied to a recommendation instead of
      a report);
    - `approved_by` and `approval_note` are both non-empty strings.

    Mirrors `challenger.promotion.promote_challenger` exactly.
    """
    if not approved_by.strip():
        raise LifecycleError(
            "approved_by must be a non-empty human identity -- NG-06: "
            "no autonomous promotion, ever"
        )
    if not approval_note.strip():
        raise LifecycleError("approval_note must be a non-empty string")

    current_status = get_status(unit_id)
    if current_status != "candidate":
        raise LifecycleError(
            f"research unit {unit_id!r} is not at 'candidate' "
            f"(current status: {current_status!r}) -- cannot approve"
        )

    latest = get_latest_promotion_recommendation(unit_id)
    if latest is None or latest[0] != "ADVANCE_RECOMMENDED":
        latest_repr = repr(latest[0]) if latest is not None else "None"
        raise LifecycleError(
            f"research unit {unit_id!r} has no recorded ADVANCE_RECOMMENDED "
            f"promotion recommendation (latest: {latest_repr}) -- "
            "approval is impossible without one"
        )

    effective_at = at if at is not None else datetime.now(UTC)
    with session_scope() as db:
        db.add(
            DiscoveryEventRow(
                subject_id=unit_id,
                correlation_id=None,
                kind="lifecycle_status_changed",
                payload={
                    "status": "approved",
                    "reason": f"approved by {approved_by}: {approval_note}",
                    "at": effective_at.isoformat(),
                },
                recorded_at=effective_at,
            )
        )
        db.add(
            DiscoveryEventRow(
                subject_id=unit_id,
                correlation_id=None,
                kind="approval_recorded",
                payload={
                    "approved_by": approved_by,
                    "approval_note": approval_note,
                    "at": effective_at.isoformat(),
                },
                recorded_at=effective_at,
            )
        )


def archive_research_unit(
    *, unit_id: str, reason: str, at: datetime | None = None
) -> None:
    """Moves an `"approved"` or `"rejected"` research unit to
    `"archived"` -- the framework's one terminal disposition."""
    effective_at = at if at is not None else datetime.now(UTC)
    record_status_change(
        unit_id=unit_id, status="archived", reason=reason, at=effective_at
    )
