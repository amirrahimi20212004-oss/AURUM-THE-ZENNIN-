"""Test-only strategy fixtures exercising `StrategyInterface` end to
end without implementing a real trading strategy (B-07 remains open;
`strategies/trend_pullback` etc. stay `DO NOT IMPLEMENT` stubs). Not
importable from production code — same convention as
`marketdata_fake_adapter.py` (docs/02 P-11's synthetic-tagging spirit,
applied to strategy logic instead of market data).

Two fixtures, matching task scope item 11:
- `NullEffectStrategy`: a deterministic, zero-expected-edge rule (which
  half of each 5-minute block the evaluation instant falls in) — a
  "known no-effect fixture" for DOC-15 AC-15-6.
- `OverfitStrategy`: trades only at a hardcoded, "memorized" set of
  exact evaluation timestamps — the textbook overfitting signature
  (zero generalisation beyond the exact instants it was built from).

Milestone 5 makes `registry.strategy_registrations` a real gate
`pipeline.eligibility` checks before invoking any strategy — so any
test driving `UltronCoordinator`/`research.backtest` with one of these
fixtures must first call `ensure_fixture_strategy_registered` below
(idempotent; safe to call every test). Deliberately maximally
permissive (`activation_state="live_eligible"`, no regime/session/
feature restrictions): these fixtures exist to exercise the mechanical
pipeline, not to be gated by it.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.registry import record_strategy_state_event, register_strategy
from aurum_core.strategies.framework import (
    Direction,
    NoTrade,
    SetupCandidate,
    StrategyContext,
)

_LOOKBACK = timedelta(minutes=5)
_VALIDITY = timedelta(minutes=5)


def _current_close_decimal(context: StrategyContext) -> tuple[Decimal, str] | None:
    recent = context.market_view.candles(
        instrument=context.instrument,
        timeframe="5m",
        start=context.evaluation_time - _LOOKBACK,
    )
    if not recent:
        return None
    current = recent[-1]
    close = Decimal(current.close.mantissa).scaleb(-current.close.scale)
    return close, current.candle_id


@dataclass(frozen=True, slots=True, kw_only=True)
class NullEffectStrategy:
    strategy_id: str = "fixture-null-effect"
    strategy_version: str = "v1"
    distance_fraction: Decimal = Decimal("0.001")

    def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade:
        resolved = _current_close_decimal(context)
        if resolved is None:
            return NoTrade(
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
                reason_codes=("NO_CANDLE",),
                evaluation_time=context.evaluation_time,
            )
        close, candle_id = resolved

        # Alternates purely on which 5-minute block the clock is in —
        # by construction, unrelated to any actual price movement.
        direction: Direction = (
            "long" if (context.evaluation_time.minute // 5) % 2 == 0 else "short"
        )
        distance = close * self.distance_fraction
        if direction == "long":
            entry, stop, target = close, close - distance, close + distance
        else:
            entry, stop, target = close, close + distance, close - distance

        return SetupCandidate(
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            direction=direction,
            entry_type="market",
            entry_price=DecimalValue.from_decimal(entry, scale=4),
            stop_price=DecimalValue.from_decimal(stop, scale=4),
            target_price=DecimalValue.from_decimal(target, scale=4),
            entry_valid_until=context.evaluation_time + _VALIDITY,
            trigger_candle_id=candle_id,
            source_candle_ids=(candle_id,),
            rule_trace=("NULL_EFFECT_TIME_ALTERNATION",),
            parameters_used=(),
            regime_record_ref=None,
            feature_vector_ref=None,
            evaluation_time=context.evaluation_time,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class OverfitStrategy:
    """Trades only at `memorized_timestamps` — every other evaluation is
    `NoTrade`. Change the window by even one candle and it generalises
    to nothing (zero trades), which is exactly the signature parameter
    perturbation / robustness testing is meant to expose (docs/15 §5.3:
    "a cliff at a tuned value is a rejection signal")."""

    memorized_timestamps: frozenset[datetime]
    strategy_id: str = "fixture-overfit"
    strategy_version: str = "v1"
    distance_fraction: Decimal = Decimal("0.001")
    reward_multiple: Decimal = Decimal(
        "5"
    )  # implausibly generous — "memorized" the winning trades only

    def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade:
        if context.evaluation_time not in self.memorized_timestamps:
            return NoTrade(
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
                reason_codes=("NOT_A_MEMORIZED_TIMESTAMP",),
                evaluation_time=context.evaluation_time,
            )
        resolved = _current_close_decimal(context)
        if resolved is None:
            return NoTrade(
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
                reason_codes=("NO_CANDLE",),
                evaluation_time=context.evaluation_time,
            )
        close, candle_id = resolved
        distance = close * self.distance_fraction
        entry, stop, target = (
            close,
            close - distance,
            close + distance * self.reward_multiple,
        )

        return SetupCandidate(
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            direction="long",
            entry_type="market",
            entry_price=DecimalValue.from_decimal(entry, scale=4),
            stop_price=DecimalValue.from_decimal(stop, scale=4),
            target_price=DecimalValue.from_decimal(target, scale=4),
            entry_valid_until=context.evaluation_time + _VALIDITY,
            trigger_candle_id=candle_id,
            source_candle_ids=(candle_id,),
            rule_trace=("MEMORIZED_TIMESTAMP_MATCH",),
            parameters_used=(),
            regime_record_ref=None,
            feature_vector_ref=None,
            evaluation_time=context.evaluation_time,
        )


def ensure_fixture_strategy_registered(
    strategy_id: str, *, strategy_version: str = "v1"
) -> None:
    """Idempotently register a fixture strategy so `pipeline.eligibility`
    treats it as `eligible` — call before constructing any
    `UltronCoordinator`/`research.backtest` run that uses one of these
    fixtures. Maximally permissive: no regime/session/feature
    restrictions, `activation_state="live_eligible"` (there is no
    production capital behind a Python test object, so there is nothing
    for the live/research split to protect here)."""
    register_strategy(
        strategy_id=strategy_id,
        version=strategy_version,
        implementation_status="implemented",
        supported_regimes=[],
        prohibited_regimes=[],
        supported_sessions=[],
        required_features=[],
        required_market_context=[],
        required_news_context=[],
    )
    record_strategy_state_event(
        strategy_id=strategy_id,
        version=strategy_version,
        validation_status="validated",
        research_status="not_yet_researched",
        health_state="healthy",
        activation_state="live_eligible",
        note="test fixture — maximally permissive by construction",
    )
