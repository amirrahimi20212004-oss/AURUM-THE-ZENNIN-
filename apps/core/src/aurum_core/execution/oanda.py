"""An OANDA v20 venue adapter, built against measured behaviour.

P402 built an execution stack against how venues generally behave. P403
read OANDA's documentation and found four gaps. **P404 sent actual packets
and found six more things the documentation does not say**, and this
adapter encodes all of them.

**The safety property this module exists to enforce.** Measured on
2026-09-21: an unauthenticated request to the practice host and to the
live host return *byte-identical* responses - same status, same body. So
**there is no way to tell from a response which environment you are
talking to**, and the two hostnames differ by a few characters. An adapter
that defaulted the environment, or inferred it, would let a configuration
slip put real orders on a real account with no signal that anything was
wrong. `Environment` is therefore required, explicit, and has no default.

**What else the wire taught, and the documentation did not:**

* Missing, invalid and malformed credentials all return the *same* 401
  body, so an adapter cannot tell an operator which of the three it is.
* The error envelope is not uniform: a 401 carries `errorMessage` alone, a
  404 adds `errorCode`. Code that requires `errorCode` breaks on auth
  failure.
* A non-API path returns `text/html`, not JSON, so a response body cannot
  be parsed as JSON unconditionally.
* Responses carry a `requestid` header - OANDA's own correlation id, worth
  recording on every result because it is what their support can trace.
* Over HTTP/2 the streaming host accepts a REST path and never answers,
  while HTTP/1.1 returns 405. A live instance of the `UNKNOWN` state whose
  appearance depends on the HTTP library, not on this code.

**No credentials exist yet.** This adapter has never been run against an
authenticated session; it is exercised against `RecordedTransport`, which
replays responses captured from the real API. Every claim below that is
not marked as measured is therefore still an expectation.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal, Protocol

from aurum_core.execution.models import (
    ExecutionError,
    Fill,
    OrderIntent,
    VenueAck,
    VenuePosition,
    VenueReject,
    VenueResponse,
    VenueTimeout,
)

Environment = Literal["practice", "live"]
"""Which OANDA to talk to. **No default is provided, deliberately.**"""

HOSTS: dict[Environment, str] = {
    "practice": "https://api-fxpractice.oanda.com",
    "live": "https://api-fxtrade.oanda.com",
}

TIMEOUT_SECONDS = 15
"""A request that has not answered by now is UNKNOWN, not failed."""


@dataclass(frozen=True, slots=True)
class HttpResponse:
    """One HTTP exchange, reduced to what an adapter needs to decide."""

    status: int | None
    body: str
    content_type: str = ""
    request_id: str = ""
    timed_out: bool = False

    @property
    def is_json(self) -> bool:
        """Whether the body can be parsed at all.

        Measured: a non-API path returns `text/html`. Parsing every body as
        JSON would raise on exactly the responses that carry the least
        useful information.
        """
        return "json" in self.content_type.lower()

    def payload(self) -> dict[str, Any]:
        if not self.is_json:
            return {}
        try:
            parsed = json.loads(self.body)
        except (ValueError, TypeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    @property
    def error_message(self) -> str:
        """OANDA's own words for the failure.

        Reads `errorMessage`, which is the key present on **every** error
        shape observed. `errorCode` appears on some and not others, so it
        is reported alongside rather than required.
        """
        payload = self.payload()
        message = str(payload.get("errorMessage", "")).strip()
        code = str(payload.get("errorCode", "")).strip()
        if message and code:
            return f"{message} [{code}]"
        if message:
            return message
        if not self.is_json and self.body:
            return f"non-JSON response ({self.content_type})"
        return f"HTTP {self.status} with no error message"


class Transport(Protocol):
    """The seam between this adapter and the network.

    Present so the adapter can be exercised against responses captured
    from the real API without credentials, which is the only way to test
    it at all until an account exists.
    """

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> HttpResponse: ...


@dataclass
class UrllibTransport:
    """The real transport. HTTP/1.1, because that is what urllib speaks.

    Worth stating rather than leaving implicit: the HTTP/2 hang measured
    on the streaming host cannot occur through this transport. A future
    move to an h2 client reintroduces that failure mode and the timeout
    handling below is what would catch it.
    """

    timeout: int = TIMEOUT_SECONDS

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> HttpResponse:
        request = urllib.request.Request(url, data=body, method=method)
        for name, value in headers.items():
            request.add_header(name, value)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return HttpResponse(
                    status=response.status,
                    body=response.read().decode("utf-8", errors="replace"),
                    content_type=response.headers.get("content-type", ""),
                    request_id=response.headers.get("requestid", ""),
                )
        except urllib.error.HTTPError as error:
            return HttpResponse(
                status=error.code,
                body=error.read().decode("utf-8", errors="replace"),
                content_type=error.headers.get("content-type", ""),
                request_id=error.headers.get("requestid", ""),
            )
        except TimeoutError:
            # Not a rejection. The order may exist at the venue.
            return HttpResponse(status=None, body="", timed_out=True)
        except (urllib.error.URLError, OSError) as error:
            # A transport failure before any response is also not a
            # rejection: the request may or may not have arrived.
            return HttpResponse(
                status=None, body=f"{type(error).__name__}: {error}", timed_out=True
            )


@dataclass
class RecordedTransport:
    """Replays responses captured from the real API, keyed by method+path.

    Not a simulator: every response it returns was recorded off the wire.
    That makes the adapter's error handling testable against what OANDA
    actually sends rather than against what it is imagined to send.
    """

    responses: dict[tuple[str, str], HttpResponse] = field(default_factory=dict)
    calls: list[tuple[str, str]] = field(default_factory=list)

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> HttpResponse:
        path = url.split(".com", 1)[-1]
        key = (method, path)
        self.calls.append(key)
        recorded = self.responses.get(key)
        if recorded is None:
            raise ExecutionError(
                f"no recorded response for {method} {path}; record one from "
                "the real API rather than inventing it"
            )
        return recorded


# Responses captured from api-fxpractice.oanda.com on 2026-09-21. These are
# what the API actually sends, not what a mock was written to send.
UNAUTHORIZED = HttpResponse(
    status=401,
    body='{"errorMessage":"Insufficient authorization to perform request."}',
    content_type="application/json",
    request_id="79565467296078414",
)
UNKNOWN_ENDPOINT = HttpResponse(
    status=404,
    body=(
        '{"errorMessage":"Unrecognized endpoint: /v3/nonexistent",'
        '"errorCode":"oanda::rest::core::UnableToRouteException"}'
    ),
    content_type="application/json",
    request_id="",
)
CLOUDFLARE_HTML = HttpResponse(
    status=403,
    body="<html><head><title>403 Forbidden</title></head><body></body></html>",
    content_type="text/html; charset=UTF-8",
)


@dataclass
class OandaVenue:
    """OANDA v20, behind the `VenueAdapter` seam.

    `environment` is the first argument and has no default. That is the
    whole of this adapter's safety story: the wire cannot tell you which
    one you reached.
    """

    environment: Environment
    account_id: str
    token: str
    transport: Transport = field(default_factory=UrllibTransport)

    def __post_init__(self) -> None:
        if self.environment not in HOSTS:
            raise ExecutionError(
                f"environment must be 'practice' or 'live', not "
                f"{self.environment!r}. It is not inferable from any response."
            )
        if not self.token.strip():
            raise ExecutionError("an API token is required")
        if not self.account_id.strip():
            raise ExecutionError("an account id is required")

    @property
    def host(self) -> str:
        return HOSTS[self.environment]

    @property
    def is_live(self) -> bool:
        """True when this adapter will place orders with real money."""
        return self.environment == "live"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept-Datetime-Format": "RFC3339",
        }

    def _call(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> HttpResponse:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        return self.transport.request(
            method, f"{self.host}{path}", headers=self._headers(), body=body
        )

    def submit(self, client_order_id: str, intent: OrderIntent) -> VenueResponse:
        """Place an order, carrying the idempotency key as clientExtensions.

        **`clientExtensions` is refused on MT4-linked accounts**, per
        OANDA's own documentation. On such an account this adapter loses
        its idempotency key, which is a reason to not use one rather than
        something to work around.
        """
        units = intent.quantity if intent.side == "BUY" else -intent.quantity
        order: dict[str, Any] = {
            "type": intent.order_type,
            "instrument": intent.instrument,
            "units": str(units),
            "timeInForce": intent.time_in_force,
            "positionFill": intent.position_effect,
            "clientExtensions": {"id": client_order_id},
        }
        if intent.order_type == "LIMIT" and intent.limit_price is not None:
            order["price"] = str(intent.limit_price)
        response = self._call(
            "POST", f"/v3/accounts/{self.account_id}/orders", {"order": order}
        )
        return self._interpret(client_order_id, response)

    def _interpret(self, client_order_id: str, response: HttpResponse) -> VenueResponse:
        now = datetime.now(UTC)
        if response.timed_out:
            return VenueTimeout(
                client_order_id=client_order_id,
                waited_seconds=Decimal(TIMEOUT_SECONDS),
                at=now,
            )
        if response.status is None or response.status >= 400:
            # Measured: missing, invalid and malformed credentials are
            # indistinguishable here, so the reason is passed through
            # verbatim rather than classified into a taxonomy the wire
            # does not support.
            reason = response.error_message
            if response.request_id:
                reason = f"{reason} (requestid {response.request_id})"
            return VenueReject(
                client_order_id=client_order_id, reason=reason, received_at=now
            )
        payload = response.payload()
        created = payload.get("orderCreateTransaction", {})
        venue_order_id = str(created.get("id", "")) if isinstance(created, dict) else ""
        if not venue_order_id:
            return VenueReject(
                client_order_id=client_order_id,
                reason=f"accepted with no orderCreateTransaction id: {response.body[:200]}",
                received_at=now,
            )
        return VenueAck(
            client_order_id=client_order_id,
            venue_order_id=venue_order_id,
            received_at=now,
        )

    def poll_fills(self, client_order_id: str) -> tuple[Fill, ...]:
        """Fills for one order, read from the transaction stream.

        OANDA reports fills as transactions rather than as order state, so
        this asks for the order by its client id and reads the fill
        transaction off it.
        """
        response = self._call(
            "GET", f"/v3/accounts/{self.account_id}/orders/@{client_order_id}"
        )
        if response.timed_out or response.status is None or response.status >= 400:
            return ()
        order = response.payload().get("order", {})
        if not isinstance(order, dict):
            return ()
        filled = order.get("filledUnits") or order.get("units")
        price = order.get("averageFillPrice") or order.get("price")
        fill_id = str(order.get("fillingTransactionID", "") or "")
        if not fill_id or filled in (None, "", "0"):
            return ()
        quantity = abs(Decimal(str(filled)))
        if quantity <= 0:
            return ()
        return (
            Fill(
                client_order_id=client_order_id,
                venue_fill_id=fill_id,
                quantity=quantity,
                price=Decimal(str(price)),
                fee=Decimal(str(order.get("financing", "0") or "0")),
                occurred_at=datetime.now(UTC),
            ),
        )

    def cancel(self, client_order_id: str) -> VenueResponse:
        response = self._call(
            "PUT", f"/v3/accounts/{self.account_id}/orders/@{client_order_id}/cancel"
        )
        now = datetime.now(UTC)
        if response.timed_out:
            return VenueTimeout(
                client_order_id=client_order_id,
                waited_seconds=Decimal(TIMEOUT_SECONDS),
                at=now,
            )
        if response.status is not None and 200 <= response.status < 300:
            return VenueAck(
                client_order_id=client_order_id,
                venue_order_id=client_order_id,
                received_at=now,
            )
        return VenueReject(
            client_order_id=client_order_id,
            reason=response.error_message,
            received_at=now,
        )

    def confirm(self, client_order_id: str, reply_id: str) -> VenueResponse:
        """OANDA never asks a question, so there is never one to confirm.

        Implemented as a refusal rather than omitted: a venue that cannot
        be in that state should say so, not leave the caller guessing
        whether the call did nothing.
        """
        return VenueReject(
            client_order_id=client_order_id,
            reason="OANDA does not use a confirmation step; nothing to confirm",
            received_at=datetime.now(UTC),
        )

    def positions(self) -> tuple[VenuePosition, ...]:
        """What OANDA says is held. The authoritative answer."""
        response = self._call("GET", f"/v3/accounts/{self.account_id}/openPositions")
        if response.timed_out or response.status is None or response.status >= 400:
            raise ExecutionError(
                f"cannot read positions: {response.error_message}. Reconciling "
                "against a failed read would compare the local book with "
                "nothing and report agreement."
            )
        raw = response.payload().get("positions", [])
        if not isinstance(raw, list):
            return ()
        held: list[VenuePosition] = []
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            long_units = Decimal(str(entry.get("long", {}).get("units", "0") or "0"))
            short_units = Decimal(str(entry.get("short", {}).get("units", "0") or "0"))
            net = long_units + short_units
            if net == 0:
                continue
            held.append(
                VenuePosition(instrument=str(entry.get("instrument", "")), quantity=net)
            )
        return tuple(held)
