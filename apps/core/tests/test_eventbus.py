"""Proves the in-process EventBus (docs/03 §3, §5.2) dispatches by exact
type, in order, synchronously, and propagates handler exceptions."""

import pytest

from aurum_core.common.eventbus import EventBus


class _EventA:
    pass


class _EventB:
    pass


def test_publish_dispatches_only_to_subscribers_of_the_exact_type() -> None:
    bus = EventBus()
    received_a: list[_EventA] = []
    received_b: list[_EventB] = []
    bus.subscribe(_EventA, received_a.append)
    bus.subscribe(_EventB, received_b.append)

    event = _EventA()
    bus.publish(event)

    assert received_a == [event]
    assert received_b == []


def test_publish_with_no_subscribers_is_a_no_op() -> None:
    bus = EventBus()
    bus.publish(_EventA())  # must not raise


def test_multiple_subscribers_are_called_in_subscription_order() -> None:
    bus = EventBus()
    call_order: list[str] = []
    bus.subscribe(_EventA, lambda _e: call_order.append("first"))
    bus.subscribe(_EventA, lambda _e: call_order.append("second"))

    bus.publish(_EventA())

    assert call_order == ["first", "second"]


def test_handler_exception_propagates_to_publish_caller() -> None:
    bus = EventBus()

    def _broken_handler(_event: _EventA) -> None:
        raise RuntimeError("handler failed")

    bus.subscribe(_EventA, _broken_handler)

    with pytest.raises(RuntimeError, match="handler failed"):
        bus.publish(_EventA())
