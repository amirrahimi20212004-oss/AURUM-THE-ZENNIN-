"""Content-addressed order identity, which is what makes a retry safe.

**The problem this solves is the one that costs money.** A submission that
times out may have reached the venue. Retrying it without an idempotency
key can open the position twice; not retrying it can leave a decision
unexecuted. Neither is acceptable, and the only way out is for the retry to
be recognisably the *same order* rather than a new one.

So `client_order_id` is a hash over the fields that constitute the
instruction. Two consequences follow, and both are the point:

* **Resubmitting an identical intent is idempotent.** The venue sees an id
  it already has and rejects the duplicate, or this system sees its own
  record and declines to send again.
* **Changing an order is impossible.** Alter the size, the price or the
  side and the id changes, so the amended order lands beside the original
  rather than silently replacing it.

`created_at` is inside the hash. Two identical instructions issued at
different moments are two orders, and a system that merged them would
silently drop the second.

The same scheme `forecast.identity` and `feature.identity` already use,
for the same reason.
"""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from typing import Any

from aurum_core.execution.models import OrderIntent

_HASH_PREFIX = "ord1_"
"""Version prefix. If the hashed field set changes this changes with it,
so ids from two schemes can never collide or be silently compared."""

_DIGEST_CHARS = 32


def _canonical(value: Any) -> Any:
    if isinstance(value, Decimal):
        # str() preserves the exact Decimal including trailing zeros. An
        # order for 1.50 lots is not an order for 1.5 lots as far as a
        # venue's tick and lot rules are concerned.
        return f"D:{value}"
    if value is None:
        return None
    return value


def client_order_id(intent: OrderIntent) -> str:
    """Derive the idempotency key for one order instruction.

    Every field that changes what the venue is being asked to do is
    included. `note` is excluded deliberately: it is commentary for humans
    and two orders differing only in their note are the same instruction.

    **This list has to be maintained with the record.** P403 added
    `time_in_force`, `position_effect` and `automated` to `OrderIntent`
    and the first draft did not add them here, so a GTC order and an IOC
    order shared a key - meaning the second would have been silently
    suppressed as a duplicate of the first. A field that changes the
    instruction and is missing from this payload is an idempotency bug,
    not a hashing detail.
    """
    payload = {
        "account": intent.account,
        "automated": intent.automated,
        "correlation_id": intent.correlation_id,
        "created_at": intent.created_at.isoformat(),
        "instrument": intent.instrument,
        "limit_price": _canonical(intent.limit_price),
        "order_type": intent.order_type,
        "position_effect": intent.position_effect,
        "quantity": _canonical(intent.quantity),
        "side": intent.side,
        "stop_price": _canonical(intent.stop_price),
        "time_in_force": intent.time_in_force,
        "venue": intent.venue,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    return f"{_HASH_PREFIX}{digest[:_DIGEST_CHARS]}"
