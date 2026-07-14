"""Holdout-unlock governance (Milestone 15 Part G — the post-Milestone-14
audit found that `docs/15` §5.4's "exactly one holdout unlock per
family" rule (`research.validation.check_holdout`) was enforced only
*after the fact*, at validation time, on data anyone could already write
via `research.experiments.create_experiment`. There was no deterministic,
human-authorised record of *who* decided to spend a family's one holdout
read, *when*, or *why*, and nothing stopping a second unlock attempt
under a different `dataset_manifest_id` from being treated as a fresh
first look.

This module is that missing, append-only authorisation record.
`research.validation.check_holdout` now requires a matching
`HoldoutUnlockRecord` (same `family_id`, same `dataset_manifest_id` as
the recorded holdout experiment) before a family's holdout stage can
ever reach `"proceed"` — an unauthorised holdout experiment can still be
*written* (this module does not gate `create_experiment`; doing so would
be a much larger, higher-blast-radius change to a foundational function
many callers already depend on, and is deliberately out of this
milestone's scope), but it can never validate past `insufficient_evidence`
without this record.

**Exactly one unlock, ever, per family — never per manifest.**
`record_holdout_unlock` raises `HoldoutAlreadyUnlockedError` if a record
already exists for `family_id`, *regardless of the `dataset_manifest_id`
supplied* — a second dataset manifest is never treated as a permanent
substitute for the first (this milestone's own explicit prohibition).
Enforced at the database level (`family_id` is uniquely constrained,
`research.models.HoldoutUnlockRow`), not merely by an application-level
check-then-insert, which would leave a race window.

**No re-locking, no erasing history.** There is no update/delete
function here at all — append-only (docs/02 P-06), matching every other
audit-adjacent record in this platform. An unlock can never be revoked,
edited, or have its history rewritten; the only way to correct a mistake
is the same way every other append-only ledger in this platform handles
one — a new, clearly-superseding record elsewhere, never a mutation
here. (This module does not implement a "supersede" mechanism — none
was asked for, and inventing one would itself weaken the one-unlock-ever
guarantee.)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.research.db import session_scope
from aurum_core.research.models import HoldoutUnlockRow


class HoldoutAlreadyUnlockedError(RuntimeError):
    """Raised by `record_holdout_unlock` when `family_id` already has an
    unlock record — regardless of `dataset_manifest_id`. A family gets
    exactly one holdout unlock, ever."""


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class HoldoutUnlockRecord:
    unlock_id: str
    family_id: str
    hypothesis_id: str
    dataset_manifest_id: str
    reviewer_identity: str
    """A named, accountable human reviewer — never an AI agent, a
    service account, or a blank placeholder (P-08: the AI plane has no
    authority to make this decision; only a human may)."""
    reason: str
    """The reviewer's own, human-authored justification for why this
    family is ready to spend its one holdout read now. Free text, but
    never fabricated or auto-generated — no code path in this platform
    supplies a default."""
    scope_note: str
    """What this specific authorisation covers, and — as importantly —
    what it does not. Bounds the unlock to this one family/manifest
    pairing; it is never read as blanket permission for any other
    family or any other manifest."""
    authorized_at: datetime
    recorded_at: datetime

    def __post_init__(self) -> None:
        _require_nonempty(self.unlock_id, field_name="unlock_id")
        _require_nonempty(self.family_id, field_name="family_id")
        _require_nonempty(self.hypothesis_id, field_name="hypothesis_id")
        _require_nonempty(self.dataset_manifest_id, field_name="dataset_manifest_id")
        _require_nonempty(self.reviewer_identity, field_name="reviewer_identity")
        _require_nonempty(self.reason, field_name="reason")
        _require_nonempty(self.scope_note, field_name="scope_note")
        require_utc(self.authorized_at, field_name="authorized_at")
        require_utc(self.recorded_at, field_name="recorded_at")


def record_holdout_unlock(
    *,
    family_id: str,
    hypothesis_id: str,
    dataset_manifest_id: str,
    reviewer_identity: str,
    reason: str,
    scope_note: str,
    authorized_at: datetime,
) -> HoldoutUnlockRecord:
    """The one write path for this module. Raises `HoldoutAlreadyUnlockedError`
    if `family_id` already has a record — never overwrites, never
    silently no-ops, never treats a new `dataset_manifest_id` as
    grounds to allow a second attempt."""
    require_utc(authorized_at, field_name="authorized_at")
    for value, field_name in (
        (family_id, "family_id"),
        (hypothesis_id, "hypothesis_id"),
        (dataset_manifest_id, "dataset_manifest_id"),
        (reviewer_identity, "reviewer_identity"),
        (reason, "reason"),
        (scope_note, "scope_note"),
    ):
        _require_nonempty(value, field_name=field_name)

    unlock_id = new_id()
    recorded_at = datetime.now(UTC)

    with session_scope() as session:
        existing = session.execute(
            select(HoldoutUnlockRow).where(HoldoutUnlockRow.family_id == family_id)
        ).scalar_one_or_none()
        if existing is not None:
            raise HoldoutAlreadyUnlockedError(
                f"family {family_id!r} was already unlocked (unlock_id="
                f"{existing.unlock_id!r}, dataset_manifest_id="
                f"{existing.dataset_manifest_id!r}) — a family gets exactly one "
                "holdout unlock, ever; a new dataset_manifest_id is never a "
                "substitute for the first"
            )
        row = HoldoutUnlockRow(
            unlock_id=unlock_id,
            family_id=family_id,
            hypothesis_id=hypothesis_id,
            dataset_manifest_id=dataset_manifest_id,
            reviewer_identity=reviewer_identity,
            reason=reason,
            scope_note=scope_note,
            authorized_at=authorized_at,
            recorded_at=recorded_at,
        )
        session.add(row)
        try:
            session.flush()
        except IntegrityError as exc:
            raise HoldoutAlreadyUnlockedError(
                f"family {family_id!r} was already unlocked (race detected at "
                "the database's own unique constraint) — a family gets exactly "
                "one holdout unlock, ever"
            ) from exc

    return HoldoutUnlockRecord(
        unlock_id=unlock_id,
        family_id=family_id,
        hypothesis_id=hypothesis_id,
        dataset_manifest_id=dataset_manifest_id,
        reviewer_identity=reviewer_identity,
        reason=reason,
        scope_note=scope_note,
        authorized_at=authorized_at,
        recorded_at=recorded_at,
    )


def get_holdout_unlock(family_id: str) -> HoldoutUnlockRecord | None:
    """`None` when `family_id` has never been unlocked — the honest,
    default state every family starts in."""
    with session_scope() as session:
        row = session.execute(
            select(HoldoutUnlockRow).where(HoldoutUnlockRow.family_id == family_id)
        ).scalar_one_or_none()
        if row is None:
            return None
        return HoldoutUnlockRecord(
            unlock_id=row.unlock_id,
            family_id=row.family_id,
            hypothesis_id=row.hypothesis_id,
            dataset_manifest_id=row.dataset_manifest_id,
            reviewer_identity=row.reviewer_identity,
            reason=row.reason,
            scope_note=row.scope_note,
            authorized_at=row.authorized_at,
            recorded_at=row.recorded_at,
        )
