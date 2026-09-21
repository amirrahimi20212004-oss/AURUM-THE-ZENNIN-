"""The legal life of an order, enforced rather than assumed.

Every transition a venue can cause is listed here and every one it cannot
is absent. `advance` refuses an illegal move by raising, which is
deliberate: the alternative is a local order book that has quietly drifted
from the venue's with nothing to signal that it has.

**Read the table for what is missing.** There is no path out of `FILLED`,
no path from `REJECTED` to anything, and - most importantly - no path out
of `UNKNOWN` except reconciliation. An unknown order cannot be waited out,
retried, or assumed away, and the state machine is where that is made
true rather than merely recommended.
"""

from __future__ import annotations

from datetime import datetime

from aurum_core.execution.models import (
    ExecutionEvent,
    Fill,
    IllegalTransitionError,
    OrderRecord,
    OrderState,
)

LEGAL: dict[OrderState, frozenset[OrderState]] = {
    # Nothing has been sent. It can go out, or be abandoned locally.
    "CREATED": frozenset({"SUBMITTED", "CANCELLED"}),
    # Sent, no response. Every venue outcome is still reachable, including
    # losing contact entirely.
    "SUBMITTED": frozenset(
        {
            "AWAITING_CONFIRMATION",
            "ACKNOWLEDGED",
            "REJECTED",
            "FILLED",
            "PARTIALLY_FILLED",
            "UNKNOWN",
        }
    ),
    # The venue asked a question and the order does not exist yet. It can
    # be confirmed, refused, abandoned, or lost - but it cannot fill,
    # because nothing has been accepted to fill.
    #
    # It can also be asked ANOTHER question: IBKR's documentation says to
    # keep answering "until no further warnings are received deferring the
    # client to the reply endpoint", so a confirmation can be met with a
    # second one. A machine that forbade the self-transition would deadlock
    # on the second warning.
    "AWAITING_CONFIRMATION": frozenset(
        {"AWAITING_CONFIRMATION", "ACKNOWLEDGED", "REJECTED", "CANCELLED", "UNKNOWN"}
    ),
    # The venue has it and is working it.
    "ACKNOWLEDGED": frozenset(
        {"PARTIALLY_FILLED", "FILLED", "CANCEL_REQUESTED", "REJECTED", "UNKNOWN"}
    ),
    # Some quantity done. More can follow, or the rest can be pulled.
    "PARTIALLY_FILLED": frozenset(
        {"PARTIALLY_FILLED", "FILLED", "CANCEL_REQUESTED", "CANCELLED", "UNKNOWN"}
    ),
    # A cancel is in flight and races against a fill. Both outcomes are real.
    "CANCEL_REQUESTED": frozenset(
        {"CANCELLED", "FILLED", "PARTIALLY_FILLED", "UNKNOWN"}
    ),
    # Terminal.
    "FILLED": frozenset(),
    "REJECTED": frozenset(),
    "CANCELLED": frozenset(),
    # Resolvable only by asking the venue what actually happened. Every
    # outcome is reachable FROM here, and none of them without evidence.
    "UNKNOWN": frozenset(
        {
            "AWAITING_CONFIRMATION",
            "ACKNOWLEDGED",
            "PARTIALLY_FILLED",
            "FILLED",
            "REJECTED",
            "CANCELLED",
        }
    ),
}

RECONCILIATION_ONLY = "reconciliation"
"""The only cause permitted to move an order out of `UNKNOWN`."""


def can_advance(current: OrderState, proposed: OrderState) -> bool:
    return proposed in LEGAL[current]


def advance(
    record: OrderRecord,
    *,
    to_state: OrderState,
    at: datetime,
    cause: str,
    detail: str = "",
    fill: Fill | None = None,
    venue_order_id: str | None = None,
    reject_reason: str = "",
) -> OrderRecord:
    """Move an order to a new state, or refuse and say why.

    Returns a new record; the original is untouched, so a caller holding an
    earlier version cannot have it changed underneath them and the event
    history is append-only by construction.
    """
    if at.tzinfo is None:
        raise IllegalTransitionError("transition time must be timezone-aware")
    if not can_advance(record.state, to_state):
        raise IllegalTransitionError(
            f"{record.client_order_id}: {record.state} -> {to_state} is not a "
            f"transition any venue produces. Legal from {record.state}: "
            f"{sorted(LEGAL[record.state]) or 'none (terminal)'}."
        )
    if record.state == "UNKNOWN" and cause != RECONCILIATION_ONLY:
        raise IllegalTransitionError(
            f"{record.client_order_id}: an order in UNKNOWN can only be "
            f"resolved by {RECONCILIATION_ONLY!r}, never by {cause!r}. "
            "Waiting does not establish what the venue did."
        )
    if fill is not None and fill.client_order_id != record.client_order_id:
        raise IllegalTransitionError(
            f"fill {fill.venue_fill_id} belongs to {fill.client_order_id}, "
            f"not {record.client_order_id}"
        )

    fills = (*record.fills, fill) if fill is not None else record.fills
    filled = sum((f.quantity for f in fills), record.intent.quantity * 0)
    if filled > record.intent.quantity:
        raise IllegalTransitionError(
            f"{record.client_order_id}: fills total {filled} against an order "
            f"for {record.intent.quantity}. An overfill is a venue or "
            "accounting fault and must not be recorded as normal."
        )
    if to_state == "FILLED" and filled != record.intent.quantity:
        raise IllegalTransitionError(
            f"{record.client_order_id}: cannot be FILLED with {filled} of "
            f"{record.intent.quantity} done; that is PARTIALLY_FILLED."
        )

    event = ExecutionEvent(
        client_order_id=record.client_order_id,
        sequence=len(record.events),
        at=at,
        from_state=record.state,
        to_state=to_state,
        cause=cause,
        detail=detail,
    )
    return OrderRecord(
        client_order_id=record.client_order_id,
        intent=record.intent,
        state=to_state,
        venue_order_id=venue_order_id or record.venue_order_id,
        fills=fills,
        events=(*record.events, event),
        reject_reason=reject_reason or record.reject_reason,
    )
