"""Deterministic clock abstraction (docs/03 §5.1).

A single Clock interface supplies time to all decision logic — strategy,
regime, risk, and pipeline code receive time only from the event context,
never from a static system-clock call (docs/02 P-01, P-03). Direct
wall-clock calls in those modules become lint-banned once import-linter
wiring exists (a later ticket).

RealClock is the live/shadow implementation, injected wherever time is
needed (docs/03 §5.1). SimulatedClock (research — advanced by the
replayer to each historical event's timestamp) is deliberately NOT
implemented here: the roadmap places the event-driven backtester and
replayer at docs/05 Phase 3/4, which do not exist yet, and this ticket's
scope is Clock + the five core event contracts only. The interface
SimulatedClock must satisfy is documented and enforced by
tests/test_clock.py (any object exposing `now() -> datetime` satisfies
`Clock`) without adding placeholder behaviour for it.
"""

from datetime import UTC, datetime
from typing import Protocol, runtime_checkable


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
