"""Provider health / connection state (Milestone 7 Parts B, E).

`evaluate_heartbeat` is a pure, deterministic function — same
`(last_success_at, now, consecutive_failures)` in, same
`ProviderHealth` out (docs/02 P-01), mirroring `marketdata.integrity`'s
own "pure check, caller persists" convention. `record_health_transition`
is the one place a *real* transition is written to the audit trail
(Part E: "all events must enter the audit trail") — it is deliberately
separate from `evaluate_heartbeat` so the classification logic stays
testable without a database.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Literal

from aurum_core import audit
from aurum_core.common.time import require_utc

ProviderConnectionState = Literal["connected", "degraded", "disconnected", "unknown"]

_NO_HEARTBEAT_YET = "NO_HEARTBEAT_YET"
_STALE_HEARTBEAT = "STALE_HEARTBEAT"
_CONSECUTIVE_FAILURES = "CONSECUTIVE_FAILURES_THRESHOLD"
_HEALTHY = "HEARTBEAT_WITHIN_TOLERANCE"


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderHealth:
    provider_id: str
    state: ProviderConnectionState
    last_success_at: datetime | None
    consecutive_failures: int
    last_latency_ms: Decimal | None
    reason_codes: tuple[str, ...]
    evaluated_at: datetime

    def __post_init__(self) -> None:
        if self.consecutive_failures < 0:
            raise ValueError("consecutive_failures must be >= 0")
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")
        require_utc(self.evaluated_at, field_name="evaluated_at")
        if self.last_success_at is not None:
            require_utc(self.last_success_at, field_name="last_success_at")


def evaluate_heartbeat(
    *,
    provider_id: str,
    last_success_at: datetime | None,
    now: datetime,
    consecutive_failures: int,
    max_staleness: timedelta,
    degraded_after_failures: int = 1,
    unavailable_after_failures: int = 3,
    last_latency_ms: Decimal | None = None,
) -> ProviderHealth:
    """Deterministic health classification from already-observed facts
    (this function performs no I/O and calls no heartbeat itself — the
    caller is responsible for actually pinging the provider and
    supplying the result here, the same "engine decides, caller
    gathers" convention `pipeline.eligibility` established)."""
    require_utc(now, field_name="now")
    if consecutive_failures < 0:
        raise ValueError("consecutive_failures must be >= 0")
    if unavailable_after_failures < degraded_after_failures:
        raise ValueError(
            "unavailable_after_failures must be >= degraded_after_failures"
        )

    if last_success_at is None:
        return ProviderHealth(
            provider_id=provider_id,
            state="unknown",
            last_success_at=None,
            consecutive_failures=consecutive_failures,
            last_latency_ms=last_latency_ms,
            reason_codes=(_NO_HEARTBEAT_YET,),
            evaluated_at=now,
        )

    require_utc(last_success_at, field_name="last_success_at")
    age = now - last_success_at
    if age > max_staleness:
        return ProviderHealth(
            provider_id=provider_id,
            state="disconnected",
            last_success_at=last_success_at,
            consecutive_failures=consecutive_failures,
            last_latency_ms=last_latency_ms,
            reason_codes=(
                f"{_STALE_HEARTBEAT}: last success {age} ago, exceeds {max_staleness}",
            ),
            evaluated_at=now,
        )

    if consecutive_failures >= unavailable_after_failures:
        return ProviderHealth(
            provider_id=provider_id,
            state="disconnected",
            last_success_at=last_success_at,
            consecutive_failures=consecutive_failures,
            last_latency_ms=last_latency_ms,
            reason_codes=(
                f"{_CONSECUTIVE_FAILURES}: {consecutive_failures} >= {unavailable_after_failures}",
            ),
            evaluated_at=now,
        )

    if consecutive_failures >= degraded_after_failures:
        return ProviderHealth(
            provider_id=provider_id,
            state="degraded",
            last_success_at=last_success_at,
            consecutive_failures=consecutive_failures,
            last_latency_ms=last_latency_ms,
            reason_codes=(
                f"{_CONSECUTIVE_FAILURES}: {consecutive_failures} >= {degraded_after_failures}",
            ),
            evaluated_at=now,
        )

    return ProviderHealth(
        provider_id=provider_id,
        state="connected",
        last_success_at=last_success_at,
        consecutive_failures=consecutive_failures,
        last_latency_ms=last_latency_ms,
        reason_codes=(_HEALTHY,),
        evaluated_at=now,
    )


def record_health_transition(
    *, previous: ProviderHealth | None, current: ProviderHealth
) -> bool:
    """Writes `ProviderHealthChanged` to the audit trail iff `state`
    actually changed (or this is the first-ever classification) — never
    on every heartbeat, mirroring `marketdata.integrity.run_integrity_
    checks`'s "only on transition" convention. Returns whether an event
    was recorded."""
    if previous is not None and previous.state == current.state:
        return False
    audit.record_event(
        correlation_id=None,
        event_type="ProviderHealthChanged",
        payload={
            "provider_id": current.provider_id,
            "previous_state": previous.state if previous is not None else "unknown",
            "new_state": current.state,
            "reason_codes": list(current.reason_codes),
            "consecutive_failures": current.consecutive_failures,
            "evaluated_at": current.evaluated_at.isoformat(),
        },
    )
    return True
