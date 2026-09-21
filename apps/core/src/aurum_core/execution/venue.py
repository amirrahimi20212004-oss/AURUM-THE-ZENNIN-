"""The seam a real broker plugs into, and a venue simulator to test it.

`VenueAdapter` is the interface M67's `risk.venue` anticipated and never
got: a narrow, Protocol-typed boundary with the network on one side and
everything auditable on the other. **No real venue is implemented here**,
and that is the same discipline `risk/venue.py` already states - never
invent a broker's actual behaviour.

`RecordingVenue` is not a market simulator. `paper.broker` already
simulates markets; this simulates a venue's *API semantics* - acks,
rejects, partial fills, duplicate submissions, timeouts and a position
book that can disagree with yours. It exists so the execution stack can be
tested against the failure modes that matter without a broker account, and
its default behaviour is the boring one: accept and fill.

**Why a fault-injecting double earns its place.** Every execution bug that
costs money lives in the paths a happy-path simulator never takes. A
double that can only succeed tests nothing except that the code compiles.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol

from aurum_core.execution.models import (
    ExecutionError,
    Fill,
    OrderIntent,
    VenueAck,
    VenuePosition,
    VenueQuestion,
    VenueReject,
    VenueResponse,
    VenueTimeout,
)


class VenueAdapter(Protocol):
    """One venue's API, reduced to what an execution loop actually needs.

    Four methods, because a fifth would be a convenience that hides a
    round trip. `submit` must be **idempotent on `client_order_id`**: a
    venue that cannot promise that forces the caller to guess after a
    timeout, and there is no safe guess.
    """

    def submit(self, client_order_id: str, intent: OrderIntent) -> VenueResponse:
        """Send an order. Idempotent on `client_order_id`."""
        ...

    def poll_fills(self, client_order_id: str) -> tuple[Fill, ...]:
        """Every fill the venue has for this order, not only new ones.

        Returning the full set rather than a delta is deliberate: a delta
        API loses fills across a restart, and a restart is exactly when
        fills are most likely to be missed."""
        ...

    def cancel(self, client_order_id: str) -> VenueResponse:
        """Request cancellation. Races against a fill and may lose."""
        ...

    def confirm(self, client_order_id: str, reply_id: str) -> VenueResponse:
        """Answer a question the venue asked before accepting the order.

        Present because IBKR's Web API requires it: a submission can be
        answered with a question that must be confirmed at a reply
        endpoint before the order exists. Venues without that step
        implement this as a refusal, since they never ask."""
        ...

    def positions(self) -> tuple[VenuePosition, ...]:
        """What the venue believes is held. The authoritative answer."""
        ...


@dataclass
class RecordingVenue:
    """An in-memory venue that can be told to misbehave.

    Every fault is opt-in and off by default, so a test that does not
    mention timeouts gets none. The faults available are the ones observed
    to break real execution systems: a venue that rejects, a venue that
    goes quiet, a venue that fills in pieces, and a venue whose position
    book has drifted from yours.
    """

    reject_reason: str = ""
    """When set, every submission is refused with this text."""

    timeout_after: int | None = None
    """Submission number at which the venue stops responding (1-based)."""

    fill_in_parts: int = 1
    """How many fills to split each order into."""

    fee_per_unit: Decimal = Decimal(0)
    fill_price: Decimal = Decimal(100)
    position_drift: Decimal = Decimal(0)
    """Quantity to add to the venue's own book but not report as a fill -
    simulating a fill this system never learned about."""

    ask_question: str = ""
    """When set, the venue answers every submission with this question
    rather than accepting - the IBKR reply/confirm flow."""

    submissions: int = 0
    accepted: dict[str, OrderIntent] = field(default_factory=dict)
    pending_questions: dict[str, OrderIntent] = field(default_factory=dict)
    _answered: dict[str, int] = field(default_factory=dict)
    _fills: dict[str, list[Fill]] = field(default_factory=dict)
    _cancelled: set[str] = field(default_factory=set)

    def submit(self, client_order_id: str, intent: OrderIntent) -> VenueResponse:
        now = intent.created_at
        # Idempotency first, before any fault injection: a duplicate must
        # be recognised even by a venue that is otherwise failing, which is
        # precisely the case a retry runs into.
        if client_order_id in self.accepted:
            return VenueAck(
                client_order_id=client_order_id,
                venue_order_id=f"v-{client_order_id[-8:]}",
                received_at=now,
            )
        self.submissions += 1
        if self.reject_reason:
            return VenueReject(
                client_order_id=client_order_id,
                reason=self.reject_reason,
                received_at=now,
            )
        if self.ask_question:
            # The order does NOT exist yet - it is held pending an answer.
            self.pending_questions[client_order_id] = intent
            return VenueQuestion(
                client_order_id=client_order_id,
                reply_id=f"r-{client_order_id[-6:]}",
                question=self.ask_question,
                received_at=now,
            )
        if self.timeout_after is not None and self.submissions >= self.timeout_after:
            # The order IS accepted venue-side. That is the whole point:
            # a timeout is not a rejection, and a caller that treats it as
            # one will resubmit into a live order.
            self.accepted[client_order_id] = intent
            self._record_fills(client_order_id, intent)
            return VenueTimeout(
                client_order_id=client_order_id,
                waited_seconds=Decimal(30),
                at=now,
            )
        self.accepted[client_order_id] = intent
        self._record_fills(client_order_id, intent)
        return VenueAck(
            client_order_id=client_order_id,
            venue_order_id=f"v-{client_order_id[-8:]}",
            received_at=now,
        )

    def _record_fills(self, client_order_id: str, intent: OrderIntent) -> None:
        if self.fill_in_parts < 1:
            raise ExecutionError("fill_in_parts must be at least 1")
        parts = self.fill_in_parts
        base = intent.quantity / parts
        fills: list[Fill] = []
        remaining = intent.quantity
        for index in range(parts):
            quantity = base if index < parts - 1 else remaining
            remaining -= quantity
            fills.append(
                Fill(
                    client_order_id=client_order_id,
                    venue_fill_id=f"f-{client_order_id[-6:]}-{index}",
                    quantity=quantity,
                    price=self.fill_price,
                    fee=self.fee_per_unit * quantity,
                    occurred_at=intent.created_at,
                )
            )
        self._fills[client_order_id] = fills

    def poll_fills(self, client_order_id: str) -> tuple[Fill, ...]:
        if client_order_id in self._cancelled:
            return ()
        return tuple(self._fills.get(client_order_id, ()))

    def cancel(self, client_order_id: str) -> VenueResponse:
        intent = self.accepted.get(client_order_id)
        if intent is None:
            return VenueReject(
                client_order_id=client_order_id,
                reason="unknown order",
                received_at=datetime.now(UTC),
            )
        self._cancelled.add(client_order_id)
        self._fills.pop(client_order_id, None)
        return VenueAck(
            client_order_id=client_order_id,
            venue_order_id=f"v-{client_order_id[-8:]}",
            received_at=intent.created_at,
        )

    questions_before_accepting: int = 1
    """How many questions the venue asks before it will accept. IBKR can
    ask more than one, so the double has to be able to as well."""

    def confirm(self, client_order_id: str, reply_id: str) -> VenueResponse:
        asked = self._answered.get(client_order_id, 0) + 1
        self._answered[client_order_id] = asked
        if asked < self.questions_before_accepting:
            intent_pending = self.pending_questions.get(client_order_id)
            if intent_pending is not None:
                return VenueQuestion(
                    client_order_id=client_order_id,
                    reply_id=f"r-{client_order_id[-6:]}-{asked}",
                    question=self.ask_question,
                    received_at=intent_pending.created_at,
                )
        intent = self.pending_questions.pop(client_order_id, None)
        if intent is None:
            return VenueReject(
                client_order_id=client_order_id,
                reason=f"no question outstanding for reply_id {reply_id}",
                received_at=datetime.now(UTC),
            )
        self.accepted[client_order_id] = intent
        self._record_fills(client_order_id, intent)
        return VenueAck(
            client_order_id=client_order_id,
            venue_order_id=f"v-{client_order_id[-8:]}",
            received_at=intent.created_at,
        )

    def forget(self, client_order_id: str) -> None:
        """Drop all trace of an order, as a venue that never received it.

        A fault, not a convenience: it produces the case where a timed-out
        order turns out never to have arrived, which must resolve to
        REJECTED rather than to a filled position. Without it that path
        can only be tested by reaching into private state.
        """
        self.accepted.pop(client_order_id, None)
        self._fills.pop(client_order_id, None)

    def positions(self) -> tuple[VenuePosition, ...]:
        held: dict[str, Decimal] = {}
        for order_id, intent in self.accepted.items():
            if order_id in self._cancelled:
                continue
            signed = sum(
                (f.quantity for f in self._fills.get(order_id, ())), Decimal(0)
            )
            if intent.side == "SELL":
                signed = -signed
            held[intent.instrument] = held.get(intent.instrument, Decimal(0)) + signed
        if self.position_drift and held:
            first = next(iter(held))
            held[first] += self.position_drift
        return tuple(
            VenuePosition(instrument=name, quantity=quantity)
            for name, quantity in sorted(held.items())
            if quantity != 0
        )


def local_positions(records: Iterable[object]) -> dict[str, Decimal]:
    """What this system believes it holds, from its own order records.

    Typed loosely on purpose: this reads only `intent` and `fills`, and
    binding it to `OrderRecord` would make the reconciler untestable
    against any other record shape.
    """
    held: dict[str, Decimal] = {}
    for record in records:
        intent = getattr(record, "intent", None)
        fills = getattr(record, "fills", ())
        if intent is None:
            continue
        quantity = sum((f.quantity for f in fills), Decimal(0))
        if quantity == 0:
            continue
        if intent.side == "SELL":
            quantity = -quantity
        held[intent.instrument] = held.get(intent.instrument, Decimal(0)) + quantity
    return {k: v for k, v in held.items() if v != 0}
