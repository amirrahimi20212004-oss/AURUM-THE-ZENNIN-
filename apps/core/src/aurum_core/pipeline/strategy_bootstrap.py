"""Strategy Registry + parameter bootstrap for the four Milestone 5
strategy families. Lives in `pipeline` (never in `strategies`) because
registering `registry.parameters`/`registry.strategy_registrations`
rows requires importing `registry`, and `strategies.trend_pullback`
deliberately does not (its own `parameters.py` docstring: "a strategy
never reads a registry parameter directly, only through
`StrategyContext.parameters`").

Mirrors `intelligence.engine.bootstrap_feature_registry()`'s pattern:
idempotent inserts, safe to call every process start (docs/02 P-06);
not a migration, catalogue data any environment can (re-)seed
identically.
"""

from collections.abc import Mapping

from aurum_contracts import DecimalValue

from aurum_core.registry import (
    ensure_parameter,
    get_parameter_value,
    record_strategy_state_event,
    register_parameter_version,
    register_strategy,
)
from aurum_core.strategies.failed_breakout import (
    PARAMETER_SPECS as FAILED_BREAKOUT_PARAMETER_SPECS,
)
from aurum_core.strategies.failed_breakout import (
    PARAMETER_VERSION as FAILED_BREAKOUT_PARAMETER_VERSION,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_ID as FAILED_BREAKOUT_STRATEGY_ID,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_VERSION as FAILED_BREAKOUT_STRATEGY_VERSION,
)
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.framework import StrategyInterface
from aurum_core.strategies.opening_drive import (
    PARAMETER_SPECS as OPENING_DRIVE_PARAMETER_SPECS,
)
from aurum_core.strategies.opening_drive import (
    PARAMETER_VERSION as OPENING_DRIVE_PARAMETER_VERSION,
)
from aurum_core.strategies.opening_drive import (
    STRATEGY_ID as OPENING_DRIVE_STRATEGY_ID,
)
from aurum_core.strategies.opening_drive import (
    STRATEGY_VERSION as OPENING_DRIVE_STRATEGY_VERSION,
)
from aurum_core.strategies.opening_drive import OpeningDriveStrategy
from aurum_core.strategies.trend_pullback import (
    PARAMETER_SPECS,
    PARAMETER_VERSION,
    STRATEGY_ID,
    STRATEGY_VERSION,
    TrendPullbackStrategy,
)

_UNSPECIFIED_VERSION = "v0-no-spec"
"""The same "real, deliberate empty state" convention `intelligence.
regime.UNCONFIGURED_REGIME_CONFIG_VERSION` and `risk.reference.
NO_APPROVED_RISK_PROFILE_VERSION` use — for the strategy family that has
no spec document at all yet (docs/26 does not exist). `failed_breakout`
graduated out of this set in Milestone 6 (docs/24 now exists,
`implementation_status="implemented"` below); `opening_drive` graduated
out in Milestone 8 (docs/25 now exists, likewise `implemented`)."""

_UNIMPLEMENTED_STRATEGY_IDS = ("range_reversion",)


def bootstrap_trend_pullback_parameters() -> None:
    """Idempotently register DOC-14 §11's 12 `FP-11xx` parameters (see
    `strategies.trend_pullback.parameters` for why `atr_period`/
    `ema_period` are not among them) at their §11 defaults."""
    for spec in PARAMETER_SPECS:
        ensure_parameter(
            parameter_id=spec.parameter_id,
            display_alias=spec.display_alias,
            owner_module="strategies.trend_pullback",
            description=spec.description,
            unit=spec.unit,
            allowed_min=DecimalValue.from_str(spec.allowed_min),
            allowed_max=DecimalValue.from_str(spec.allowed_max),
        )
        register_parameter_version(
            parameter_id=spec.parameter_id,
            version=PARAMETER_VERSION,
            value=DecimalValue.from_str(spec.default),
            description=f"DOC-14 §11 default for {spec.display_alias}.",
        )


def resolve_trend_pullback_parameters() -> Mapping[str, DecimalValue]:
    """The resolved `FP-11xx -> value` mapping a `StrategyContext` needs
    — reads back exactly what `bootstrap_trend_pullback_parameters`
    registered, never a literal."""
    bootstrap_trend_pullback_parameters()
    return {
        spec.parameter_id: get_parameter_value(
            parameter_id=spec.parameter_id, version=PARAMETER_VERSION
        )
        for spec in PARAMETER_SPECS
    }


def bootstrap_failed_breakout_parameters() -> None:
    """Idempotently register DOC-24 §11's 14 `FP-12xx` parameters at
    their §11 defaults — the identical pattern
    `bootstrap_trend_pullback_parameters` established."""
    for spec in FAILED_BREAKOUT_PARAMETER_SPECS:
        ensure_parameter(
            parameter_id=spec.parameter_id,
            display_alias=spec.display_alias,
            owner_module="strategies.failed_breakout",
            description=spec.description,
            unit=spec.unit,
            allowed_min=DecimalValue.from_str(spec.allowed_min),
            allowed_max=DecimalValue.from_str(spec.allowed_max),
        )
        register_parameter_version(
            parameter_id=spec.parameter_id,
            version=FAILED_BREAKOUT_PARAMETER_VERSION,
            value=DecimalValue.from_str(spec.default),
            description=f"DOC-24 §11 default for {spec.display_alias}.",
        )


def resolve_failed_breakout_parameters() -> Mapping[str, DecimalValue]:
    """The resolved `FP-12xx -> value` mapping a `StrategyContext` needs
    — reads back exactly what `bootstrap_failed_breakout_parameters`
    registered, never a literal."""
    bootstrap_failed_breakout_parameters()
    return {
        spec.parameter_id: get_parameter_value(
            parameter_id=spec.parameter_id, version=FAILED_BREAKOUT_PARAMETER_VERSION
        )
        for spec in FAILED_BREAKOUT_PARAMETER_SPECS
    }


def bootstrap_opening_drive_parameters() -> None:
    """Idempotently register DOC-25 §11's 8 `FP-13xx` parameters at
    their §11 defaults — the identical pattern
    `bootstrap_trend_pullback_parameters`/`bootstrap_failed_breakout_
    parameters` both establish."""
    for spec in OPENING_DRIVE_PARAMETER_SPECS:
        ensure_parameter(
            parameter_id=spec.parameter_id,
            display_alias=spec.display_alias,
            owner_module="strategies.opening_drive",
            description=spec.description,
            unit=spec.unit,
            allowed_min=DecimalValue.from_str(spec.allowed_min),
            allowed_max=DecimalValue.from_str(spec.allowed_max),
        )
        register_parameter_version(
            parameter_id=spec.parameter_id,
            version=OPENING_DRIVE_PARAMETER_VERSION,
            value=DecimalValue.from_str(spec.default),
            description=f"DOC-25 §11 default for {spec.display_alias}.",
        )


def resolve_opening_drive_parameters() -> Mapping[str, DecimalValue]:
    """The resolved `FP-13xx -> value` mapping a `StrategyContext` needs
    — reads back exactly what `bootstrap_opening_drive_parameters`
    registered, never a literal."""
    bootstrap_opening_drive_parameters()
    return {
        spec.parameter_id: get_parameter_value(
            parameter_id=spec.parameter_id, version=OPENING_DRIVE_PARAMETER_VERSION
        )
        for spec in OPENING_DRIVE_PARAMETER_SPECS
    }


def bootstrap_strategy_registry() -> None:
    """Idempotently register all four strategy families. Trend Pullback
    (Milestone 5), Failed Breakout (Milestone 6), and Opening Drive
    (Milestone 8) have executable logic (`implementation_status=
    "implemented"`); the remaining family is catalogued honestly as
    `"not_implemented"`, `activation_state="unavailable"` — a real
    registry row, never a fabricated pass (task scope: "Do not create
    fake implementations")."""
    register_strategy(
        strategy_id=STRATEGY_ID,
        version=STRATEGY_VERSION,
        implementation_status="implemented",
        supported_regimes=["bull_trend", "bear_trend"],
        prohibited_regimes=[
            "uncertain",
            "balanced_range",
            "compression",
            "transition",
            "bull_expansion",
            "bear_expansion",
            "accumulation",
            "distribution",
        ],
        supported_sessions=[],
        required_features=["atr", "ema_close_1h"],
        required_market_context=["regime_record"],
        required_news_context=[],
    )
    record_strategy_state_event(
        strategy_id=STRATEGY_ID,
        version=STRATEGY_VERSION,
        validation_status="not_yet_validated",
        research_status="research_in_progress",
        health_state="healthy",
        activation_state="research_only",
        note=(
            "Milestone 5 research-only implementation of docs/14 (PROPOSED, "
            "§16 unsigned). Permanently research_only pending B-06/B-07."
        ),
    )
    register_strategy(
        strategy_id=FAILED_BREAKOUT_STRATEGY_ID,
        version=FAILED_BREAKOUT_STRATEGY_VERSION,
        implementation_status="implemented",
        supported_regimes=["balanced_range", "compression"],
        prohibited_regimes=[
            "uncertain",
            "bull_trend",
            "bear_trend",
            "transition",
            "bull_expansion",
            "bear_expansion",
            "accumulation",
            "distribution",
        ],
        supported_sessions=[],
        required_features=["atr"],
        required_market_context=["regime_record"],
        required_news_context=[],
    )
    record_strategy_state_event(
        strategy_id=FAILED_BREAKOUT_STRATEGY_ID,
        version=FAILED_BREAKOUT_STRATEGY_VERSION,
        validation_status="not_yet_validated",
        research_status="research_in_progress",
        health_state="healthy",
        activation_state="research_only",
        note=(
            "Milestone 6 research-only implementation of docs/24 (PROPOSED, "
            "§16 unsigned). Permanently research_only pending B-06/B-07."
        ),
    )
    register_strategy(
        strategy_id=OPENING_DRIVE_STRATEGY_ID,
        version=OPENING_DRIVE_STRATEGY_VERSION,
        implementation_status="implemented",
        supported_regimes=["bull_trend", "bear_trend"],
        prohibited_regimes=[
            "uncertain",
            "balanced_range",
            "compression",
            "transition",
            "bull_expansion",
            "bear_expansion",
            "accumulation",
            "distribution",
        ],
        supported_sessions=[],
        required_features=["atr"],
        required_market_context=["regime_record"],
        required_news_context=[],
    )
    record_strategy_state_event(
        strategy_id=OPENING_DRIVE_STRATEGY_ID,
        version=OPENING_DRIVE_STRATEGY_VERSION,
        validation_status="not_yet_validated",
        research_status="research_in_progress",
        health_state="healthy",
        activation_state="research_only",
        note=(
            "Milestone 8 research-only implementation of docs/25 (PROPOSED, "
            "§16 unsigned). Permanently research_only pending B-06/B-07. "
            "Shares bull_trend/bear_trend with trend_pullback by design "
            "(docs/25 §3, docs/17 §3.2) -- not regime-disjoint, unlike "
            "failed_breakout."
        ),
    )
    for strategy_id in _UNIMPLEMENTED_STRATEGY_IDS:
        register_strategy(
            strategy_id=strategy_id,
            version=_UNSPECIFIED_VERSION,
            implementation_status="not_implemented",
            supported_regimes=[],
            prohibited_regimes=[],
            supported_sessions=[],
            required_features=[],
            required_market_context=[],
            required_news_context=[],
        )
        record_strategy_state_event(
            strategy_id=strategy_id,
            version=_UNSPECIFIED_VERSION,
            validation_status="not_yet_validated",
            research_status="not_yet_researched",
            health_state="healthy",
            activation_state="unavailable",
            note="No spec document exists yet — registry entry only, no executable logic.",
        )


def build_strategy_registry() -> Mapping[str, StrategyInterface]:
    """The `UltronCoordinator(strategy_registry=...)` mapping — only
    strategies with real executable logic ever go in here; the remaining
    unimplemented family is registry-only (`bootstrap_strategy_
    registry`) and never appears in this mapping, so `enabled_strategies`
    can never accidentally invoke it (`coordinator.py`'s `KeyError`
    guard would fire first, loudly, instead)."""
    return {
        STRATEGY_ID: TrendPullbackStrategy(),
        FAILED_BREAKOUT_STRATEGY_ID: FailedBreakoutStrategy(),
        OPENING_DRIVE_STRATEGY_ID: OpeningDriveStrategy(),
    }
