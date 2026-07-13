"""`OpeningDriveStrategy` — DOC-25's rules implemented exactly as written
(§5-§9), including its still-open items (§15: OD-1..OD-6), as a
**research-only** implementation ahead of the §16 approval checklist
being signed (Milestone 8 task's explicit instruction — the identical
posture Milestones 5 and 6 established for `TrendPullbackStrategy`/
`FailedBreakoutStrategy`). Nothing below tunes, resolves, or silently
strengthens an open decision to make implementation easier.

A pure function of `(MarketView, regime, config)` (DOC-25 §12): reads
only `context.market_view` (raw candles — see `rules.py`'s docstring for
why opening-window/opening-range detection lives there rather than in
the Feature Engine), `context.feature_view` (for `atr`, the one
*real-time* quantity the Feature Engine owns that this strategy
consumes), `context.regime_record` (never computes a regime itself), and
`context.parameters` (DOC-25 §11's resolved FP-13xx values — never reads
the registry directly, see `parameters.py`). It never sizes a position,
never publishes, never talks to Risk — it returns exactly one
`SetupCandidate` or `NoTrade`, nothing else.

`activation_state` is permanently `"research_only"` for this strategy
version (`pipeline.strategy_bootstrap`, `pipeline.eligibility`'s
`NOT_LIVE_ELIGIBLE` gate) — and, independently, `intelligence.
RegimeEngine.classify()` always returns `"uncertain"` (B-06 open), which
is outside `supported_regimes` below (`bull_trend`/`bear_trend`), so R-01
fails on every live evaluation by construction too. Both mechanisms fail
closed for the same reason; neither depends on the other — the identical
two-independent-gates design DOC-14/DOC-24 both establish.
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
from aurum_core.strategies.opening_drive import parameters as p
from aurum_core.strategies.opening_drive.rules import (
    OpeningDriveCycleOutcome,
    evaluate_opening_drive_cycle,
)

STRATEGY_ID = "opening_drive"
STRATEGY_VERSION = "0.1.0-research"
"""Mirrors docs/25's own `0.1.0-PROPOSED` spec version — `-research`
marks this as the Milestone 8 research-only implementation, never a
live-approved build (spec version only becomes `1.0.0` once docs/25 §16
is fully signed, which has not happened)."""

_ENTRY_VALIDITY = timedelta(minutes=5)
"""How long a just-triggered candidate stays fresh before
`pipeline.validation`'s staleness check rejects it — identical
convention and duration to `TrendPullbackStrategy`/`FailedBreakoutStrategy`'s
own `_ENTRY_VALIDITY`; DOC-25 does not specify this either."""

_REGIME_TO_DIRECTION: dict[str, Direction] = {
    "bull_trend": "long",
    "bear_trend": "short",
}
"""DOC-25 §3, adopting docs/17 §3.2's own [PROPOSED] compatibility-table
entry for `opening_drive` directly (Bull Trend -> long, Bear Trend ->
short, Balanced Range prohibited) — the same regime slice Trend Pullback
occupies, via a structurally different trigger mechanism (session-open
breakout here, EMA-pullback there); see docs/25 §3's own commentary on
why this is not a regime-disjoint design like Failed Breakout's."""

_REQUIRED_ATR_FEATURE = ("atr", "v1")

_LOOKBACK_SESSION_BUFFER_CANDLES = 288
"""1 full UTC day of 5m candles — enough headroom so the active
session's own opening window (docs/25 §5.1 OW-01) is always findable
inside the fetched window even if `evaluation_time` falls early in a
new session, the identical buffer-sizing convention DOC-24's own D-01
previous-day lookback uses."""


def _decimal_param(context: StrategyContext, parameter_id: str) -> Decimal:
    return context.parameters[parameter_id].to_decimal()


def _int_param(context: StrategyContext, parameter_id: str) -> int:
    return int(_decimal_param(context, parameter_id))


@dataclass(frozen=True, slots=True, kw_only=True)
class OpeningDriveStrategy:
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
        # reasons, identical convention to TrendPullbackStrategy/
        # FailedBreakoutStrategy's own R-01.
        if context.regime_record is None:
            return no_trade("R-01", "REGIME_UNAVAILABLE")
        regime_direction = _REGIME_TO_DIRECTION.get(context.regime_record.regime)
        if regime_direction is None:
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

        opening_window_candles = _int_param(context, p.OPENING_WINDOW_CANDLES_ID)
        min_drive_atr = _decimal_param(context, p.MIN_DRIVE_ATR_ID)
        trigger_window = _int_param(context, p.TRIGGER_WINDOW_ID)

        # DOC-25 §4's own lookback formula, mirroring DOC-14/DOC-24's.
        primary_window = context.market_view.candles(
            instrument=context.instrument,
            timeframe="5m",
            start=context.evaluation_time
            - timedelta(
                minutes=5
                * (
                    max(opening_window_candles, p.ATR_PERIOD_FOR_DRIVE_QUALIFICATION)
                    + trigger_window
                    + 1
                    + _LOOKBACK_SESSION_BUFFER_CANDLES
                )
            ),
        )
        if len(primary_window) < 2:
            return no_trade("C-06", "INSUFFICIENT_DATA")

        outcome: OpeningDriveCycleOutcome = evaluate_opening_drive_cycle(
            primary_window,
            evaluation_time=context.evaluation_time,
            opening_window_candles=opening_window_candles,
            min_drive_atr=min_drive_atr,
            trigger_window=trigger_window,
            atr=atr_value,
        )

        # C-03: the drive's own direction (determined purely by price,
        # rules.py) must match the regime's direction — a drive up in a
        # bear_trend regime (or vice versa) is never silently
        # reinterpreted as the opposite direction. Checked as soon as a
        # direction is known (any state past "window_forming"/"drive_
        # too_shallow"), short-circuiting rather than waiting out a
        # trigger_window that could never emit anyway.
        if outcome.direction is not None and outcome.direction != regime_direction:
            return no_trade("C-03", "DRIVE_REGIME_MISMATCH")

        if outcome.state != "triggered":
            return no_trade(*outcome.reason_codes)

        assert outcome.direction is not None
        assert outcome.opening_range_high is not None
        assert outcome.opening_range_low is not None
        assert outcome.window_start_candle_id is not None
        assert outcome.window_end_candle_id is not None
        assert outcome.trigger_candle_id is not None

        direction = outcome.direction
        entry_buffer_atr = _decimal_param(context, p.ENTRY_BUFFER_ATR_ID)
        stop_buffer_atr = _decimal_param(context, p.STOP_BUFFER_ATR_ID)
        target_r = _decimal_param(context, p.TARGET_R_ID)
        min_rr = _decimal_param(context, p.MIN_RR_ID)

        current_candle = primary_window[-1]
        current_close = Decimal(current_candle.close.as_decimal_string())

        if direction == "long":
            entry = current_close + entry_buffer_atr * atr_value
            stop = outcome.opening_range_low - stop_buffer_atr * atr_value
            risk = entry - stop
            target = entry + target_r * risk
        else:
            entry = current_close - entry_buffer_atr * atr_value
            stop = outcome.opening_range_high + stop_buffer_atr * atr_value
            risk = stop - entry
            target = entry - target_r * risk

        if risk <= 0:
            return no_trade("C-07", "DEGENERATE_GEOMETRY")
        if target_r < min_rr:
            return no_trade("C-07", "BELOW_MINIMUM_REWARD_RISK")

        rule_trace = (
            "R-01",
            "C-02",
            "C-03",
            "C-04",
            "C-05",
            "C-06",
            "C-07",
        )
        source_candle_ids = (
            outcome.window_start_candle_id,
            outcome.window_end_candle_id,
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
