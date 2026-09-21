"""The loop: intent in, order out, evidence recorded, position reconciled.

This is the "minimum execution stack" P402 asks for, and minimum is meant
literally. It does seven things and refuses to do an eighth:

1. accept an intent and derive its idempotency key,
2. refuse to re-send an order it already holds,
3. submit through a `VenueAdapter`,
4. record every state change as an append-only event,
5. take fills from the venue rather than assuming them,
6. request cancellation, knowing it races a fill,
7. reconcile its own book against the venue's and *report* the difference.

**What it deliberately does not do.** It does not decide what to trade,
size a position, or judge whether a fill was good. Those belong to
`risk`, `pipeline` and `execution_analysis` respectively, and folding any
of them in here would make the execution path untestable without them.

**The safety property worth stating.** After `submit` returns, the only
states this engine will enter on its own are ones the venue reported.
A timeout moves the order to `UNKNOWN` and stops - no retry, no
assumption, no optimistic fill. Resolving it requires `reconcile`, which
requires the venue. That is slower than guessing and it is the entire
reason this package exists.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from aurum_core.execution.identity import client_order_id as derive_id
from aurum_core.execution.machine import RECONCILIATION_ONLY, advance
from aurum_core.execution.models import (
    Divergence,
    ExecutionError,
    OrderIntent,
    OrderRecord,
    OrderState,
    ReconciliationResult,
    VenueAck,
    VenueQuestion,
    VenueReject,
    VenueTimeout,
)
from aurum_core.execution.venue import VenueAdapter, local_positions


class ExecutionEngine:
    """Holds the local order book and drives orders through their states."""

    def __init__(self, venue: VenueAdapter, *, account: str) -> None:
        self._venue = venue
        self._account = account
        self._orders: dict[str, OrderRecord] = {}

    @property
    def orders(self) -> tuple[OrderRecord, ...]:
        return tuple(self._orders.values())

    def get(self, client_order_id: str) -> OrderRecord | None:
        return self._orders.get(client_order_id)

    @property
    def unresolved(self) -> tuple[OrderRecord, ...]:
        """Orders whose real state only the venue can supply.

        Checked before any new order is sent: trading on top of an unknown
        position is how a small failure becomes a large one."""
        return tuple(r for r in self._orders.values() if r.needs_reconciliation)

    def place(self, intent: OrderIntent) -> OrderRecord:
        """Submit an intent, or return the existing order if already sent.

        The idempotency check happens **before** the network call, so a
        caller retrying after its own timeout does not generate a second
        submission even if the venue would have caught it.
        """
        if intent.account != self._account:
            raise ExecutionError(
                f"intent is for account {intent.account!r}, engine holds "
                f"{self._account!r}"
            )
        order_id = derive_id(intent)
        existing = self._orders.get(order_id)
        if existing is not None:
            # Identical instruction, already sent. Not an error and not a
            # second order - the same order, and the caller gets it back.
            return existing

        record = OrderRecord(client_order_id=order_id, intent=intent, state="CREATED")
        record = advance(
            record,
            to_state="SUBMITTED",
            at=intent.created_at,
            cause="place",
            detail=f"{intent.side} {intent.quantity} {intent.instrument}",
        )
        response = self._venue.submit(order_id, intent)
        record = self._apply_response(record, response, at=intent.created_at)
        self._orders[order_id] = record
        return record

    def _apply_response(
        self, record: OrderRecord, response: object, *, at: datetime
    ) -> OrderRecord:
        if isinstance(response, VenueAck):
            return advance(
                record,
                to_state="ACKNOWLEDGED",
                at=response.received_at,
                cause="venue_ack",
                venue_order_id=response.venue_order_id,
            )
        if isinstance(response, VenueReject):
            return advance(
                record,
                to_state="REJECTED",
                at=response.received_at,
                cause="venue_reject",
                detail=response.reason,
                reject_reason=response.reason,
            )
        if isinstance(response, VenueQuestion):
            # The order does not exist at the venue yet. It is neither
            # working nor refused, and answering is a separate call.
            return advance(
                record,
                to_state="AWAITING_CONFIRMATION",
                at=response.received_at,
                cause="venue_question",
                detail=f"reply_id={response.reply_id}: {response.question}",
            )
        if isinstance(response, VenueTimeout):
            # The order may be live. Stop here and say so.
            return advance(
                record,
                to_state="UNKNOWN",
                at=response.at,
                cause="venue_timeout",
                detail=(
                    f"no response after {response.waited_seconds}s; the order "
                    "may be working at the venue and must not be resubmitted"
                ),
            )
        raise ExecutionError(f"unrecognised venue response: {response!r}")

    def confirm(
        self, client_order_id: str, *, reply_id: str, accept: bool, at: datetime
    ) -> OrderRecord:
        """Answer a venue's question, which is what finally submits the order.

        Declining is a real choice and produces a cancelled order rather
        than a rejected one: nothing was refused by the venue, the order
        was withdrawn before it existed.
        """
        record = self._require(client_order_id)
        if record.state != "AWAITING_CONFIRMATION":
            raise ExecutionError(
                f"{client_order_id} is {record.state}, not awaiting confirmation"
            )
        if not accept:
            return self._store(
                advance(
                    record,
                    to_state="CANCELLED",
                    at=at,
                    cause="confirmation_declined",
                    detail=f"reply_id={reply_id}",
                )
            )
        response = self._venue.confirm(client_order_id, reply_id)
        return self._store(self._apply_response(record, response, at=at))

    def collect_fills(self, client_order_id: str, *, at: datetime) -> OrderRecord:
        """Take whatever the venue reports and move the order accordingly.

        Fills already recorded are skipped by `venue_fill_id`, so polling
        twice is harmless - which matters, because the alternative to
        polling twice is missing a fill.
        """
        record = self._require(client_order_id)
        if record.needs_reconciliation:
            raise ExecutionError(
                f"{client_order_id} is UNKNOWN; reconcile before collecting "
                "fills, or the local book will be built on a guess"
            )
        if record.state == "AWAITING_CONFIRMATION":
            raise ExecutionError(
                f"{client_order_id} is awaiting confirmation; it does not "
                "exist at the venue yet and cannot have filled"
            )
        seen = {f.venue_fill_id for f in record.fills}
        for fill in self._venue.poll_fills(client_order_id):
            if fill.venue_fill_id in seen:
                continue
            filled_after = record.filled_quantity + fill.quantity
            target: OrderState = (
                "FILLED"
                if filled_after == record.intent.quantity
                else "PARTIALLY_FILLED"
            )
            record = advance(
                record,
                to_state=target,
                at=fill.occurred_at,
                cause="venue_fill",
                detail=f"{fill.quantity} @ {fill.price}",
                fill=fill,
            )
        self._orders[client_order_id] = record
        return record

    def request_cancel(self, client_order_id: str, *, at: datetime) -> OrderRecord:
        """Ask the venue to cancel. It may fill anyway; that is not an error."""
        record = self._require(client_order_id)
        if record.is_terminal:
            return record
        record = advance(
            record, to_state="CANCEL_REQUESTED", at=at, cause="cancel_requested"
        )
        response = self._venue.cancel(client_order_id)
        if isinstance(response, VenueAck):
            record = advance(
                record, to_state="CANCELLED", at=at, cause="venue_cancelled"
            )
        elif isinstance(response, VenueTimeout):
            record = advance(
                record,
                to_state="UNKNOWN",
                at=at,
                cause="venue_timeout",
                detail="cancel request unacknowledged",
            )
        self._orders[client_order_id] = record
        return record

    def reconcile(self, *, at: datetime) -> ReconciliationResult:
        """Compare the local book with the venue's and report the difference.

        **Nothing is corrected.** A local book that silently rewrites
        itself to match the venue destroys the evidence that something went
        wrong, and the cause of a divergence matters more than the
        divergence. The caller decides what to do; this says what is true.
        """
        venue_book = {p.instrument: p.quantity for p in self._venue.positions()}
        local_book = local_positions(self._orders.values())

        divergences: list[Divergence] = []
        for instrument in sorted(set(venue_book) | set(local_book)):
            venue_quantity = venue_book.get(instrument, Decimal(0))
            local_quantity = local_book.get(instrument, Decimal(0))
            if venue_quantity != local_quantity:
                divergences.append(
                    Divergence(
                        instrument=instrument,
                        local_quantity=local_quantity,
                        venue_quantity=venue_quantity,
                    )
                )
        return ReconciliationResult(
            at=at,
            divergences=tuple(divergences),
            unresolved_orders=tuple(r.client_order_id for r in self.unresolved),
        )

    def resolve_unknown(
        self, client_order_id: str, *, at: datetime, evidence: str
    ) -> OrderRecord:
        """Move an UNKNOWN order to what the venue says actually happened.

        `evidence` is required and recorded. An order does not leave
        UNKNOWN because someone believes it is fine; it leaves because the
        venue was asked and answered.
        """
        record = self._require(client_order_id)
        if not record.needs_reconciliation:
            raise ExecutionError(f"{client_order_id} is not UNKNOWN")
        if not evidence.strip():
            raise ExecutionError(
                "resolving an UNKNOWN order requires evidence from the venue"
            )
        fills = self._venue.poll_fills(client_order_id)
        if not fills:
            return self._store(
                advance(
                    record,
                    to_state="REJECTED",
                    at=at,
                    cause=RECONCILIATION_ONLY,
                    detail=evidence,
                    reject_reason="venue holds no record of this order",
                )
            )
        # Each fill is applied with the state it actually produces. An
        # earlier draft computed the final state from the TOTAL of all
        # fills and applied it while adding only the first, so an UNKNOWN
        # order that the venue had filled in pieces could not be resolved
        # at all - the one path where being stuck is most expensive.
        for index, fill in enumerate(fills):
            filled_after = record.filled_quantity + fill.quantity
            step: OrderState = (
                "FILLED"
                if filled_after == record.intent.quantity
                else "PARTIALLY_FILLED"
            )
            # Only the first transition leaves UNKNOWN, so only it may
            # carry the reconciliation cause; the rest are ordinary fills.
            record = advance(
                record,
                to_state=step,
                at=at,
                cause=RECONCILIATION_ONLY if index == 0 else "venue_fill",
                detail=evidence if index == 0 else f"{fill.quantity} @ {fill.price}",
                fill=fill,
            )
        return self._store(record)

    def _store(self, record: OrderRecord) -> OrderRecord:
        self._orders[record.client_order_id] = record
        return record

    def _require(self, client_order_id: str) -> OrderRecord:
        record = self._orders.get(client_order_id)
        if record is None:
            raise ExecutionError(f"no such order: {client_order_id}")
        return record
