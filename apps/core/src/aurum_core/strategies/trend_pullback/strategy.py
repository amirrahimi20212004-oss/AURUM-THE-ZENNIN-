"""`TrendPullbackStrategy` — DOC-14's rules implemented exactly as
written (§5-§9), including its still-open items (§15: OD-1..OD-6),
ahead of the §16 approval checklist being signed (Milestone 5 task's
explicit research-only-implementation instruction; see docs/14's
amended header). Nothing below tunes, resolves, or silently
strengthens an open decision to make implementation easier — every
place this module makes an implementation choice DOC-14 itself leaves
open is commented at that exact spot.

A pure function of `(MarketView, regime, config)` (DOC-14 §12): reads
only `context.market_view` (raw candles — see `rules.py`'s docstring
for why swing/leg detection lives there rather than in the Feature
Engine), `context.feature_view` (for `atr`/`ema_close_1h`, the two
*real-time* quantities the Feature Engine does own), `context.
regime_record` (never computes a regime itself), and
`context.parameters` (DOC-14 §11's resolved FP-11xx values — never
reads the registry directly, see `parameters.py`). It never sizes a
position, never publishes, never talks to Risk — it returns exactly one
`SetupCandidate` or `NoTrade`, nothing else.

`activation_state` is permanently `"research_only"` for this strategy
version, driven entirely by `registry.strategy_state_events` (never a
flag this class reads) — see `pipeline.strategy_bootstrap` and
`pipeline.eligibility`'s "`NOT_LIVE_ELIGIBLE`" gate for the *structural*
reason it can never trade live regardless of what this file computes:
B-06 (regime thresholds) is open, so `intelligence.RegimeEngine.
classify()` always returns `"uncertain"` in a real pipeline run, and
`"uncertain"` is never in `supported_regimes` below — R-01 fails on
every live evaluation by construction, independent of the
`activation_state` gate. Both mechanisms fail closed for the same
reason; neither depends on the other.
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.strategies.framework import (
    Direction,
    NoTrade,
    SetupCandidate,
    StrategyContext,
)
from aurum_core.strategies.trend_pullback import parameters as p
from aurum_core.strategies.trend_pullback.rules import (
    compute_pullback_depth,
    identify_impulse_leg,
)

STRATEGY_ID = "trend_pullback"
STRATEGY_VERSION = "0.1.0-research"
"""Mirrors docs/14's own `0.1.0-PROPOSED` spec version — `-research`
marks this as the Milestone 5 research-only implementation, never a
live-approved build (spec version only becomes `1.0.0` once docs/14 §16
is fully signed, which has not happened)."""

_ENTRY_VALIDITY = timedelta(minutes=5)
"""How long a just-triggered candidate stays fresh before
`pipeline.validation`'s staleness check rejects it — DOC-14 does not
specify this (M-01 only says no *in-trade* management); one 5m candle
is this research implementation's own default, not a DOC-14 rule."""

_REGIME_TO_DIRECTION: dict[str, Direction] = {
    "bull_trend": "long",
    "bear_trend": "short",
}
"""DOC-14 §3's `R-01`, in ADR-0002's adopted ten-regime taxonomy.

DOC-14 §3 originally used the legacy `"bullish_trend"`/`"bearish_trend"`
labels, so this mapping existed to reconcile them; the Milestone 72
DOC-13 retrofit corrected §3 to the canonical `"bull_trend"`/
`"bear_trend"` spellings this dict has always used, making the two
consistent. The mapping itself is unchanged — it was never a rule
change, only the taxonomy's own spelling of one."""

_REQUIRED_ATR_FEATURE = ("atr", "v1")
_REQUIRED_EMA_FEATURE = ("ema_close_1h", "v2")


def _decimal_param(context: StrategyContext, parameter_id: str) -> Decimal:
    return context.parameters[parameter_id].to_decimal()


def _int_param(context: StrategyContext, parameter_id: str) -> int:
    return int(_decimal_param(context, parameter_id))


@dataclass(frozen=True, slots=True, kw_only=True)
class TrendPullbackStrategy:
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
        # reasons.
        if context.regime_record is None:
            return no_trade("R-01", "REGIME_UNAVAILABLE")
        direction = _REGIME_TO_DIRECTION.get(context.regime_record.regime)
        if direction is None:
            return no_trade("R-01", "REGIME_INCOMPATIBLE")

        # C-05/C-06: real-time ATR, from the Feature Engine — never
        # computed here (see rules.py's docstring for the one narrow,
        # explicitly-scoped exception to this, used only for L-02).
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

        # C-02: last closed 1h close vs EMA — both real-time, Feature
        # Engine/MarketView-served quantities.
        ema_served = context.feature_view.feature(
            feature_id=_REQUIRED_EMA_FEATURE[0],
            version=_REQUIRED_EMA_FEATURE[1],
            instrument=context.instrument,
        )
        if (
            ema_served is None
            or ema_served.entry.status != "OK"
            or not isinstance(ema_served.entry.value, DecimalValue)
        ):
            return no_trade("C-06", "EMA_UNAVAILABLE")
        ema_value = ema_served.entry.value.to_decimal()

        hourly_candles = context.market_view.candles(
            instrument=context.instrument,
            timeframe="1h",
            start=context.evaluation_time - timedelta(hours=1),
        )
        if not hourly_candles:
            return no_trade("C-06", "HOURLY_CANDLE_UNAVAILABLE")
        last_hourly_close = Decimal(hourly_candles[-1].close.as_decimal_string())
        ema_aligned = (
            last_hourly_close > ema_value
            if direction == "long"
            else last_hourly_close < ema_value
        )
        if not ema_aligned:
            return no_trade("C-02", "TREND_FILTER_FAILED")

        k = _int_param(context, p.K_ID)
        leg_lookback = _int_param(context, p.LEG_LOOKBACK_ID)
        leg_min_atr = _decimal_param(context, p.LEG_MIN_ATR_ID)
        atr_period = p.ATR_PERIOD_FOR_LEG_QUALIFICATION

        # DOC-14 §4's own lookback formula: leg_lookback + swing
        # confirmation lag `k`. `atr_period` here is the Feature
        # Engine's own `intelligence.engine.ATR_PERIOD_PARAMETER_ID`
        # (`FP-0002`) — see parameters.py's docstring for why this
        # strategy does not register a second, independent copy of it.
        primary_window = context.market_view.candles(
            instrument=context.instrument,
            timeframe="5m",
            start=context.evaluation_time
            - timedelta(minutes=5 * (leg_lookback + k + atr_period + 1)),
        )
        leg = identify_impulse_leg(
            primary_window,
            direction=direction,
            k=k,
            leg_lookback=leg_lookback,
            leg_min_atr=leg_min_atr,
            atr_period=atr_period,
        )
        if leg is None:
            return no_trade("L-01", "NO_QUALIFIED_IMPULSE_LEG")

        pullback = compute_pullback_depth(primary_window, leg=leg)
        if pullback is None:
            return no_trade("C-03", "NO_PULLBACK_FORMED")

        current_candle = primary_window[-1]
        current_close = Decimal(current_candle.close.as_decimal_string())

        inval_ratio = _decimal_param(context, p.INVAL_RATIO_ID)
        if pullback.depth_ratio >= inval_ratio:
            return no_trade("I-01", "INVALIDATED_DEPTH_EXCEEDED")
        # I-02: kept as an explicit, independent check for DOC-14 fidelity
        # even though it is provably unreachable under this module's
        # `L_pb` definition (`compute_pullback_depth`'s minimum low over
        # *all* candles since B): `close <= low`, so a candle whose close
        # is past the leg origin has a low past it too, which makes
        # `L_pb` past it too, which drives `depth_ratio` above 1.0 —
        # always >= any `inval_ratio` <= 1.0 (DOC-14 §11's own max) — so
        # I-01 always fires first. A future, less-simplified pullback
        # tracking implementation (e.g. one that could recover from a
        # deeper prior low without `L_pb` including it) could make this
        # independently reachable; left in place rather than deleted so
        # that possibility isn't silently foreclosed.
        broke_leg_origin = (
            current_close < leg.start.price
            if direction == "long"
            else current_close > leg.start.price
        )
        if broke_leg_origin:
            return no_trade("I-02", "INVALIDATED_BROKE_LEG_ORIGIN")

        r_min = _decimal_param(context, p.R_MIN_ID)
        r_max = _decimal_param(context, p.R_MAX_ID)
        if pullback.depth_ratio < r_min:
            return no_trade("C-03", "PULLBACK_TOO_SHALLOW")
        if pullback.depth_ratio > r_max:
            return no_trade("C-03", "PULLBACK_TOO_DEEP")

        # C-04: trigger. Evaluated against the *already-closed* current
        # candle — DOC-14 §15 OD-1 (entry mechanism) is still open, so
        # this research implementation checks the trigger on confirmed
        # closes only, never a synthetic intra-candle fill.
        deepest_candle = next(
            c for c in primary_window if c.candle_id == pullback.deepest_candle_id
        )
        previous_candle = primary_window[-2]
        deepest_high = Decimal(deepest_candle.high.as_decimal_string())
        deepest_low = Decimal(deepest_candle.low.as_decimal_string())
        previous_high = Decimal(previous_candle.high.as_decimal_string())
        previous_low = Decimal(previous_candle.low.as_decimal_string())

        if direction == "long":
            triggered = current_close > deepest_high and current_close > previous_high
            reference_level = max(deepest_high, previous_high)
        else:
            triggered = current_close < deepest_low and current_close < previous_low
            reference_level = min(deepest_low, previous_low)

        if not triggered:
            # I-05: trigger expiry, simplified (research-only) to a
            # candle count since the deepest pullback candle, rather
            # than DOC-14 §6's full historical TRIGGER_ARMED-duration
            # state machine (this strategy recomputes fresh every call,
            # P-01 — it never remembers when TRIGGER_ARMED began).
            trigger_expiry = _int_param(context, p.TRIGGER_EXPIRY_ID)
            candles_since_deepest = len(primary_window) - 1 - pullback.deepest_index
            if candles_since_deepest > trigger_expiry:
                return no_trade("I-05", "TRIGGER_EXPIRED")
            return no_trade("C-04", "AWAITING_TRIGGER")

        entry_buffer_atr = _decimal_param(context, p.ENTRY_BUFFER_ATR_ID)
        stop_buffer_atr = _decimal_param(context, p.STOP_BUFFER_ATR_ID)
        target_r = _decimal_param(context, p.TARGET_R_ID)
        min_rr = _decimal_param(context, p.MIN_RR_ID)

        if direction == "long":
            entry = reference_level + entry_buffer_atr * atr_value
            stop = pullback.deepest_price - stop_buffer_atr * atr_value
        else:
            entry = reference_level - entry_buffer_atr * atr_value
            stop = pullback.deepest_price + stop_buffer_atr * atr_value

        risk = abs(entry - stop)
        if risk <= 0:
            return no_trade("C-07", "DEGENERATE_GEOMETRY")
        target = (
            entry + target_r * risk if direction == "long" else entry - target_r * risk
        )

        if target_r < min_rr:
            return no_trade("C-07", "BELOW_MINIMUM_REWARD_RISK")

        rule_trace = (
            "R-01",
            "C-02",
            "L-01",
            "L-02",
            "L-03",
            "C-03",
            "C-04",
            "C-05",
            "C-06",
            "C-07",
        )
        source_candle_ids = (
            leg.start.candle_id,
            leg.end.candle_id,
            pullback.deepest_candle_id,
        )

        return SetupCandidate(
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            direction=direction,
            entry_type="stop",
            entry_price=DecimalValue.from_decimal(entry, scale=4),
            stop_price=DecimalValue.from_decimal(stop, scale=4),
            target_price=DecimalValue.from_decimal(target, scale=4),
            entry_valid_until=context.evaluation_time + _ENTRY_VALIDITY,
            trigger_candle_id=current_candle.candle_id,
            source_candle_ids=source_candle_ids,
            rule_trace=rule_trace,
            parameters_used=tuple(spec.parameter_id for spec in p.PARAMETER_SPECS),
            regime_record_ref=context.regime_record.classification_ref,
            feature_vector_ref=context.regime_record.feature_vector_ref,
            evaluation_time=context.evaluation_time,
        )
