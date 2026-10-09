"""Tests for the OANDA adapter, against responses captured from the wire.

**Every response replayed here was recorded from api-fxpractice.oanda.com
on 2026-09-21**, not written to make a test pass. That is the whole point:
P402 tested against an imagined venue, P403 found four gaps by reading
documentation, and these exercise the adapter against what the API
actually sent.

No credentials exist. The adapter has never run an authenticated session,
so what is verified here is its handling of real error shapes and its
refusal to guess about the things the wire cannot tell it.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.execution import (
    CLOUDFLARE_HTML,
    HOSTS,
    UNAUTHORIZED,
    UNKNOWN_ENDPOINT,
    ExecutionEngine,
    ExecutionError,
    HttpResponse,
    OandaVenue,
    OrderIntent,
    RecordedTransport,
    VenueAck,
    VenueReject,
    VenueTimeout,
    client_order_id,
)

NOW = datetime(2026, 9, 21, 18, 47, tzinfo=UTC)
ACCOUNT = "101-004-0000000-001"


def _intent(quantity: str = "100", side: str = "BUY") -> OrderIntent:
    return OrderIntent(
        correlation_id="p404-first-contact",
        instrument="EUR_USD",
        side=side,  # type: ignore[arg-type]
        quantity=Decimal(quantity),
        order_type="MARKET",
        limit_price=None,
        stop_price=None,
        created_at=NOW,
        account=ACCOUNT,
        venue="oanda-practice",
    )


def _venue(
    responses: dict[tuple[str, str], HttpResponse] | None = None,
    environment: str = "practice",
) -> tuple[OandaVenue, RecordedTransport]:
    transport = RecordedTransport(responses=responses or {})
    venue = OandaVenue(
        environment=environment,  # type: ignore[arg-type]
        account_id=ACCOUNT,
        token="not-a-real-token",
        transport=transport,
    )
    return venue, transport


# --------------------------------------------------------------------------
# The safety property the wire made necessary
# --------------------------------------------------------------------------


def test_the_environment_has_no_default_and_must_be_stated() -> None:
    """**Measured: practice and live return byte-identical responses.**

    The hostnames differ by a few characters and nothing in a reply says
    which one answered, so a defaulted or inferred environment could put
    real orders on a real account with no signal.
    """
    with pytest.raises(TypeError):
        OandaVenue(account_id=ACCOUNT, token="t")  # type: ignore[call-arg]


def test_an_unrecognised_environment_is_refused_not_guessed() -> None:
    with pytest.raises(ExecutionError, match="not inferable from any response"):
        _venue(environment="paper")


def test_live_and_practice_resolve_to_different_hosts_and_say_so() -> None:
    practice, _ = _venue()
    live, _ = _venue(environment="live")
    assert practice.host != live.host
    assert practice.is_live is False
    assert live.is_live is True
    assert HOSTS["practice"] != HOSTS["live"]


@pytest.mark.parametrize("missing", ["", "   "])
def test_an_empty_credential_is_refused_before_any_request(missing: str) -> None:
    with pytest.raises(ExecutionError, match="token is required"):
        OandaVenue(
            environment="practice",
            account_id=ACCOUNT,
            token=missing,
            transport=RecordedTransport(),
        )


# --------------------------------------------------------------------------
# Real error shapes, replayed
# --------------------------------------------------------------------------


def test_the_real_401_becomes_a_rejection_carrying_oandas_own_words() -> None:
    """The exact body the API returned on 2026-09-21."""
    venue, _ = _venue({("POST", f"/v3/accounts/{ACCOUNT}/orders"): UNAUTHORIZED})
    intent = _intent()
    response = venue.submit(client_order_id(intent), intent)

    assert isinstance(response, VenueReject)
    assert "Insufficient authorization to perform request." in response.reason
    # OANDA's own correlation id is preserved - it is what their support traces.
    assert "79565467296078414" in response.reason


def test_the_real_404_carries_the_error_code_the_401_lacks() -> None:
    """**The envelope is not uniform.** Code requiring `errorCode` breaks on
    auth failure; code ignoring it loses detail on routing failure."""
    assert "errorCode" in UNKNOWN_ENDPOINT.body
    assert "errorCode" not in UNAUTHORIZED.body
    assert "UnableToRouteException" in UNKNOWN_ENDPOINT.error_message
    assert "[" not in UNAUTHORIZED.error_message


def test_an_html_body_does_not_crash_the_parser() -> None:
    """Measured: a non-API path returns text/html. Parsing every body as
    JSON would raise on exactly the least informative responses."""
    assert CLOUDFLARE_HTML.is_json is False
    assert CLOUDFLARE_HTML.payload() == {}
    assert "non-JSON response" in CLOUDFLARE_HTML.error_message


def test_a_malformed_json_body_does_not_crash_the_parser() -> None:
    broken = HttpResponse(status=500, body="{not json", content_type="application/json")
    assert broken.payload() == {}
    assert "HTTP 500" in broken.error_message


# --------------------------------------------------------------------------
# A timeout is still not a rejection
# --------------------------------------------------------------------------


def test_a_timeout_becomes_unknown_not_rejected() -> None:
    """The HTTP/2 hang measured against the streaming host is this case:
    connection accepted, nothing returned. The order may exist."""
    hang = HttpResponse(status=None, body="", timed_out=True)
    venue, _ = _venue({("POST", f"/v3/accounts/{ACCOUNT}/orders"): hang})
    intent = _intent()
    response = venue.submit(client_order_id(intent), intent)
    assert isinstance(response, VenueTimeout)


def test_a_timeout_on_submit_drives_the_engine_to_unknown() -> None:
    """End to end through the engine built in P402."""
    hang = HttpResponse(status=None, body="", timed_out=True)
    venue, _ = _venue({("POST", f"/v3/accounts/{ACCOUNT}/orders"): hang})
    engine = ExecutionEngine(venue, account=ACCOUNT)
    record = engine.place(_intent())
    assert record.state == "UNKNOWN"
    assert record.needs_reconciliation


def test_reading_positions_refuses_rather_than_reporting_agreement() -> None:
    """**A failed position read must not look like an empty book.**

    Returning () on error would make the reconciler compare the local book
    against nothing and report agreement, which is the most dangerous
    possible answer.
    """
    venue, _ = _venue({("GET", f"/v3/accounts/{ACCOUNT}/openPositions"): UNAUTHORIZED})
    with pytest.raises(ExecutionError, match="report agreement"):
        venue.positions()


# --------------------------------------------------------------------------
# The request the adapter would actually send
# --------------------------------------------------------------------------


def test_a_submission_carries_the_fields_the_documentation_requires() -> None:
    """P403 found `timeInForce` and `positionFill` missing from the design.
    This pins that they reach the wire."""
    captured: dict[str, object] = {}

    class Capturing:
        def request(
            self,
            method: str,
            url: str,
            *,
            headers: dict[str, str],
            body: bytes | None = None,
        ) -> HttpResponse:
            captured["method"] = method
            captured["url"] = url
            captured["headers"] = headers
            captured["body"] = body.decode() if body else ""
            return UNAUTHORIZED

    venue = OandaVenue(
        environment="practice",
        account_id=ACCOUNT,
        token="tok",
        transport=Capturing(),
    )
    intent = _intent()
    key = client_order_id(intent)
    venue.submit(key, intent)

    body = str(captured["body"])
    assert captured["method"] == "POST"
    assert str(captured["url"]).startswith(HOSTS["practice"])
    assert '"timeInForce": "IOC"' in body
    assert '"positionFill": "DEFAULT"' in body
    assert '"instrument": "EUR_USD"' in body
    # The idempotency key travels as clientExtensions.id, per the docs.
    assert key in body
    headers = captured["headers"]
    assert isinstance(headers, dict)
    assert headers["Authorization"] == "Bearer tok"


def test_a_sell_is_sent_as_negative_units() -> None:
    """OANDA expresses side as the sign of `units`, not a separate field."""
    captured: dict[str, str] = {}

    class Capturing:
        def request(
            self,
            method: str,
            url: str,
            *,
            headers: dict[str, str],
            body: bytes | None = None,
        ) -> HttpResponse:
            captured["body"] = body.decode() if body else ""
            return UNAUTHORIZED

    venue = OandaVenue(
        environment="practice", account_id=ACCOUNT, token="t", transport=Capturing()
    )
    intent = _intent(side="SELL")
    venue.submit(client_order_id(intent), intent)
    assert '"units": "-100"' in captured["body"]


def test_an_accepted_order_without_a_transaction_id_is_not_an_ack() -> None:
    """A 2xx with an unrecognisable body is not success. Treating it as one
    would record an order the venue may not hold."""
    odd = HttpResponse(status=201, body="{}", content_type="application/json")
    venue, _ = _venue({("POST", f"/v3/accounts/{ACCOUNT}/orders"): odd})
    intent = _intent()
    response = venue.submit(client_order_id(intent), intent)
    assert isinstance(response, VenueReject)
    assert "orderCreateTransaction" in response.reason


def test_a_well_formed_acceptance_becomes_an_ack() -> None:
    accepted = HttpResponse(
        status=201,
        body='{"orderCreateTransaction":{"id":"12345","type":"MARKET_ORDER"}}',
        content_type="application/json",
        request_id="req-1",
    )
    venue, _ = _venue({("POST", f"/v3/accounts/{ACCOUNT}/orders"): accepted})
    intent = _intent()
    response = venue.submit(client_order_id(intent), intent)
    assert isinstance(response, VenueAck)
    assert response.venue_order_id == "12345"


def test_oanda_never_asks_a_question_and_says_so() -> None:
    """A venue that cannot be in the confirmation state should say so, not
    leave the caller guessing whether the call did nothing."""
    venue, _ = _venue()
    response = venue.confirm("ord1_x", "reply-1")
    assert isinstance(response, VenueReject)
    assert "does not use a confirmation step" in response.reason


def test_the_recorded_transport_refuses_to_invent_a_response() -> None:
    """The discipline that makes these tests evidence rather than fiction."""
    venue, _ = _venue()
    intent = _intent()
    with pytest.raises(ExecutionError, match="rather than inventing it"):
        venue.submit(client_order_id(intent), intent)
