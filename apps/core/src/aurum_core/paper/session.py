"""`PaperSession` (docs/29 §6; ADR-0014). Immutable, insert-once session
metadata plus a derived, event-sourced lifecycle status — structurally
identical to `shadow.session.ShadowSession` (ADR-0013), extended with
the paper-specific fields docs/29 §6.1 names (starting balance/currency,
content-addressed instrument/cost refs, staleness threshold).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps
from typing import Literal

from aurum_contracts import DecimalValue

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.paper.db import session_scope
from aurum_core.paper.models import PaperEventRow, PaperSessionRow

SessionStatus = Literal["running", "halted", "completed"]

_VALID_STATUSES = frozenset({"running", "halted", "completed"})


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperSession:
    session_id: str
    start_time: datetime
    provider: str
    instrument: str
    strategy_versions: Mapping[str, str]
    feature_engine_version: str
    feature_vector_schema_version: str
    risk_profile_version: str
    system_version: str
    application_commit_hash: str
    fingerprint: str
    predecessor_session_id: str | None
    created_at: datetime
    starting_balance: DecimalValue
    account_currency: str
    instrument_metadata_ref: str
    cost_assumptions_ref: str
    max_staleness_seconds: int

    def __post_init__(self) -> None:
        _require_nonempty(self.session_id, field_name="session_id")
        _require_nonempty(self.provider, field_name="provider")
        _require_nonempty(self.instrument, field_name="instrument")
        _require_nonempty(self.account_currency, field_name="account_currency")
        _require_nonempty(
            self.instrument_metadata_ref, field_name="instrument_metadata_ref"
        )
        _require_nonempty(self.cost_assumptions_ref, field_name="cost_assumptions_ref")
        if len(self.strategy_versions) == 0:
            raise ValueError("strategy_versions must contain at least one entry")
        if self.starting_balance.to_decimal() <= 0:
            raise ValueError("starting_balance must be positive")
        if self.max_staleness_seconds <= 0:
            raise ValueError("max_staleness_seconds must be positive")
        require_utc(self.start_time, field_name="start_time")
        require_utc(self.created_at, field_name="created_at")


def compute_paper_session_fingerprint(
    *,
    provider: str,
    instrument: str,
    strategy_versions: Mapping[str, str],
    feature_engine_version: str,
    feature_vector_schema_version: str,
    risk_profile_version: str,
    system_version: str,
    application_commit_hash: str,
    starting_balance: DecimalValue,
    account_currency: str,
    instrument_metadata_ref: str,
    cost_assumptions_ref: str,
    max_staleness_seconds: int,
    start_time: datetime,
) -> str:
    """A session-scoped reproducibility fingerprint (docs/29 §6.1),
    mirroring `shadow.session.compute_shadow_session_fingerprint` exactly,
    extended with this module's own additional declared inputs."""
    payload = {
        "provider": provider,
        "instrument": instrument,
        "strategy_versions": dict(sorted(strategy_versions.items())),
        "feature_engine_version": feature_engine_version,
        "feature_vector_schema_version": feature_vector_schema_version,
        "risk_profile_version": risk_profile_version,
        "system_version": system_version,
        "application_commit_hash": application_commit_hash,
        "starting_balance": starting_balance.as_decimal_string(),
        "account_currency": account_currency,
        "instrument_metadata_ref": instrument_metadata_ref,
        "cost_assumptions_ref": cost_assumptions_ref,
        "max_staleness_seconds": max_staleness_seconds,
        "start_time": start_time.isoformat(),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def start_paper_session(
    *,
    provider: str,
    instrument: str,
    strategy_versions: Mapping[str, str],
    feature_engine_version: str,
    feature_vector_schema_version: str,
    risk_profile_version: str,
    system_version: str,
    application_commit_hash: str,
    starting_balance: DecimalValue,
    account_currency: str,
    instrument_metadata_ref: str,
    cost_assumptions_ref: str,
    max_staleness_seconds: int,
    start_time: datetime,
    predecessor_session_id: str | None = None,
) -> PaperSession:
    """Creates a new session, `status="running"` implicitly (no status
    row is written yet — absence of any `session_status_changed` event
    means running, `get_session_status` below)."""
    session_id = new_id()
    fingerprint = compute_paper_session_fingerprint(
        provider=provider,
        instrument=instrument,
        strategy_versions=strategy_versions,
        feature_engine_version=feature_engine_version,
        feature_vector_schema_version=feature_vector_schema_version,
        risk_profile_version=risk_profile_version,
        system_version=system_version,
        application_commit_hash=application_commit_hash,
        starting_balance=starting_balance,
        account_currency=account_currency,
        instrument_metadata_ref=instrument_metadata_ref,
        cost_assumptions_ref=cost_assumptions_ref,
        max_staleness_seconds=max_staleness_seconds,
        start_time=start_time,
    )
    session = PaperSession(
        session_id=session_id,
        start_time=start_time,
        provider=provider,
        instrument=instrument,
        strategy_versions=dict(strategy_versions),
        feature_engine_version=feature_engine_version,
        feature_vector_schema_version=feature_vector_schema_version,
        risk_profile_version=risk_profile_version,
        system_version=system_version,
        application_commit_hash=application_commit_hash,
        fingerprint=fingerprint,
        predecessor_session_id=predecessor_session_id,
        created_at=start_time,
        starting_balance=starting_balance,
        account_currency=account_currency,
        instrument_metadata_ref=instrument_metadata_ref,
        cost_assumptions_ref=cost_assumptions_ref,
        max_staleness_seconds=max_staleness_seconds,
    )
    with session_scope() as db:
        db.add(
            PaperSessionRow(
                session_id=session.session_id,
                start_time=session.start_time,
                provider=session.provider,
                instrument=session.instrument,
                strategy_versions=dict(session.strategy_versions),
                feature_engine_version=session.feature_engine_version,
                feature_vector_schema_version=session.feature_vector_schema_version,
                risk_profile_version=session.risk_profile_version,
                system_version=session.system_version,
                application_commit_hash=session.application_commit_hash,
                fingerprint=session.fingerprint,
                predecessor_session_id=session.predecessor_session_id,
                created_at=session.created_at,
                starting_balance_mantissa=session.starting_balance.mantissa,
                starting_balance_scale=session.starting_balance.scale,
                account_currency=session.account_currency,
                instrument_metadata_ref=session.instrument_metadata_ref,
                cost_assumptions_ref=session.cost_assumptions_ref,
                max_staleness_seconds=session.max_staleness_seconds,
            )
        )
    return session


def get_paper_session(session_id: str) -> PaperSession:
    with session_scope() as db:
        row = db.get(PaperSessionRow, session_id)
        if row is None:
            raise LookupError(f"no paper_session {session_id!r}")
        return PaperSession(
            session_id=row.session_id,
            start_time=row.start_time,
            provider=row.provider,
            instrument=row.instrument,
            strategy_versions=dict(row.strategy_versions),
            feature_engine_version=row.feature_engine_version,
            feature_vector_schema_version=row.feature_vector_schema_version,
            risk_profile_version=row.risk_profile_version,
            system_version=row.system_version,
            application_commit_hash=row.application_commit_hash,
            fingerprint=row.fingerprint,
            predecessor_session_id=row.predecessor_session_id,
            created_at=row.created_at,
            starting_balance=DecimalValue(
                mantissa=row.starting_balance_mantissa,
                scale=row.starting_balance_scale,
            ),
            account_currency=row.account_currency,
            instrument_metadata_ref=row.instrument_metadata_ref,
            cost_assumptions_ref=row.cost_assumptions_ref,
            max_staleness_seconds=row.max_staleness_seconds,
        )


def record_session_status_change(
    *, session_id: str, status: SessionStatus, reason: str, at: datetime
) -> None:
    """Appends a `"session_status_changed"` event — the only way a
    session's lifecycle status ever changes (no UPDATE grant exists;
    mirrors `shadow.session.record_session_status_change` exactly)."""
    if status not in _VALID_STATUSES:
        raise ValueError(
            f"status must be one of {sorted(_VALID_STATUSES)}, got {status!r}"
        )
    require_utc(at, field_name="at")
    with session_scope() as db:
        db.add(
            PaperEventRow(
                session_id=session_id,
                correlation_id=None,
                kind="session_status_changed",
                payload={"status": status, "reason": reason, "at": at.isoformat()},
                recorded_at=at,
            )
        )


def get_session_status(session_id: str) -> SessionStatus:
    """The latest `"session_status_changed"` event's status, or
    `"running"` if none exists yet."""
    with session_scope() as db:
        row = (
            db.query(PaperEventRow)
            .filter(
                PaperEventRow.session_id == session_id,
                PaperEventRow.kind == "session_status_changed",
            )
            .order_by(PaperEventRow.recorded_at.desc(), PaperEventRow.id.desc())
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


def halt_paper_session(*, session_id: str, reason: str, at: datetime) -> None:
    record_session_status_change(
        session_id=session_id, status="halted", reason=reason, at=at
    )


def complete_paper_session(*, session_id: str, reason: str, at: datetime) -> None:
    record_session_status_change(
        session_id=session_id, status="completed", reason=reason, at=at
    )


def utc_now() -> datetime:
    """Small helper — `paper` is one of the modules where a direct
    wall-clock read is legitimate (`RealClock` *is* this module's clock
    when run live; session bookkeeping timestamps are not decision
    logic — mirrors `shadow.session.utc_now` exactly)."""
    return datetime.now(UTC)
