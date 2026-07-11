"""`FailedBreakoutStrategy` — DOC-24's rules implemented exactly as
written (§5-§9), including its still-open items (§15: OD-1..OD-6), as a
**research-only** implementation ahead of the §16 approval checklist
being signed (Milestone 6 task's explicit instruction — the identical
posture Milestone 5 established for `TrendPullbackStrategy`). Nothing
below tunes, resolves, or silently strengthens an open decision to make
implementation easier.

A pure function of `(MarketView, regime, config)` (DOC-24 §12): reads
only `context.market_view` (raw candles — see `rules.py`'s docstring for
why level/sweep/retest detection lives there rather than in the Feature
Engine), `context.feature_view` (for `atr`, the one *real-time*
quantity the Feature Engine owns that this strategy consumes),
`context.regime_record` (never computes a regime itself), and
`context.parameters` (DOC-24 §11's resolved FP-12xx values — never
reads the registry directly, see `parameters.py`). It never sizes a
position, never publishes, never talks to Risk — it returns exactly one
`SetupCandidate` or `NoTrade`, nothing else.

`activation_state` is permanently `"research_only"` for this strategy
version (`pipeline.strategy_bootstrap`, `pipeline.eligibility`'s
`NOT_LIVE_ELIGIBLE` gate) — and, independently, `intelligence.
RegimeEngine.classify()` always returns `"uncertain"` (B-06 open), which
is outside `supported_regimes` below (`balanced_range`/`compression`),
so R-01 fails on every live evaluation by construction too. Both
mechanisms fail closed for the same reason; neither depends on the
other — the identical two-independent-gates design DOC-14/Milestone 5
established.
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.strategies.failed_breakout import parameters as p
from aurum_core.strategies.failed_breakout.rules import (
    SWEEP_CYCLE_STATE_PROGRESS,
    SweepCycleOutcome,
    evaluate_sweep_cycle,
)
from aurum_core.strategies.framework import (
    Direction,
    NoTrade,
    SetupCandidate,
    StrategyContext,
)

STRATEGY_ID = "failed_breakout"
STRATEGY_VERSION = "0.1.0-research"
"""Mirrors docs/24's own `0.1.0-PROPOSED` spec version — `-research`
marks this as the Milestone 6 research-only implementation, never a
live-approved build (spec version only becomes `1.0.0` once docs/24 §16
is fully signed, which has not happened)."""

_ENTRY_VALIDITY = timedelta(minutes=5)
"""How long a just-triggered candidate stays fresh before
`pipeline.validation`'s staleness check rejects it — identical
convention and duration to `TrendPullbackStrategy`'s own
`_ENTRY_VALIDITY`; DOC-24 does not specify this either."""

_REGIME_TO_DIRECTION: dict[str, tuple[Direction, ...]] = {
    "balanced_range": ("long", "short"),
    "compression": ("long", "short"),
}
"""DOC-24 §3: both directions are permitted in either compatible
regime (unlike Trend Pullback, where each trend regime licenses exactly
one direction) — a range-boundary reversal can fire from either side of
the range."""

_REQUIRED_ATR_FEATURE = ("atr", "v1")


def _decimal_param(context: StrategyContext, parameter_id: str) -> Decimal:
    return context.parameters[parameter_id].to_decimal()


def _int_param(context: StrategyContext, parameter_id: str) -> int:
    return int(_decimal_param(context, parameter_id))


@dataclass(frozen=True, slots=True, kw_only=True)
class FailedBreakoutStrategy:
    strategy_id: str = STRATEGY_ID
    strategy_version: str = STRATEGY_VERSION

    def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade:
        def no_trade(*reason_codes: str) -> NoTrade:
            return NoTrade(
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
                reason_codes=reason_codes,
                evaluation_time=context.evaluation_time,
            )

        # R-01: regime compatibility. `context.regime_record` is `None`
        # only when nothing has ever been classified yet (distinct from
        # a real "uncertain" record) — both are "no trade," different
        # reasons, identical convention to TrendPullbackStrategy's R-01.
        if context.regime_record is None:
            return no_trade("R-01", "REGIME_UNAVAILABLE")
        allowed_directions = _REGIME_TO_DIRECTION.get(context.regime_record.regime)
        if allowed_directions is None:
            return no_trade("R-01", "REGIME_INCOMPATIBLE")

        # C-05/C-06: real-time ATR, from the Feature Engine — never
        # computed here.
        atr_served = context.feature_view.feature(
            feature_id=_REQUIRED_ATR_FEATURE[0],
            version=_REQUIRED_ATR_FEATURE[1],
            instrument=context.instrument,
        )
        if (
            atr_served is None
            or atr_served.entry.status != "OK"
            or not isinstance(atr_served.entry.value, DecimalValue)
        ):
            return no_trade("C-06", "ATR_UNAVAILABLE")
        atr_value = atr_served.entry.value.to_decimal()

        atr_floor = _decimal_param(context, p.ATR_FLOOR_ID)
        if atr_value < atr_floor:
            return no_trade("C-05", "ATR_BELOW_FLOOR")

        k = _int_param(context, p.K_ID)
        level_lookback = _int_param(context, p.LEVEL_LOOKBACK_ID)
        min_sweep_atr = _decimal_param(context, p.MIN_SWEEP_ATR_ID)
        max_sweep_atr = _decimal_param(context, p.MAX_SWEEP_ATR_ID)
        sweep_timeout = _int_param(context, p.SWEEP_TIMEOUT_ID)
        retest_window = _int_param(context, p.RETEST_WINDOW_ID)
        retest_proximity_atr = _decimal_param(context, p.RETEST_PROXIMITY_ATR_ID)
        trigger_expiry = _int_param(context, p.TRIGGER_EXPIRY_ID)

        # DOC-24 §4's own lookback formula, mirroring DOC-14's.
        primary_window = context.market_view.candles(
            instrument=context.instrument,
            timeframe="5m",
            start=context.evaluation_time
            - timedelta(
                minutes=5
                * (
                    level_lookback
                    + k
                    + p.ATR_PERIOD_FOR_LEVEL_QUALIFICATION
                    + 1
                    + 288  # 1 full UTC day of 5m candles, for D-01
                )
            ),
        )
        if len(primary_window) < 2:
            return no_trade("C-06", "INSUFFICIENT_DATA")

        # Both directions are eligible in either compatible regime
        # (DOC-24 §3), unlike Trend Pullback where regime pins exactly
        # one direction — evaluate both and report whichever progressed
        # further through DOC-24 §6's state machine
        # (`SWEEP_CYCLE_STATE_PROGRESS`), never just whichever direction
        # happened to be tried first: a direction that reached
        # `awaiting_trigger` is a materially more informative NoTrade
        # reason than one that never found an eligible level at all.
        # Ties (identical progress) keep the first-evaluated direction —
        # `allowed_directions` is always `("long", "short")`, never
        # re-ordered at runtime.
        best: tuple[Direction, SweepCycleOutcome] | None = None
        for direction in allowed_directions:
            outcome = evaluate_sweep_cycle(
                primary_window,
                direction=direction,
                k=k,
                level_lookback=level_lookback,
                min_sweep_atr=min_sweep_atr,
                max_sweep_atr=max_sweep_atr,
                sweep_timeout=sweep_timeout,
                retest_window=retest_window,
                retest_proximity_atr=retest_proximity_atr,
                trigger_expiry=trigger_expiry,
                atr=atr_value,
            )
            if outcome.state == "triggered":
                best = (direction, outcome)
                break
            if best is None or (
                SWEEP_CYCLE_STATE_PROGRESS[outcome.state]
                > SWEEP_CYCLE_STATE_PROGRESS[best[1].state]
            ):
                best = (direction, outcome)

        assert best is not None
        direction, outcome = best
        if outcome.state != "triggered":
            return no_trade(*outcome.reason_codes)

        assert outcome.level is not None
        assert outcome.sweep_extreme is not None
        assert outcome.sweep_extreme_candle_id is not None
        assert outcome.rejection_candle_id is not None
        assert outcome.retest_candle_id is not None
        assert outcome.trigger_candle_id is not None

        entry_buffer_atr = _decimal_param(context, p.ENTRY_BUFFER_ATR_ID)
        stop_buffer_atr = _decimal_param(context, p.STOP_BUFFER_ATR_ID)
        target_r = _decimal_param(context, p.TARGET_R_ID)
        min_rr = _decimal_param(context, p.MIN_RR_ID)

        current_candle = primary_window[-1]
        current_close = Decimal(current_candle.close.as_decimal_string())

        if direction == "short":
            entry = current_close - entry_buffer_atr * atr_value
            stop = outcome.sweep_extreme + stop_buffer_atr * atr_value
            risk = stop - entry
            target = entry - target_r * risk
        else:
            entry = current_close + entry_buffer_atr * atr_value
            stop = outcome.sweep_extreme - stop_buffer_atr * atr_value
            risk = entry - stop
            target = entry + target_r * risk

        if risk <= 0:
            return no_trade("C-07", "DEGENERATE_GEOMETRY")
        if target_r < min_rr:
            return no_trade("C-07", "BELOW_MINIMUM_REWARD_RISK")

        rule_trace = (
            "R-01",
            "C-02",
            "SW-01",
            "SW-02",
            "SW-03",
            "RJ-01",
            "RT-01",
            "TR-01",
            "C-05",
            "C-06",
            "C-07",
        )
        source_candle_ids = (
            outcome.level.source_candle_id,
            outcome.sweep_extreme_candle_id,
            outcome.rejection_candle_id,
            outcome.retest_candle_id,
            outcome.trigger_candle_id,
        )

        return SetupCandidate(
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            direction=direction,
            entry_type="market",
            entry_price=DecimalValue.from_decimal(entry, scale=4),
            stop_price=DecimalValue.from_decimal(stop, scale=4),
            target_price=DecimalValue.from_decimal(target, scale=4),
            entry_valid_until=context.evaluation_time + _ENTRY_VALIDITY,
            trigger_candle_id=outcome.trigger_candle_id,
            source_candle_ids=source_candle_ids,
            rule_trace=rule_trace,
            parameters_used=tuple(spec.parameter_id for spec in p.PARAMETER_SPECS),
            regime_record_ref=context.regime_record.classification_ref,
            feature_vector_ref=context.regime_record.feature_vector_ref,
            evaluation_time=context.evaluation_time,
        )
