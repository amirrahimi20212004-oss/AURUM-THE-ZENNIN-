"""Deterministic clock abstraction (docs/03 §5.1).

A single Clock interface supplies time to all decision logic — strategy,
regime, risk, and pipeline code receive time only from the event context,
never from a static system-clock call (docs/02 P-01, P-03). Direct
wall-clock calls in those modules become lint-banned once import-linter
wiring exists (a later ticket).

RealClock is the live/shadow implementation, injected wherever time is
needed (docs/03 §5.1). SimulatedClock (research — advanced by the
replayer to each historical event's timestamp, docs/03 §5.1) is
implemented below as of Milestone 2: `marketdata`'s historical replayer
(docs/03 §5.2 "CandleClosed | candle builder / replayer") is this
milestone's first real consumer of simulated time, ahead of the
roadmap's docs/05 Phase 3/4 full backtester/research placement — the
Milestone 2 task explicitly folds "Deterministic Replay" into this
milestone's scope (see its title), and the Clock/SimulatedClock split
itself was already fully specified by docs/03 §5.1 in Phase 1, so
implementing it here is completing an already-approved interface, not
inventing new architecture.
"""

from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from aurum_core.common.time import require_utc


@runtime_checkable
class Clock(Protocol):
    """Supplies the current instant. The only time source decision logic
    may use (docs/02 P-01).

    `mode` is the "logged, read-only flag" P-03 permits strategy code to
    observe instead of detecting live-vs-backtest by any other means —
    it is recorded on the reproducibility fingerprint (`clock_mode`,
    docs/04 §9), never branched on to change decision logic.
    """

    @property
    def mode(self) -> str:
        """Either "real" or "simulated"."""
        ...

    def now(self) -> datetime:
        """Return the current instant as a timezone-aware UTC datetime."""
        ...


class RealClock:
    """Wraps the system clock (docs/03 §5.1: live/shadow implementation).

    Contains no trading or scheduling logic — it does exactly one thing:
    return the current UTC instant. Deterministic in *interface* (the
    call contract and aware-UTC output shape never vary) even though its
    wall-clock *output* naturally varies between calls, by definition.
    """

    @property
    def mode(self) -> str:
        return "real"

    def now(self) -> datetime:
        return datetime.now(UTC)


class SimulatedClock:
    """Research/replay implementation (docs/03 §5.1): advanced explicitly
    by the replayer to each historical event's timestamp — never reads
    the system clock.

    `now()` returns whatever instant was last set via `advance_to()`;
    calling `now()` before the first `advance_to()` raises rather than
    returning an arbitrary default (fail-closed, docs/02 P-08) — a
    simulated clock with no set instant is a programming error, not a
    valid "start of time".

    Monotonic by construction: `advance_to()` refuses to move backwards
    (ADR-0007 "Ordering and deterministic replay" — literal wall-clock
    time must never leak in, and simulated time must not un-order
    events either).
    """

    def __init__(self) -> None:
        self._current: datetime | None = None

    @property
    def mode(self) -> str:
        return "simulated"

    def now(self) -> datetime:
        if self._current is None:
            raise RuntimeError(
                "SimulatedClock.now() called before any advance_to() — "
                "a simulated clock has no default instant"
            )
        return self._current

    def advance_to(self, instant: datetime) -> None:
        """Set the clock to `instant` (must be timezone-aware UTC, and
        not earlier than the current instant, if one is set)."""
        require_utc(instant, field_name="instant")
        if self._current is not None and instant < self._current:
            raise ValueError(
                f"SimulatedClock cannot move backwards: current={self._current!r}, "
                f"requested={instant!r}"
            )
        self._current = instant
