"""Records for placing a real order and knowing what happened to it.

P401 ended by finding that execution, not research, is what stops Aurum
acquiring capital: the repository holds 129,000 lines and zero outbound
broker calls. This package is the smallest thing that closes that gap
without pretending to have closed it.

**The distinction this package exists to draw.** `paper.broker` simulates
a *market* - it answers "what would this strategy have earned". Nothing
here does that. This simulates a *venue* - it answers "did the order
arrive, is it working, what is actually filled, and what does the broker
think I hold". Those are different questions and only the second one can
lose money you did not intend to risk.

**`UNKNOWN` is the state this package is really about.** Every simulator
in this repository shares an assumption so basic it is never written down:
that submitting an order and knowing its outcome are the same event. On a
real venue they are separated by a network, and the gap between them has
its own failure modes - a timeout after the exchange accepted, a duplicate
on retry, a fill that arrives while the process is restarting. An order
whose fate is unknown is not "probably fine"; it is a position of unknown
size that only reconciliation can resolve.

**Leaf discipline.** This package imports nothing from `aurum_core`, so an
execution record can be constructed, replayed and audited without a
database, a data feed or a research pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal

Side = Literal["BUY", "SELL"]

OrderState = Literal[
    "CREATED",
    "SUBMITTED",
    "ACKNOWLEDGED",
    "PARTIALLY_FILLED",
    "FILLED",
    "REJECTED",
    "CANCEL_REQUESTED",
    "CANCELLED",
    "UNKNOWN",
]
"""Every state a real venue can leave an order in.

`paper.broker` models two - `PENDING_ENTRY` and `OPEN` - which is correct
for a simulator whose fills are deterministic and instantaneous. The seven
extra states here are not embellishment; each one is a thing a venue
actually does and a simulator never has to.

**`SUBMITTED` and `UNKNOWN` are the two that matter.** `SUBMITTED` means
the request left this process and no response has come back: the order may
be working, rejected, or filled, and acting on any of those guesses is how
a duplicate position is created. `UNKNOWN` means contact was lost after
submission, and it is terminal until reconciliation against the venue -
never resolvable by waiting or by assuming.
"""

TERMINAL: frozenset[OrderState] = frozenset({"FILLED", "REJECTED", "CANCELLED"})
"""States from which nothing further happens.

`UNKNOWN` is deliberately absent. An unknown order is not finished; it is
unresolved, and treating the two alike is the bug this constant exists to
prevent.
"""

RESOLVABLE_ONLY_BY_RECONCILIATION: frozenset[OrderState] = frozenset({"UNKNOWN"})


class ExecutionError(RuntimeError):
    """Raised when an execution record would be made incoherent."""


class IllegalTransitionError(ExecutionError):
    """Raised when an order is moved between states a venue cannot produce.

    A hard failure rather than a warning, because the alternative is a
    local order book that disagrees with the venue and no signal that it
    does.
    """


@dataclass(frozen=True, slots=True)
class OrderIntent:
    """What the system decided to do, before anything was sent anywhere.

    Deliberately carries no venue identifiers, no timestamps of
    transmission and no state. An intent is a decision; whether it reached
    a venue is a separate fact, recorded separately, because conflating
    them is what makes a retry indistinguishable from a second decision.

    `correlation_id` links this back to the pipeline decision that produced
    it, so an execution can always be traced to the reasoning that asked
    for it.
    """

    correlation_id: str
    instrument: str
    side: Side
    quantity: Decimal
    order_type: Literal["MARKET", "LIMIT"]
    limit_price: Decimal | None
    stop_price: Decimal | None
    created_at: datetime
    account: str
    venue: str
    note: str = ""

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ExecutionError("quantity must be positive")
        if self.order_type == "LIMIT" and self.limit_price is None:
            raise ExecutionError("a LIMIT order requires a limit price")
        if self.order_type == "MARKET" and self.limit_price is not None:
            raise ExecutionError(
                "a MARKET order carries no limit price; the price it gets is "
                "the venue's answer, not this system's instruction"
            )
        if self.limit_price is not None and self.limit_price <= 0:
            raise ExecutionError("limit_price must be positive")
        if self.stop_price is not None and self.stop_price <= 0:
            raise ExecutionError("stop_price must be positive")
        if not self.correlation_id.strip():
            raise ExecutionError("correlation_id is required for traceability")
        if self.created_at.tzinfo is None:
            raise ExecutionError("created_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class Fill:
    """One execution report from the venue.

    Partial by default: `quantity` is what this report covers, not the
    order's total. A model that assumes one fill per order is a model that
    has only ever traded against a simulator.
    """

    client_order_id: str
    venue_fill_id: str
    quantity: Decimal
    price: Decimal
    fee: Decimal
    occurred_at: datetime

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ExecutionError("a fill must have positive quantity")
        if self.price <= 0:
            raise ExecutionError("a fill must have a positive price")
        if self.occurred_at.tzinfo is None:
            raise ExecutionError("occurred_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class VenueAck:
    """The venue has the order and is working it."""

    client_order_id: str
    venue_order_id: str
    received_at: datetime


@dataclass(frozen=True, slots=True)
class VenueReject:
    """The venue refused the order, with its own reason text.

    `reason` is the venue's words, not this system's interpretation of
    them. Mapping a broker's rejection text onto a local taxonomy loses
    exactly the detail needed to work out why an order failed.
    """

    client_order_id: str
    reason: str
    received_at: datetime


@dataclass(frozen=True, slots=True)
class VenueTimeout:
    """No response arrived. **This is not a rejection.**

    The most dangerous response a venue can give, because it looks like
    failure and may be success. An order that timed out may be filled, and
    resubmitting it without an idempotency key doubles the position.
    """

    client_order_id: str
    waited_seconds: Decimal
    at: datetime


VenueResponse = VenueAck | VenueReject | VenueTimeout


@dataclass(frozen=True, slots=True)
class ExecutionEvent:
    """One append-only entry in an order's history.

    The evidence requirement from the brief, made concrete: every state
    change is recorded with what caused it, so an order's whole life can be
    replayed from the log without consulting the venue or the code that
    produced it.
    """

    client_order_id: str
    sequence: int
    at: datetime
    from_state: OrderState
    to_state: OrderState
    cause: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class OrderRecord:
    """An order, everything that has happened to it, and what is still open.

    Immutable: a transition produces a new record rather than mutating this
    one, so a caller holding an earlier record cannot be silently
    invalidated and the history is structurally append-only.
    """

    client_order_id: str
    intent: OrderIntent
    state: OrderState
    venue_order_id: str | None = None
    fills: tuple[Fill, ...] = ()
    events: tuple[ExecutionEvent, ...] = ()
    reject_reason: str = ""

    @property
    def filled_quantity(self) -> Decimal:
        return sum((f.quantity for f in self.fills), Decimal(0))

    @property
    def remaining_quantity(self) -> Decimal:
        return self.intent.quantity - self.filled_quantity

    @property
    def average_price(self) -> Decimal | None:
        """Volume-weighted average of the fills, or None if unfilled.

        Exact `Decimal` throughout: this is money, and the platform's
        float boundary is for research statistics only.
        """
        filled = self.filled_quantity
        if filled <= 0:
            return None
        gross = sum((f.price * f.quantity for f in self.fills), Decimal(0))
        return gross / filled

    @property
    def total_fees(self) -> Decimal:
        return sum((f.fee for f in self.fills), Decimal(0))

    @property
    def is_terminal(self) -> bool:
        return self.state in TERMINAL

    @property
    def needs_reconciliation(self) -> bool:
        """True while this order's real state can only be learned from the
        venue. Nothing in this process can clear it."""
        return self.state in RESOLVABLE_ONLY_BY_RECONCILIATION


@dataclass(frozen=True, slots=True)
class VenuePosition:
    """What the venue says is held, as opposed to what this system believes."""

    instrument: str
    quantity: Decimal
    average_price: Decimal | None = None


@dataclass(frozen=True, slots=True)
class Divergence:
    """One instrument where local belief and venue truth disagree."""

    instrument: str
    local_quantity: Decimal
    venue_quantity: Decimal

    @property
    def difference(self) -> Decimal:
        return self.venue_quantity - self.local_quantity


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    """The answer to "does the broker agree with me?"

    **The venue is authoritative and this type does not silently adopt
    it.** A divergence is reported, never auto-corrected: a local book that
    quietly rewrites itself to match the venue destroys the only evidence
    that something went wrong, and the cause of the divergence is usually
    more important than the divergence.
    """

    at: datetime
    divergences: tuple[Divergence, ...] = field(default_factory=tuple)
    unresolved_orders: tuple[str, ...] = field(default_factory=tuple)

    @property
    def agreed(self) -> bool:
        return not self.divergences and not self.unresolved_orders

    @property
    def summary(self) -> str:
        if self.agreed:
            return "local book agrees with the venue"
        parts = []
        if self.divergences:
            parts.append(f"{len(self.divergences)} instrument(s) disagree")
        if self.unresolved_orders:
            parts.append(f"{len(self.unresolved_orders)} order(s) unresolved")
        return "; ".join(parts)
