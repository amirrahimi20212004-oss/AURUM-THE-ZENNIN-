"""`pipeline.strategy_bootstrap` persistence tests (Milestone 8): the
*real* production bootstrap functions — not a test-local re-
implementation — register Trend Pullback, Failed Breakout, and Opening
Drive correctly, idempotently, and `build_strategy_registry()` wires all
three real strategy instances. Requires a real Postgres with migrations
applied.
"""

import dataclasses
from decimal import Decimal

import pytest

from aurum_core.pipeline import (
    bootstrap_failed_breakout_parameters,
    bootstrap_opening_drive_parameters,
    bootstrap_strategy_registry,
    bootstrap_trend_pullback_parameters,
    build_strategy_registry,
    resolve_failed_breakout_parameters,
    resolve_opening_drive_parameters,
    resolve_trend_pullback_parameters,
)
from aurum_core.registry import (
    ParameterVersionConflictError,
    get_latest_strategy_state,
    get_parameter_value,
    get_strategy,
    list_strategies,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_ID as FB_STRATEGY_ID,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_VERSION as FB_STRATEGY_VERSION,
)
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.opening_drive import (
    STRATEGY_ID as OD_STRATEGY_ID,
)
from aurum_core.strategies.opening_drive import (
    STRATEGY_VERSION as OD_STRATEGY_VERSION,
)
from aurum_core.strategies.opening_drive import OpeningDriveStrategy
from aurum_core.strategies.trend_pullback import (
    PARAMETER_SPECS,
    PARAMETER_VERSION,
    TrendPullbackStrategy,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_ID as TP_STRATEGY_ID,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_VERSION as TP_STRATEGY_VERSION,
)


def test_bootstrap_strategy_registry_is_idempotent() -> None:
    bootstrap_strategy_registry()
    bootstrap_strategy_registry()  # second call must not raise or duplicate

    registered_ids = {row["strategy_id"] for row in list_strategies()}
    assert {
        TP_STRATEGY_ID,
        FB_STRATEGY_ID,
        OD_STRATEGY_ID,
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


def test_bootstrap_registers_opening_drive_as_implemented_research_only() -> None:
    bootstrap_strategy_registry()

    registration = get_strategy(strategy_id=OD_STRATEGY_ID, version=OD_STRATEGY_VERSION)
    assert registration["implementation_status"] == "implemented"
    assert registration["supported_regimes"] == ["bull_trend", "bear_trend"]

    state = get_latest_strategy_state(
        strategy_id=OD_STRATEGY_ID, version=OD_STRATEGY_VERSION
    )
    assert state is not None
    assert state["activation_state"] == "research_only"


def test_unimplemented_families_remain_not_implemented() -> None:
    bootstrap_strategy_registry()

    for strategy_id in ("range_reversion",):
        registration = get_strategy(strategy_id=strategy_id, version="v0-no-spec")
        assert registration["implementation_status"] == "not_implemented"
        state = get_latest_strategy_state(strategy_id=strategy_id, version="v0-no-spec")
        assert state is not None
        assert state["activation_state"] == "unavailable"


def test_build_strategy_registry_wires_all_three_real_strategies() -> None:
    registry = build_strategy_registry()
    assert set(registry) == {TP_STRATEGY_ID, FB_STRATEGY_ID, OD_STRATEGY_ID}
    assert isinstance(registry[TP_STRATEGY_ID], TrendPullbackStrategy)
    assert isinstance(registry[FB_STRATEGY_ID], FailedBreakoutStrategy)
    assert isinstance(registry[OD_STRATEGY_ID], OpeningDriveStrategy)
    # range_reversion is registry-only — never in this mapping, so an
    # `enabled_strategies` misconfiguration fails loudly (coordinator.
    # py's own KeyError guard) instead of silently invoking a strategy
    # with no executable logic.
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


def test_resolve_opening_drive_parameters_is_idempotent_and_complete() -> None:
    bootstrap_opening_drive_parameters()
    first = resolve_opening_drive_parameters()
    second = resolve_opening_drive_parameters()  # idempotent re-registration
    assert first.keys() == second.keys()
    assert {k: v.to_decimal() for k, v in first.items()} == {
        k: v.to_decimal() for k, v in second.items()
    }
    assert len(first) == 8


def test_resolve_trend_pullback_parameters_still_works_alongside_the_others() -> None:
    bootstrap_trend_pullback_parameters()
    bootstrap_failed_breakout_parameters()
    bootstrap_opening_drive_parameters()
    tp_params = resolve_trend_pullback_parameters()
    fb_params = resolve_failed_breakout_parameters()
    od_params = resolve_opening_drive_parameters()
    # Disjoint FP-id namespaces (FP-11xx vs FP-12xx vs FP-13xx) —
    # registering all three families never collides.
    assert set(tp_params).isdisjoint(set(fb_params))
    assert set(tp_params).isdisjoint(set(od_params))
    assert set(fb_params).isdisjoint(set(od_params))


def test_bootstrap_raises_when_a_spec_default_changes_without_a_version_bump(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The defect F6 exists to close, at its real call site.

    `bootstrap_trend_pullback_parameters` re-registers every DOC-14 §11
    default on each run under a fixed `PARAMETER_VERSION`. Before F6,
    editing a default without bumping that constant left the registry
    holding the old value while the code carried the new one — silently.
    It now fails loudly instead.
    """
    bootstrap_trend_pullback_parameters()  # establish the real §11 defaults
    spec = PARAMETER_SPECS[0]
    drifted = dataclasses.replace(
        spec, default=str(Decimal(spec.default) + Decimal("1"))
    )
    monkeypatch.setattr(
        "aurum_core.pipeline.strategy_bootstrap.PARAMETER_SPECS", (drifted,)
    )

    with pytest.raises(ParameterVersionConflictError, match="Register a new version"):
        bootstrap_trend_pullback_parameters()

    # Nothing was written: the registry still holds DOC-14 §11's own
    # default, and the remedy stays "bump PARAMETER_VERSION".
    assert get_parameter_value(
        parameter_id=spec.parameter_id, version=PARAMETER_VERSION
    ).to_decimal() == Decimal(spec.default)
