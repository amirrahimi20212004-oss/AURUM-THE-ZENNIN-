"""Strategy Registry tests (Milestone 5): `register_strategy` (idempotent
catalogue insert), `record_strategy_state_event` (append-only operational
status), `get_latest_strategy_state` (latest-wins), and enum validation.
Requires a real Postgres with migrations applied.
"""

from typing import Any
from uuid import uuid4

import pytest

from aurum_core.registry import (
    get_latest_strategy_state,
    get_strategy,
    list_strategies,
    record_strategy_state_event,
    register_strategy,
)

_KWARGS: dict[str, Any] = {
    "implementation_status": "implemented",
    "supported_regimes": ["bull_trend", "bear_trend"],
    "prohibited_regimes": ["uncertain"],
    "supported_sessions": [],
    "required_features": ["atr", "ema_close_1h"],
    "required_market_context": ["regime_record"],
    "required_news_context": [],
}


def _strategy_id() -> str:
    return f"registry-test-strategy-{uuid4().hex[:12]}"


def test_register_strategy_is_idempotent_on_natural_key() -> None:
    strategy_id = _strategy_id()
    first_id = register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    second_id = register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    assert first_id == second_id


def test_register_strategy_rejects_invalid_implementation_status() -> None:
    strategy_id = _strategy_id()
    bad_kwargs = dict(_KWARGS)
    bad_kwargs["implementation_status"] = "made_up_status"
    with pytest.raises(ValueError, match="implementation_status"):
        register_strategy(strategy_id=strategy_id, version="v1", **bad_kwargs)


def test_get_strategy_returns_registered_fields() -> None:
    strategy_id = _strategy_id()
    register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    row = get_strategy(strategy_id=strategy_id, version="v1")
    assert row["strategy_id"] == strategy_id
    assert row["implementation_status"] == "implemented"
    assert row["supported_regimes"] == ["bull_trend", "bear_trend"]
    assert row["required_features"] == ["atr", "ema_close_1h"]


def test_get_strategy_raises_lookup_error_when_unregistered() -> None:
    with pytest.raises(LookupError):
        get_strategy(strategy_id=_strategy_id(), version="v1")


def test_list_strategies_includes_a_freshly_registered_entry() -> None:
    strategy_id = _strategy_id()
    register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    rows = list_strategies()
    assert any(row["strategy_id"] == strategy_id for row in rows)


def test_record_strategy_state_event_requires_prior_registration() -> None:
    with pytest.raises(LookupError):
        record_strategy_state_event(
            strategy_id=_strategy_id(),
            version="v1",
            validation_status="not_yet_validated",
            research_status="not_yet_researched",
            health_state="healthy",
            activation_state="unavailable",
            note="should fail",
        )


def test_record_strategy_state_event_rejects_invalid_enum_value() -> None:
    strategy_id = _strategy_id()
    register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    with pytest.raises(ValueError, match="health_state"):
        record_strategy_state_event(
            strategy_id=strategy_id,
            version="v1",
            validation_status="not_yet_validated",
            research_status="not_yet_researched",
            health_state="made_up_health",
            activation_state="unavailable",
            note="bad health_state",
        )


def test_get_latest_strategy_state_is_none_before_any_event() -> None:
    strategy_id = _strategy_id()
    register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    assert get_latest_strategy_state(strategy_id=strategy_id, version="v1") is None


def test_get_latest_strategy_state_returns_the_most_recent_event() -> None:
    strategy_id = _strategy_id()
    register_strategy(strategy_id=strategy_id, version="v1", **_KWARGS)
    record_strategy_state_event(
        strategy_id=strategy_id,
        version="v1",
        validation_status="not_yet_validated",
        research_status="not_yet_researched",
        health_state="healthy",
        activation_state="research_only",
        note="first",
    )
    record_strategy_state_event(
        strategy_id=strategy_id,
        version="v1",
        validation_status="insufficient_evidence",
        research_status="insufficient_evidence",
        health_state="watch",
        activation_state="research_only",
        note="second, latest",
    )
    state = get_latest_strategy_state(strategy_id=strategy_id, version="v1")
    assert state is not None
    assert state["note"] == "second, latest"
    assert state["health_state"] == "watch"
    assert state["validation_status"] == "insufficient_evidence"
