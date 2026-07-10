"""In-process event bus abstraction (docs/03 §3, §5.2).

"The bus is in-process in v1 (Redis pub/sub fan-out to the API for WS
updates only)" (docs/03 §5.2) — this module implements exactly the
in-process half. Redis fan-out is not wired to anything yet (no WS
surface exists — that is a Phase 6 concern), so it is intentionally not
implemented here to avoid a speculative, untested code path.

Synchronous by design: the pipeline is "a synchronous state machine per
candle-close within one process" (docs/00 §6.5), so dispatch is a plain
in-order function call, not a queue or thread pool. This keeps ordering
and determinism trivially provable — a handler runs to completion before
the next one is invoked, and before `publish()` returns.
"""

from collections import defaultdict
from collections.abc import Callable
from typing import TypeVar

_EventT = TypeVar("_EventT")

Handler = Callable[[_EventT], None]


class EventBus:
    """Publishes an event to every handler subscribed to its exact type.

    No wildcard subscriptions, no async dispatch, no retry policy — a
    handler that raises propagates the exception to the caller of
    `publish()` immediately (fail-closed: a broken handler halts the run
    rather than silently swallowing the error, docs/02 P-08).
    """

    def __init__(self) -> None:
        self._handlers: dict[type[object], list[Handler[object]]] = defaultdict(list)

    def subscribe(self, event_type: type[_EventT], handler: Handler[_EventT]) -> None:
        self._handlers[event_type].append(handler)  # type: ignore[arg-type]

    def publish(self, event: object) -> None:
        for handler in self._handlers.get(type(event), []):
            handler(event)
