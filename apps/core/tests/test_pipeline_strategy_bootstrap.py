"""`pipeline.strategy_bootstrap` persistence tests (Milestone 6): the
*real* production bootstrap functions — not a test-local re-
implementation — register both Trend Pullback and Failed Breakout
correctly, idempotently, and `build_strategy_registry()` wires both
real strategy instances. Requires a real Postgres with migrations
applied.
"""

from aurum_core.pipeline import (
    bootstrap_failed_breakout_parameters,
    bootstrap_strategy_registry,
    bootstrap_trend_pullback_parameters,
    build_strategy_registry,
    resolve_failed_breakout_parameters,
    resolve_trend_pullback_parameters,
)
from aurum_core.registry import get_latest_strategy_state, get_strategy, list_strategies
from aurum_core.strategies.failed_breakout import (
    STRATEGY_ID as FB_STRATEGY_ID,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_VERSION as FB_STRATEGY_VERSION,
)
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.trend_pullback import (
    STRATEGY_ID as TP_STRATEGY_ID,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_VERSION as TP_STRATEGY_VERSION,
)
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy


def test_bootstrap_strategy_registry_is_idempotent() -> None:
    bootstrap_strategy_registry()
    bootstrap_strategy_registry()  # second call must not raise or duplicate

    registered_ids = {row["strategy_id"] for row in list_strategies()}
    assert {
        TP_STRATEGY_ID,
        FB_STRATEGY_ID,
        "opening_drive",
        "range_reversion",
    }.issubset(registered_ids)


def test_bootstrap_registers_failed_breakout_as_implemented_research_only() -> None:
    bootstrap_strategy_registry()

    registration = get_strategy(strategy_id=FB_STRATEGY_ID, version=FB_STRATEGY_VERSION)
    assert registration["implementation_status"] == "implemented"
    assert registration["supported_regimes"] == ["balanced_range", "compression"]

    state = get_latest_strategy_state(
        strategy_id=FB_STRATEGY_ID, version=FB_STRATEGY_VERSION
    )
    assert state is not None
    assert state["activation_state"] == "research_only"


def test_bootstrap_registers_trend_pullback_as_implemented_research_only() -> None:
    bootstrap_strategy_registry()

    registration = get_strategy(strategy_id=TP_STRATEGY_ID, version=TP_STRATEGY_VERSION)
    assert registration["implementation_status"] == "implemented"

    state = get_latest_strategy_state(
        strategy_id=TP_STRATEGY_ID, version=TP_STRATEGY_VERSION
    )
    assert state is not None
    assert state["activation_state"] == "research_only"


def test_unimplemented_families_remain_not_implemented() -> None:
    bootstrap_strategy_registry()

    for strategy_id in ("opening_drive", "range_reversion"):
        registration = get_strategy(strategy_id=strategy_id, version="v0-no-spec")
        assert registration["implementation_status"] == "not_implemented"
        state = get_latest_strategy_state(strategy_id=strategy_id, version="v0-no-spec")
        assert state is not None
        assert state["activation_state"] == "unavailable"


def test_build_strategy_registry_wires_both_real_strategies() -> None:
    registry = build_strategy_registry()
    assert set(registry) == {TP_STRATEGY_ID, FB_STRATEGY_ID}
    assert isinstance(registry[TP_STRATEGY_ID], TrendPullbackStrategy)
    assert isinstance(registry[FB_STRATEGY_ID], FailedBreakoutStrategy)
    # opening_drive/range_reversion are registry-only — never in this
    # mapping, so an `enabled_strategies` misconfiguration fails loudly
    # (coordinator.py's own KeyError guard) instead of silently invoking
    # a strategy with no executable logic.
    assert "opening_drive" not in registry
    assert "range_reversion" not in registry


def test_resolve_failed_breakout_parameters_is_idempotent_and_complete() -> None:
    bootstrap_failed_breakout_parameters()
    first = resolve_failed_breakout_parameters()
    second = resolve_failed_breakout_parameters()  # idempotent re-registration
    assert first.keys() == second.keys()
    assert {k: v.to_decimal() for k, v in first.items()} == {
        k: v.to_decimal() for k, v in second.items()
    }
    assert len(first) == 14


def test_resolve_trend_pullback_parameters_still_works_alongside_failed_breakout() -> (
    None
):
    bootstrap_trend_pullback_parameters()
    bootstrap_failed_breakout_parameters()
    tp_params = resolve_trend_pullback_parameters()
    fb_params = resolve_failed_breakout_parameters()
    # Disjoint FP-id namespaces (FP-11xx vs FP-12xx) — registering both
    # families never collides.
    assert set(tp_params).isdisjoint(set(fb_params))
