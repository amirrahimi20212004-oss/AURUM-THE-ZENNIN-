"""Live streaming foundation (Milestone 7 Part D).

**No verified provider in this milestone's research (`docs/28`) has a
publicly documented, credential-free streaming endpoint** — every
candidate (MT5, OANDA, Polygon, TwelveData, Finnhub, DXFeed, Databento)
requires an account/API key this environment does not have, and none of
their websocket endpoints were exercised live. Per this milestone's own
instruction ("never fabricate websocket endpoints"), this module
implements only the **interface and connection manager** — the same
"adapter boundary only, structurally present, fails closed" pattern
`marketdata.adapters.london_strategic_edge` already established for
historical data in Milestone 2. No concrete streaming adapter exists;
`StreamingProviderInterface` is the shape one would satisfy once a
provider is actually activated (B-01).

`StreamConnectionManager` is real, tested, provider-agnostic state-
machine logic — reconnect/backoff scheduling and stale-stream detection
do not require an actual live connection to implement or verify
correctly, so this part is not blocked the way a concrete adapter is.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal, Protocol, runtime_checkable

from aurum_core import audit
from aurum_core.common.time import require_utc

StreamConnectionState = Literal["connecting", "open", "reconnecting", "stale", "closed"]


@dataclass(frozen=True, slots=True, kw_only=True)
class StreamHandle:
    provider_id: str
    stream_id: str
    instruments: tuple[str, ...]
    opened_at: datetime


@runtime_checkable
class StreamingProviderInterface(Protocol):
    """The shape a provider must satisfy to supply live ticks/bars —
    never imported or instantiated by anything in this milestone
    (no concrete implementation exists); it exists so a future,
    credential-verified adapter has one contract to implement against,
    exactly mirroring `HistoricalMarketDataAdapter`'s role for
    historical data."""

    def open_stream(self, *, instruments: Sequence[str]) -> StreamHandle: ...

    def close_stream(self, handle: StreamHandle) -> None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class StreamConnectionManagerState:
    provider_id: str
    state: StreamConnectionState
    last_message_at: datetime | None
    reconnect_attempts: int
    next_reconnect_at: datetime | None

    def __post_init__(self) -> None:
        if self.reconnect_attempts < 0:
            raise ValueError("reconnect_attempts must be >= 0")
        if self.last_message_at is not None:
            require_utc(self.last_message_at, field_name="last_message_at")
        if self.next_reconnect_at is not None:
            require_utc(self.next_reconnect_at, field_name="next_reconnect_at")


_STALE_AFTER = "STALE_NO_MESSAGE_WITHIN_THRESHOLD"
_RECONNECT_SCHEDULED = "RECONNECT_SCHEDULED"


def _backoff_delay(attempt: int, *, base: timedelta, max_delay: timedelta) -> timedelta:
    """Deterministic exponential backoff, capped — `2**attempt * base`,
    never random (no jitter): this project's own convention is seeded/
    deterministic randomness only where randomness is used at all
    (`common.rng.SeededRng`), and a connection-retry schedule needs no
    randomness to be effective."""
    multiplier: int = 2**attempt
    candidate = base * multiplier
    return candidate if candidate < max_delay else max_delay


def evaluate_stream_state(
    *,
    provider_id: str,
    current_state: StreamConnectionState,
    last_message_at: datetime | None,
    now: datetime,
    reconnect_attempts: int,
    stale_after: timedelta,
    backoff_base: timedelta = timedelta(seconds=1),
    backoff_max: timedelta = timedelta(minutes=5),
) -> StreamConnectionManagerState:
    """Pure state evaluation — no socket I/O. If `current_state == "open"`
    but no message has arrived within `stale_after`, transitions to
    `"stale"` (Part E: "stale streams" is a distinct, detectable
    condition from an explicit disconnect)."""
    require_utc(now, field_name="now")
    if current_state == "open":
        if last_message_at is None:
            raise ValueError("an 'open' stream must have a last_message_at")
        require_utc(last_message_at, field_name="last_message_at")
        if now - last_message_at > stale_after:
            return StreamConnectionManagerState(
                provider_id=provider_id,
                state="stale",
                last_message_at=last_message_at,
                reconnect_attempts=reconnect_attempts,
                next_reconnect_at=None,
            )
        return StreamConnectionManagerState(
            provider_id=provider_id,
            state="open",
            last_message_at=last_message_at,
            reconnect_attempts=0,
            next_reconnect_at=None,
        )

    if current_state in ("stale", "reconnecting", "connecting"):
        delay = _backoff_delay(
            reconnect_attempts, base=backoff_base, max_delay=backoff_max
        )
        return StreamConnectionManagerState(
            provider_id=provider_id,
            state="reconnecting",
            last_message_at=last_message_at,
            reconnect_attempts=reconnect_attempts + 1,
            next_reconnect_at=now + delay,
        )

    return StreamConnectionManagerState(
        provider_id=provider_id,
        state="closed",
        last_message_at=last_message_at,
        reconnect_attempts=reconnect_attempts,
        next_reconnect_at=None,
    )


def record_stream_state_transition(
    *,
    previous: StreamConnectionManagerState | None,
    current: StreamConnectionManagerState,
) -> bool:
    """Part E: heartbeat/reconnect/recovery events all enter the audit
    trail — mirrors `providers.health.record_health_transition`'s
    "only on an actual transition" convention."""
    if previous is not None and previous.state == current.state:
        return False
    audit.record_event(
        correlation_id=None,
        event_type="ProviderStreamStateChanged",
        payload={
            "provider_id": current.provider_id,
            "previous_state": previous.state if previous is not None else "unknown",
            "new_state": current.state,
            "reconnect_attempts": current.reconnect_attempts,
            "next_reconnect_at": (
                current.next_reconnect_at.isoformat()
                if current.next_reconnect_at
                else None
            ),
        },
    )
    return True
