"""`ShadowSession` (`docs/19` §1; ADR-0013 Part B). Immutable, insert-once
session metadata plus a derived, event-sourced lifecycle status —
mirrors `registry.strategy_state_events`'s "current state is always the
latest event, never a mutation" pattern (docs/02 P-06's insert-only
role applies here exactly as everywhere else: `aurum_shadow` has no
UPDATE grant).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps
from typing import Literal

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.shadow.db import session_scope
from aurum_core.shadow.models import ShadowEventRow, ShadowSessionRow

SessionStatus = Literal["running", "halted", "completed"]

_VALID_STATUSES = frozenset({"running", "halted", "completed"})


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class ShadowSession:
    session_id: str
    start_time: datetime
    provider: str
    instrument: str
    strategy_versions: Mapping[str, str]
    feature_engine_version: str
    feature_vector_schema_version: str
    risk_profile_version: str
    validation_gates_version: str
    promotion_logic_version: str
    system_version: str
    application_commit_hash: str
    fingerprint: str
    predecessor_session_id: str | None
    created_at: datetime

    def __post_init__(self) -> None:
        _require_nonempty(self.session_id, field_name="session_id")
        _require_nonempty(self.provider, field_name="provider")
        _require_nonempty(self.instrument, field_name="instrument")
        if len(self.strategy_versions) == 0:
            raise ValueError("strategy_versions must contain at least one entry")
        require_utc(self.start_time, field_name="start_time")
        require_utc(self.created_at, field_name="created_at")


def compute_shadow_session_fingerprint(
    *,
    provider: str,
    instrument: str,
    strategy_versions: Mapping[str, str],
    feature_engine_version: str,
    feature_vector_schema_version: str,
    risk_profile_version: str,
    validation_gates_version: str,
    promotion_logic_version: str,
    system_version: str,
    application_commit_hash: str,
    start_time: datetime,
) -> str:
    """A session-scoped reproducibility fingerprint (`docs/19` §1),
    distinct from `pipeline.fingerprint.ReproducibilityFingerprint`
    (which is per-cycle, not per-session) — binds every version this
    session declares so two sessions with identical inputs are provably
    identical, and any drift is provably detectable."""
    payload = {
        "provider": provider,
        "instrument": instrument,
        "strategy_versions": dict(sorted(strategy_versions.items())),
        "feature_engine_version": feature_engine_version,
        "feature_vector_schema_version": feature_vector_schema_version,
        "risk_profile_version": risk_profile_version,
        "validation_gates_version": validation_gates_version,
        "promotion_logic_version": promotion_logic_version,
        "system_version": system_version,
        "application_commit_hash": application_commit_hash,
        "start_time": start_time.isoformat(),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def start_shadow_session(
    *,
    provider: str,
    instrument: str,
    strategy_versions: Mapping[str, str],
    feature_engine_version: str,
    feature_vector_schema_version: str,
    risk_profile_version: str,
    validation_gates_version: str,
    promotion_logic_version: str,
    system_version: str,
    application_commit_hash: str,
    start_time: datetime,
    predecessor_session_id: str | None = None,
) -> ShadowSession:
    """Creates a new session, `status="running"` implicitly (no status
    row is written yet — absence of any `session_status_changed` event
    means running, §`get_session_status` below)."""
    session_id = new_id()
    fingerprint = compute_shadow_session_fingerprint(
        provider=provider,
        instrument=instrument,
        strategy_versions=strategy_versions,
        feature_engine_version=feature_engine_version,
        feature_vector_schema_version=feature_vector_schema_version,
        risk_profile_version=risk_profile_version,
        validation_gates_version=validation_gates_version,
        promotion_logic_version=promotion_logic_version,
        system_version=system_version,
        application_commit_hash=application_commit_hash,
        start_time=start_time,
    )
    session = ShadowSession(
        session_id=session_id,
        start_time=start_time,
        provider=provider,
        instrument=instrument,
        strategy_versions=dict(strategy_versions),
        feature_engine_version=feature_engine_version,
        feature_vector_schema_version=feature_vector_schema_version,
        risk_profile_version=risk_profile_version,
        validation_gates_version=validation_gates_version,
        promotion_logic_version=promotion_logic_version,
        system_version=system_version,
        application_commit_hash=application_commit_hash,
        fingerprint=fingerprint,
        predecessor_session_id=predecessor_session_id,
        created_at=start_time,
    )
    with session_scope() as db:
        db.add(
            ShadowSessionRow(
                session_id=session.session_id,
                start_time=session.start_time,
                provider=session.provider,
                instrument=session.instrument,
                strategy_versions=dict(session.strategy_versions),
                feature_engine_version=session.feature_engine_version,
                feature_vector_schema_version=session.feature_vector_schema_version,
                risk_profile_version=session.risk_profile_version,
                validation_gates_version=session.validation_gates_version,
                promotion_logic_version=session.promotion_logic_version,
                system_version=session.system_version,
                application_commit_hash=session.application_commit_hash,
                fingerprint=session.fingerprint,
                predecessor_session_id=session.predecessor_session_id,
                created_at=session.created_at,
            )
        )
    return session


def get_shadow_session(session_id: str) -> ShadowSession:
    with session_scope() as db:
        row = db.get(ShadowSessionRow, session_id)
        if row is None:
            raise LookupError(f"no shadow_session {session_id!r}")
        return ShadowSession(
            session_id=row.session_id,
            start_time=row.start_time,
            provider=row.provider,
            instrument=row.instrument,
            strategy_versions=dict(row.strategy_versions),
            feature_engine_version=row.feature_engine_version,
            feature_vector_schema_version=row.feature_vector_schema_version,
            risk_profile_version=row.risk_profile_version,
            validation_gates_version=row.validation_gates_version,
            promotion_logic_version=row.promotion_logic_version,
            system_version=row.system_version,
            application_commit_hash=row.application_commit_hash,
            fingerprint=row.fingerprint,
            predecessor_session_id=row.predecessor_session_id,
            created_at=row.created_at,
        )


def record_session_status_change(
    *, session_id: str, status: SessionStatus, reason: str, at: datetime
) -> None:
    """Appends a `"session_status_changed"` event — the only way a
    session's lifecycle status ever changes (docs/19 §1: no UPDATE
    grant exists; mirrors `registry.record_strategy_state_event`)."""
    if status not in _VALID_STATUSES:
        raise ValueError(
            f"status must be one of {sorted(_VALID_STATUSES)}, got {status!r}"
        )
    require_utc(at, field_name="at")
    with session_scope() as db:
        db.add(
            ShadowEventRow(
                session_id=session_id,
                correlation_id=None,
                kind="session_status_changed",
                payload={"status": status, "reason": reason, "at": at.isoformat()},
                recorded_at=at,
            )
        )


def get_session_status(session_id: str) -> SessionStatus:
    """The latest `"session_status_changed"` event's status, or
    `"running"` if none exists yet (a freshly-started session is
    implicitly running — no event is written just to say so)."""
    with session_scope() as db:
        row = (
            db.query(ShadowEventRow)
            .filter(
                ShadowEventRow.session_id == session_id,
                ShadowEventRow.kind == "session_status_changed",
            )
            .order_by(ShadowEventRow.recorded_at.desc(), ShadowEventRow.id.desc())
            .first()
        )
        if row is None:
            return "running"
        status = str(row.payload["status"])
        if status not in _VALID_STATUSES:
            raise ValueError(
                f"persisted status {status!r} is not a known SessionStatus"
            )
        if status == "halted":
            return "halted"
        if status == "completed":
            return "completed"
        return "running"


def halt_shadow_session(*, session_id: str, reason: str, at: datetime) -> None:
    record_session_status_change(
        session_id=session_id, status="halted", reason=reason, at=at
    )


def complete_shadow_session(*, session_id: str, reason: str, at: datetime) -> None:
    record_session_status_change(
        session_id=session_id, status="completed", reason=reason, at=at
    )


def utc_now() -> datetime:
    """Small helper — `shadow` is the one module where a direct
    wall-clock read is legitimate (docs/03 §5.1: `RealClock` *is* this
    module's clock; session bookkeeping timestamps are not decision
    logic, so P-01's "never a static system-clock call" restriction,
    which targets strategy/regime/risk/pipeline decision code, does not
    apply to session start/stop bookkeeping)."""
    return datetime.now(UTC)
