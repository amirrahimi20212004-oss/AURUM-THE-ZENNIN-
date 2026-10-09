"""Tests for the minimum execution stack.

**The brief's rule was "no deployment claims without executable proof".**
These are that proof: the loop runs end to end against a venue double, and
the failure paths a real broker produces are exercised rather than
assumed.

The happy path gets one test. The rest of the file is the paths that cost
money - a timeout that is not a rejection, a retry that must not duplicate,
a cancel that loses a race to a fill, a venue whose book disagrees with
ours, and an order whose fate is unknown and stays unknown until the venue
answers.
"""

from __future__ import annotations

from dataclasses import fields, replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.execution import (
    ExecutionEngine,
    ExecutionError,
    Fill,
    IllegalTransitionError,
    OrderIntent,
    OrderRecord,
    OrderState,
    RecordingVenue,
    advance,
    can_advance,
    client_order_id,
)

NOW = datetime(2026, 9, 21, 14, 30, tzinfo=UTC)


def _intent(
    *,
    quantity: str = "3",
    side: str = "BUY",
    instrument: str = "ES",
    correlation_id: str = "corr-1",
    at: datetime = NOW,
) -> OrderIntent:
    return OrderIntent(
        correlation_id=correlation_id,
        instrument=instrument,
        side=side,  # type: ignore[arg-type]
        quantity=Decimal(quantity),
        order_type="MARKET",
        limit_price=None,
        stop_price=None,
        created_at=at,
        account="acct-1",
        venue="test",
    )


def _engine(**venue_kwargs: object) -> tuple[ExecutionEngine, RecordingVenue]:
    venue = RecordingVenue(**venue_kwargs)  # type: ignore[arg-type]
    return ExecutionEngine(venue, account="acct-1"), venue


# --------------------------------------------------------------------------
# The loop runs
# --------------------------------------------------------------------------


def test_the_whole_loop_runs_end_to_end() -> None:
    """Signal in, order out, fill recorded, book agrees with the venue.

    The claim P402 is allowed to make about deployment rests entirely on
    this passing.
    """
    engine, _ = _engine()
    record = engine.place(_intent())
    assert record.state == "ACKNOWLEDGED"

    record = engine.collect_fills(record.client_order_id, at=NOW)
    assert record.state == "FILLED"
    assert record.filled_quantity == Decimal(3)
    assert record.average_price == Decimal(100)

    result = engine.reconcile(at=NOW)
    assert result.agreed, result.summary
    # Every transition is on the record, in order, replayable without the venue.
    assert [e.to_state for e in record.events] == [
        "SUBMITTED",
        "ACKNOWLEDGED",
        "FILLED",
    ]
    assert [e.sequence for e in record.events] == [0, 1, 2]


def test_a_partial_fill_is_not_a_complete_one() -> None:
    engine, _ = _engine(fill_in_parts=3)
    record = engine.place(_intent(quantity="9"))
    record = engine.collect_fills(record.client_order_id, at=NOW)
    assert record.state == "FILLED"
    assert len(record.fills) == 3
    assert record.filled_quantity == Decimal(9)
    assert record.remaining_quantity == Decimal(0)


def test_fees_and_average_price_are_exact_decimals() -> None:
    """Money, so no float boundary applies here."""
    engine, _ = _engine(fill_in_parts=2, fee_per_unit=Decimal("0.25"))
    record = engine.place(_intent(quantity="4"))
    record = engine.collect_fills(record.client_order_id, at=NOW)
    assert record.total_fees == Decimal("1.00")
    assert record.average_price == Decimal(100)


# --------------------------------------------------------------------------
# Idempotency: the retry problem
# --------------------------------------------------------------------------


def test_the_same_intent_produces_the_same_order_id() -> None:
    assert client_order_id(_intent()) == client_order_id(_intent())
    assert client_order_id(_intent()).startswith("ord1_")


def test_changing_any_instruction_field_changes_the_id() -> None:
    """An amended order lands beside the original, never replacing it."""
    base = client_order_id(_intent())
    assert client_order_id(_intent(quantity="4")) != base
    assert client_order_id(_intent(side="SELL")) != base
    assert client_order_id(_intent(instrument="NQ")) != base
    assert (
        client_order_id(_intent(at=datetime(2026, 9, 21, 14, 31, tzinfo=UTC))) != base
    )


def test_a_note_does_not_change_the_order() -> None:
    """Commentary for humans is not an instruction to the venue."""
    plain = _intent()
    annotated = OrderIntent(
        correlation_id=plain.correlation_id,
        instrument=plain.instrument,
        side=plain.side,
        quantity=plain.quantity,
        order_type=plain.order_type,
        limit_price=None,
        stop_price=None,
        created_at=plain.created_at,
        account=plain.account,
        venue=plain.venue,
        note="retry after operator review",
    )
    assert client_order_id(plain) == client_order_id(annotated)


def test_replacing_an_identical_intent_does_not_send_twice() -> None:
    """**The test that stops a duplicate position.** The check happens
    before the network call, so a caller retrying after its own timeout
    never reaches the venue a second time."""
    engine, venue = _engine()
    first = engine.place(_intent())
    second = engine.place(_intent())
    assert first.client_order_id == second.client_order_id
    assert venue.submissions == 1
    assert len(engine.orders) == 1


def test_the_venue_also_deduplicates_a_resubmission() -> None:
    """Belt and braces: even if the engine's own book were lost, a venue
    honouring the idempotency key does not open a second position."""
    _, venue = _engine()
    intent = _intent()
    order_id = client_order_id(intent)
    venue.submit(order_id, intent)
    venue.submit(order_id, intent)
    assert venue.submissions == 1


# --------------------------------------------------------------------------
# A timeout is not a rejection
# --------------------------------------------------------------------------


def test_a_timeout_leaves_the_order_unknown_not_failed() -> None:
    """**The state every simulator in this repository lacks.**

    The venue accepted and filled this order; the response never arrived.
    Treating that as a failure and resubmitting is how a position doubles.
    """
    engine, venue = _engine(timeout_after=1)
    record = engine.place(_intent())
    assert record.state == "UNKNOWN"
    assert record.needs_reconciliation
    assert not record.is_terminal
    # The venue really does hold it - the danger is real, not theoretical.
    assert venue.positions()[0].quantity == Decimal(3)


def test_an_unknown_order_blocks_fill_collection() -> None:
    """Building the local book on a guess is refused outright."""
    engine, _ = _engine(timeout_after=1)
    record = engine.place(_intent())
    with pytest.raises(ExecutionError, match="reconcile before collecting"):
        engine.collect_fills(record.client_order_id, at=NOW)


def test_an_unknown_order_can_only_be_resolved_with_evidence() -> None:
    engine, _ = _engine(timeout_after=1)
    record = engine.place(_intent())
    with pytest.raises(ExecutionError, match="requires evidence"):
        engine.resolve_unknown(record.client_order_id, at=NOW, evidence="  ")


def test_reconciliation_resolves_an_unknown_order_to_what_happened() -> None:
    engine, _ = _engine(timeout_after=1)
    placed = engine.place(_intent())
    resolved = engine.resolve_unknown(
        placed.client_order_id, at=NOW, evidence="venue statement 2026-09-21"
    )
    assert resolved.state == "FILLED"
    assert resolved.filled_quantity == Decimal(3)
    assert any(e.cause == "reconciliation" for e in resolved.events)


def test_an_unknown_order_filled_in_pieces_still_resolves() -> None:
    """**The path that was broken in this package's first draft.**

    A timed-out order that the venue filled across several reports has to
    be resolvable, and resolving it is exactly when being stuck is most
    expensive. The first version computed the end state from the total of
    all fills and applied it while adding only the first, so this raised
    instead of resolving.
    """
    engine, _ = _engine(timeout_after=1, fill_in_parts=3)
    placed = engine.place(_intent(quantity="6"))
    assert placed.state == "UNKNOWN"

    resolved = engine.resolve_unknown(
        placed.client_order_id, at=NOW, evidence="venue statement 2026-09-21"
    )
    assert resolved.state == "FILLED"
    assert resolved.filled_quantity == Decimal(6)
    assert len(resolved.fills) == 3
    # Only the transition that left UNKNOWN carries the reconciliation
    # cause; the rest are ordinary fills.
    causes = [e.cause for e in resolved.events if e.from_state == "UNKNOWN"]
    assert causes == ["reconciliation"]
    assert engine.reconcile(at=NOW).agreed


def test_an_unknown_order_the_venue_never_saw_resolves_to_rejected() -> None:
    engine, venue = _engine(timeout_after=1)
    placed = engine.place(_intent())
    venue.forget(placed.client_order_id)
    resolved = engine.resolve_unknown(
        placed.client_order_id, at=NOW, evidence="venue has no record"
    )
    assert resolved.state == "REJECTED"
    assert "no record" in resolved.reject_reason


def test_nothing_but_reconciliation_can_move_an_unknown_order() -> None:
    """Waiting does not establish what the venue did."""
    engine, _ = _engine(timeout_after=1)
    record = engine.place(_intent())
    with pytest.raises(IllegalTransitionError, match="only be resolved by"):
        advance(record, to_state="FILLED", at=NOW, cause="assumed_ok")


# --------------------------------------------------------------------------
# Rejection, cancellation, and the race
# --------------------------------------------------------------------------


def test_a_rejection_carries_the_venue_own_words() -> None:
    """Mapping a broker's text onto a local taxonomy loses the detail
    needed to work out why the order failed."""
    engine, _ = _engine(reject_reason="ACCOUNT_FLAT_BY_3_10_PM_CT")
    record = engine.place(_intent())
    assert record.state == "REJECTED"
    assert record.reject_reason == "ACCOUNT_FLAT_BY_3_10_PM_CT"
    assert record.is_terminal


def test_a_cancel_removes_the_position_from_both_books() -> None:
    engine, _ = _engine()
    record = engine.place(_intent())
    record = engine.request_cancel(record.client_order_id, at=NOW)
    assert record.state == "CANCELLED"
    assert engine.reconcile(at=NOW).agreed


def test_cancelling_a_terminal_order_is_a_no_op() -> None:
    engine, _ = _engine()
    record = engine.place(_intent())
    record = engine.collect_fills(record.client_order_id, at=NOW)
    assert engine.request_cancel(record.client_order_id, at=NOW).state == "FILLED"


# --------------------------------------------------------------------------
# Reconciliation reports; it never corrects
# --------------------------------------------------------------------------


def test_a_drifted_venue_book_is_reported_not_adopted() -> None:
    """**A local book that rewrites itself destroys the evidence that
    something went wrong**, and the cause matters more than the gap."""
    engine, _ = _engine(position_drift=Decimal(2))
    record = engine.place(_intent())
    engine.collect_fills(record.client_order_id, at=NOW)

    result = engine.reconcile(at=NOW)
    assert not result.agreed
    assert len(result.divergences) == 1
    divergence = result.divergences[0]
    assert divergence.local_quantity == Decimal(3)
    assert divergence.venue_quantity == Decimal(5)
    assert divergence.difference == Decimal(2)
    # The local book is unchanged: nothing was silently adopted.
    assert engine.get(record.client_order_id) is not None
    assert engine.get(record.client_order_id).filled_quantity == Decimal(3)  # type: ignore[union-attr]


def test_reconciliation_flags_unresolved_orders_separately() -> None:
    engine, _ = _engine(timeout_after=1)
    record = engine.place(_intent())
    result = engine.reconcile(at=NOW)
    assert result.unresolved_orders == (record.client_order_id,)
    assert not result.agreed
    assert "unresolved" in result.summary


def test_a_sell_reduces_the_local_position() -> None:
    engine, _ = _engine()
    buy = engine.place(_intent(quantity="5", correlation_id="c1"))
    engine.collect_fills(buy.client_order_id, at=NOW)
    sell = engine.place(_intent(quantity="2", side="SELL", correlation_id="c2"))
    engine.collect_fills(sell.client_order_id, at=NOW)
    assert engine.reconcile(at=NOW).agreed


# --------------------------------------------------------------------------
# The state machine refuses what a venue cannot do
# --------------------------------------------------------------------------


def test_terminal_states_have_no_exit() -> None:
    terminals: tuple[OrderState, ...] = ("FILLED", "REJECTED", "CANCELLED")
    targets: tuple[OrderState, ...] = (
        "ACKNOWLEDGED",
        "PARTIALLY_FILLED",
        "UNKNOWN",
        "CANCELLED",
    )
    for terminal in terminals:
        for target in targets:
            assert not can_advance(terminal, target)


def test_an_order_cannot_be_filled_before_it_is_sent() -> None:
    record = OrderRecord(client_order_id="ord1_x", intent=_intent(), state="CREATED")
    with pytest.raises(IllegalTransitionError, match="not a transition"):
        advance(record, to_state="FILLED", at=NOW, cause="wishful")


def test_an_overfill_is_refused_rather_than_recorded() -> None:
    """A venue reporting more filled than ordered is a fault, and
    recording it as normal would hide an accounting error.

    Applied from ACKNOWLEDGED rather than FILLED, because a terminal
    order refuses every transition and would mask the overfill guard
    behind the terminality guard - which is what the first version of
    this test actually asserted.
    """
    engine, _ = _engine()
    record = engine.place(_intent(quantity="3"))
    assert record.state == "ACKNOWLEDGED"
    too_big = Fill(
        client_order_id=record.client_order_id,
        venue_fill_id="f-stray",
        quantity=Decimal(5),
        price=Decimal(100),
        fee=Decimal(0),
        occurred_at=NOW,
    )
    with pytest.raises(IllegalTransitionError, match="overfill"):
        advance(record, to_state="FILLED", at=NOW, cause="venue_fill", fill=too_big)


def test_a_terminal_order_refuses_even_a_valid_fill() -> None:
    """The terminality guard sits in front of every other check."""
    engine, venue = _engine()
    record = engine.place(_intent(quantity="3"))
    stray = venue.poll_fills(record.client_order_id)[0]
    record = engine.collect_fills(record.client_order_id, at=NOW)
    with pytest.raises(IllegalTransitionError, match="none \\(terminal\\)"):
        advance(record, to_state="FILLED", at=NOW, cause="venue_fill", fill=stray)


def test_a_fill_for_another_order_is_refused() -> None:
    engine, venue = _engine()
    first = engine.place(_intent(correlation_id="c1"))
    second = engine.place(_intent(correlation_id="c2"))
    foreign = venue.poll_fills(second.client_order_id)[0]
    with pytest.raises(IllegalTransitionError, match="belongs to"):
        advance(first, to_state="FILLED", at=NOW, cause="venue_fill", fill=foreign)


def test_a_partial_total_cannot_be_called_filled() -> None:
    engine, venue = _engine(fill_in_parts=2)
    record = engine.place(_intent(quantity="4"))
    part = venue.poll_fills(record.client_order_id)[0]
    with pytest.raises(IllegalTransitionError, match="that is PARTIALLY_FILLED"):
        advance(record, to_state="FILLED", at=NOW, cause="venue_fill", fill=part)


# --------------------------------------------------------------------------
# Intents are validated before anything is sent
# --------------------------------------------------------------------------


def test_a_market_order_carrying_a_limit_price_is_refused() -> None:
    """The price a market order gets is the venue's answer, not this
    system's instruction."""
    with pytest.raises(ExecutionError, match="MARKET order carries no limit"):
        OrderIntent(
            correlation_id="c",
            instrument="ES",
            side="BUY",
            quantity=Decimal(1),
            order_type="MARKET",
            limit_price=Decimal(100),
            stop_price=None,
            created_at=NOW,
            account="a",
            venue="v",
        )


def test_a_limit_order_without_a_price_is_refused() -> None:
    with pytest.raises(ExecutionError, match="requires a limit price"):
        OrderIntent(
            correlation_id="c",
            instrument="ES",
            side="BUY",
            quantity=Decimal(1),
            order_type="LIMIT",
            limit_price=None,
            stop_price=None,
            created_at=NOW,
            account="a",
            venue="v",
        )


def test_a_naive_timestamp_is_refused() -> None:
    with pytest.raises(ExecutionError, match="timezone-aware"):
        OrderIntent(
            correlation_id="c",
            instrument="ES",
            side="BUY",
            quantity=Decimal(1),
            order_type="MARKET",
            limit_price=None,
            stop_price=None,
            created_at=datetime(2026, 9, 21, 14, 30),
            account="a",
            venue="v",
        )


def test_an_order_for_another_account_is_refused() -> None:
    """A wrong-account order is the one mistake a prop-firm trader cannot
    undo, so it fails before the network call."""
    engine, _ = _engine()
    other = OrderIntent(
        correlation_id="c",
        instrument="ES",
        side="BUY",
        quantity=Decimal(1),
        order_type="MARKET",
        limit_price=None,
        stop_price=None,
        created_at=NOW,
        account="someone-else",
        venue="test",
    )
    with pytest.raises(ExecutionError, match="engine holds"):
        engine.place(other)


# --------------------------------------------------------------------------
# What real API documentation forced into the design (P403)
# --------------------------------------------------------------------------


def test_time_in_force_is_carried_and_defaults_to_the_safe_choice() -> None:
    """**P402's OrderIntent could not express a valid OANDA market order.**

    OANDA restricts market orders to FOK or IOC; Tradovate requires
    timeInForce on every order. The default is IOC because an order that
    does not fill immediately is cancelled rather than left resting at a
    venue this system may lose contact with.
    """
    assert _intent().time_in_force == "IOC"
    assert _intent().automated is True
    assert _intent().position_effect == "DEFAULT"


def test_time_in_force_changes_the_order_identity() -> None:
    """GTC and IOC are different instructions, so they are different
    orders and must not share an idempotency key."""
    base = _intent()
    resting = replace(base, time_in_force="GTC")
    assert client_order_id(resting) != client_order_id(base)


def test_position_effect_changes_the_order_identity() -> None:
    """REDUCE_ONLY and OPEN_ONLY do different things to a position."""
    base = _intent()
    assert client_order_id(replace(base, position_effect="REDUCE_ONLY")) != (
        client_order_id(base)
    )


def test_a_venue_question_is_neither_an_ack_nor_a_rejection() -> None:
    """**IBKR does this.** A submission can be answered with a question
    that must be confirmed at a reply endpoint before the order exists.
    Treating it as an ack loses the order; treating it as a rejection and
    resubmitting duplicates it."""
    engine, venue = _engine(ask_question="Confirm this exceeds 5% of NAV?")
    record = engine.place(_intent())

    assert record.state == "AWAITING_CONFIRMATION"
    assert not record.is_terminal
    # The order does NOT exist at the venue yet.
    assert venue.positions() == ()
    assert engine.reconcile(at=NOW).agreed


def test_an_unconfirmed_order_cannot_have_filled() -> None:
    engine, _ = _engine(ask_question="Are you sure?")
    record = engine.place(_intent())
    with pytest.raises(ExecutionError, match="does not exist at the venue yet"):
        engine.collect_fills(record.client_order_id, at=NOW)


def test_confirming_a_question_is_what_submits_the_order() -> None:
    engine, venue = _engine(ask_question="Are you sure?")
    record = engine.place(_intent())
    reply_id = record.events[-1].detail.split("=")[1].split(":")[0]

    record = engine.confirm(
        record.client_order_id, reply_id=reply_id, accept=True, at=NOW
    )
    assert record.state == "ACKNOWLEDGED"
    assert venue.positions()[0].quantity == Decimal(3)

    record = engine.collect_fills(record.client_order_id, at=NOW)
    assert record.state == "FILLED"
    assert engine.reconcile(at=NOW).agreed


def test_declining_a_question_withdraws_rather_than_rejects() -> None:
    """Nothing was refused by the venue; the order was withdrawn before it
    existed. Recording that as a rejection would misattribute it."""
    engine, venue = _engine(ask_question="Are you sure?")
    record = engine.place(_intent())
    record = engine.confirm(
        record.client_order_id, reply_id="r-x", accept=False, at=NOW
    )
    assert record.state == "CANCELLED"
    assert record.reject_reason == ""
    assert venue.positions() == ()


def test_confirming_an_order_that_asked_nothing_is_refused() -> None:
    engine, _ = _engine()
    record = engine.place(_intent())
    with pytest.raises(ExecutionError, match="not awaiting confirmation"):
        engine.confirm(record.client_order_id, reply_id="r-x", accept=True, at=NOW)


def test_an_unconfirmed_order_can_still_be_lost() -> None:
    """A question can go unanswered and contact can be lost while it is
    outstanding, so AWAITING_CONFIRMATION must reach UNKNOWN."""
    assert can_advance("AWAITING_CONFIRMATION", "UNKNOWN")
    assert not can_advance("AWAITING_CONFIRMATION", "FILLED")
    assert not can_advance("AWAITING_CONFIRMATION", "PARTIALLY_FILLED")


NON_INSTRUCTION_FIELDS = frozenset({"note"})
"""Fields that are commentary rather than instruction, and so are
deliberately outside the idempotency key."""


def test_every_instruction_field_is_inside_the_idempotency_key() -> None:
    """**A structural guard, because enumerating cases missed one.**

    P403 added three fields to `OrderIntent` and the first draft left them
    out of the hash, so a GTC order and an IOC order shared a key and a
    resubmission would have been silently suppressed. Three hand-written
    tests would have caught those three; this catches the next one.

    Each field is perturbed and the id must change. A field that can be
    altered without changing the key is either commentary - in which case
    it belongs in the exclusion set above, deliberately and visibly - or
    an idempotency bug.
    """
    base = _intent()
    baseline = client_order_id(base)

    # Built with explicit `replace` calls rather than a kwargs splat so
    # that coupled fields (a LIMIT order needs a limit price) stay valid.
    perturbed: list[tuple[str, OrderIntent]] = [
        ("correlation_id", replace(base, correlation_id="corr-2")),
        ("instrument", replace(base, instrument="NQ")),
        ("side", replace(base, side="SELL")),
        ("quantity", replace(base, quantity=Decimal(4))),
        (
            "order_type",
            replace(base, order_type="LIMIT", limit_price=Decimal(100)),
        ),
        (
            "limit_price",
            replace(base, order_type="LIMIT", limit_price=Decimal(101)),
        ),
        ("stop_price", replace(base, stop_price=Decimal(90))),
        ("created_at", replace(base, created_at=datetime(2026, 9, 21, 15, tzinfo=UTC))),
        ("account", replace(base, account="acct-2")),
        ("venue", replace(base, venue="other")),
        ("time_in_force", replace(base, time_in_force="GTC")),
        ("position_effect", replace(base, position_effect="REDUCE_ONLY")),
        ("automated", replace(base, automated=False)),
        ("note", replace(base, note="commentary")),
    ]

    covered = {name for name, _ in perturbed}
    declared = {f.name for f in fields(OrderIntent)}
    assert covered == declared, (
        "OrderIntent gained or lost a field; decide explicitly whether it "
        f"belongs in the idempotency key. Uncovered: {declared - covered}"
    )

    for name, changed in perturbed:
        altered = client_order_id(changed)
        if name in NON_INSTRUCTION_FIELDS:
            assert altered == baseline, f"{name} must not change the key"
        else:
            assert (
                altered != baseline
            ), f"{name} changes the instruction but not the key"


def test_a_venue_can_ask_more_than_one_question() -> None:
    """**IBKR's documentation says to keep answering** until no further
    warnings defer the client to the reply endpoint. A machine that
    forbade the self-transition would deadlock on the second warning.
    """
    engine, venue = _engine(
        ask_question="Confirm order size?", questions_before_accepting=2
    )
    record = engine.place(_intent())
    assert record.state == "AWAITING_CONFIRMATION"

    record = engine.confirm(record.client_order_id, reply_id="r-1", accept=True, at=NOW)
    assert record.state == "AWAITING_CONFIRMATION", "second warning must be legal"

    record = engine.confirm(record.client_order_id, reply_id="r-2", accept=True, at=NOW)
    assert record.state == "ACKNOWLEDGED"
    assert venue.positions()[0].quantity == Decimal(3)
