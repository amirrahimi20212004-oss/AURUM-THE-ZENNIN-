"""execution — the smallest system that can place a real order safely.

**Public interface. Import from here, not the submodules.**

P401 measured the gap this package closes: 129,000 lines of research
platform and zero outbound broker calls. P402 asked what the minimum
architecture for real deployment is, and this is the answer that can be
run rather than described.

**What is new here that the repository did not already have:**

* an **order state machine** covering what a venue actually does. The
  existing `paper.broker` models two states because a simulator's fills
  are deterministic; a venue produces nine, and the extra seven are where
  money is lost.
* a **content-addressed `client_order_id`**, so a retry after a timeout is
  recognisably the same order rather than a second one. Nothing in the
  repository had an idempotency key for orders.
* **position reconciliation** against the venue, which reports divergence
  and never silently adopts either side. The only reconciler that existed
  compared candle data.
* a **fault-injecting venue double**, so the paths that matter - rejects,
  timeouts, partial fills, a drifted position book - are testable without
  a broker account.

**What is still missing, and this package does not pretend otherwise:**
a network client to any real venue. `VenueAdapter` is the seam one plugs
into; no implementation of it here speaks to a broker, by the same rule
`risk/venue.py` already states - never invent a venue's actual behaviour.

**Leaf discipline.** This package imports nothing from `aurum_core`, so an
order's whole life can be replayed and audited without a database, a data
feed or a research pipeline.
"""

from aurum_core.execution.engine import ExecutionEngine
from aurum_core.execution.identity import client_order_id
from aurum_core.execution.machine import (
    LEGAL,
    RECONCILIATION_ONLY,
    advance,
    can_advance,
)
from aurum_core.execution.models import (
    TERMINAL,
    Divergence,
    ExecutionError,
    ExecutionEvent,
    Fill,
    IllegalTransitionError,
    OrderIntent,
    OrderRecord,
    OrderState,
    PositionEffect,
    ReconciliationResult,
    Side,
    TimeInForce,
    VenueAck,
    VenuePosition,
    VenueQuestion,
    VenueReject,
    VenueResponse,
    VenueTimeout,
)
from aurum_core.execution.oanda import (
    CLOUDFLARE_HTML,
    HOSTS,
    UNAUTHORIZED,
    UNKNOWN_ENDPOINT,
    Environment,
    HttpResponse,
    OandaVenue,
    RecordedTransport,
    Transport,
    UrllibTransport,
)
from aurum_core.execution.venue import RecordingVenue, VenueAdapter, local_positions

__all__ = [
    "CLOUDFLARE_HTML",
    "HOSTS",
    "LEGAL",
    "RECONCILIATION_ONLY",
    "TERMINAL",
    "UNAUTHORIZED",
    "UNKNOWN_ENDPOINT",
    "Divergence",
    "Environment",
    "ExecutionEngine",
    "ExecutionError",
    "ExecutionEvent",
    "Fill",
    "HttpResponse",
    "IllegalTransitionError",
    "OandaVenue",
    "OrderIntent",
    "OrderRecord",
    "OrderState",
    "PositionEffect",
    "ReconciliationResult",
    "RecordedTransport",
    "RecordingVenue",
    "Side",
    "TimeInForce",
    "Transport",
    "UrllibTransport",
    "VenueAck",
    "VenueAdapter",
    "VenuePosition",
    "VenueQuestion",
    "VenueReject",
    "VenueResponse",
    "VenueTimeout",
    "advance",
    "can_advance",
    "client_order_id",
    "local_positions",
]
