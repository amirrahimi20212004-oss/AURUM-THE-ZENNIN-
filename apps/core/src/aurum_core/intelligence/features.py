"""Foundational descriptive features (docs/18 §2, §4; Milestone 3 task
scope item 4). Every function is a pure, deterministic computation over
already-time-bounded, `verified`-only candles (`marketdata.ServedCandle`
— the same type `MarketView` already returns, so look-ahead protection
is inherited from how the *caller* obtained `candles`, not re-derived
here, FE-P10). No AI, no randomness, no wall clock (FE-P1, FE-P9).

Every continuous output is a `DecimalValue` (ADR-0010), computed via
`decimal.Decimal` under the pinned `FEATURE_DECIMAL_CONTEXT` — `Price`
values are converted to `Decimal` only as an internal arithmetic step,
never touching `float` (mirrors how `Price.from_str` itself uses
`Decimal` internally, ADR-0003).

**Descriptive by default (FE-P11): nothing here claims predictive
value.** `candle_return`, `true_range`, etc. are mechanical
measurements — the same discipline `docs/16`'s epistemic tiers apply to
market claims applies to feature *registration* (`research_status`),
not to the arithmetic itself.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_contracts import FEATURE_DECIMAL_CONTEXT, DecimalValue, FeatureValue, Price

from aurum_core.intelligence.sessions import classify_session
from aurum_core.marketdata import ServedCandle

_OUTPUT_SCALE = 6
"""Fixed output scale for every continuous feature this module computes
— generous enough for XAU/USD-scale price differences and ratios alike;
each feature's own registry entry records this as its `units`/
`output_type` property (DOC-18 §5), not re-derived per call."""


@dataclass(frozen=True, slots=True)
class ComputedFeature:
    value: FeatureValue
    status: str
    source_candle_ids: tuple[str, ...]


def _price_to_decimal(price: Price) -> Decimal:
    return Decimal(price.mantissa).scaleb(-price.scale, context=FEATURE_DECIMAL_CONTEXT)


def _decimal_result(
    value: Decimal, source_candle_ids: tuple[str, ...]
) -> ComputedFeature:
    return ComputedFeature(
        value=DecimalValue.from_decimal(value, scale=_OUTPUT_SCALE),
        status="OK",
        source_candle_ids=source_candle_ids,
    )


def _warmup(required: int, available: int) -> ComputedFeature:
    return ComputedFeature(value=None, status="WARMUP", source_candle_ids=())


# --- single-candle features --------------------------------------------------


def candle_return(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """`close - open` of the current (most recent) candle — the
    candle's own signed price change. No warm-up: always computable
    once the candle itself exists."""
    if len(candles) < 1:
        return _warmup(required=1, available=len(candles))
    current = candles[-1]
    value = _price_to_decimal(current.close) - _price_to_decimal(current.open)
    return _decimal_result(value, (current.candle_id,))


def close_price(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """The current (most recent) candle's `close`, verbatim — no
    arithmetic, no warm-up (docs/10 §3.1: the smallest possible addition
    that exposes a comparable current-price reading; every other
    single-candle feature in this module already has this exact shape)."""
    if len(candles) < 1:
        return _warmup(required=1, available=len(candles))
    current = candles[-1]
    value = _price_to_decimal(current.close)
    return _decimal_result(value, (current.candle_id,))


def candle_body(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """`abs(close - open)` — the candle's real body size."""
    if len(candles) < 1:
        return _warmup(required=1, available=len(candles))
    current = candles[-1]
    value = abs(_price_to_decimal(current.close) - _price_to_decimal(current.open))
    return _decimal_result(value, (current.candle_id,))


def candle_upper_wick(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """`high - max(open, close)`."""
    if len(candles) < 1:
        return _warmup(required=1, available=len(candles))
    current = candles[-1]
    open_d = _price_to_decimal(current.open)
    close_d = _price_to_decimal(current.close)
    high_d = _price_to_decimal(current.high)
    value = high_d - max(open_d, close_d)
    return _decimal_result(value, (current.candle_id,))


def candle_lower_wick(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """`min(open, close) - low`."""
    if len(candles) < 1:
        return _warmup(required=1, available=len(candles))
    current = candles[-1]
    open_d = _price_to_decimal(current.open)
    close_d = _price_to_decimal(current.close)
    low_d = _price_to_decimal(current.low)
    value = min(open_d, close_d) - low_d
    return _decimal_result(value, (current.candle_id,))


# --- two-candle features (require one prior candle: warm-up = 1) -----------


def true_range(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """Wilder's true range:
    `max(high-low, abs(high-prev_close), abs(low-prev_close))`. Requires
    one prior candle — the first candle in any series is `WARMUP`
    (there is no true range without a previous close, and padding one in
    would be exactly the invented value FE-P12 forbids)."""
    if len(candles) < 2:
        return _warmup(required=2, available=len(candles))
    previous, current = candles[-2], candles[-1]
    high_d = _price_to_decimal(current.high)
    low_d = _price_to_decimal(current.low)
    prev_close_d = _price_to_decimal(previous.close)
    value = max(high_d - low_d, abs(high_d - prev_close_d), abs(low_d - prev_close_d))
    return _decimal_result(value, (previous.candle_id, current.candle_id))


def distance_from_prev_high(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """`close - prev.high` — signed distance of the current close from
    the previous candle's high (positive = closed above it)."""
    if len(candles) < 2:
        return _warmup(required=2, available=len(candles))
    previous, current = candles[-2], candles[-1]
    value = _price_to_decimal(current.close) - _price_to_decimal(previous.high)
    return _decimal_result(value, (previous.candle_id, current.candle_id))


def distance_from_prev_low(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """`close - prev.low` — signed distance of the current close from
    the previous candle's low."""
    if len(candles) < 2:
        return _warmup(required=2, available=len(candles))
    previous, current = candles[-2], candles[-1]
    value = _price_to_decimal(current.close) - _price_to_decimal(previous.low)
    return _decimal_result(value, (previous.candle_id, current.candle_id))


def session_id(candles: Sequence[ServedCandle]) -> ComputedFeature:
    """Descriptive session/time context (docs/07 §4-§7) for the current
    candle's close instant, via `intelligence.sessions.classify_session`
    — mechanical classification only, no tradeability claim (docs/07
    §0). Categorical output (`str`), not `DecimalValue`."""
    if len(candles) < 1:
        return _warmup(required=1, available=len(candles))
    current = candles[-1]
    return ComputedFeature(
        value=classify_session(current.close_time),
        status="OK",
        source_candle_ids=(current.candle_id,),
    )


# --- rolling-window features (configurable lookback, FP-xx) -----------------


def rolling_range(candles: Sequence[ServedCandle], *, lookback: int) -> ComputedFeature:
    """`max(high over the last `lookback` candles) - min(low over the
    same window)`. Requires exactly `lookback` candles — fewer is
    `WARMUP` (a partial window is never silently accepted as if it were
    the full one)."""
    if len(candles) < lookback:
        return _warmup(required=lookback, available=len(candles))
    window = candles[-lookback:]
    high_d = max(_price_to_decimal(c.high) for c in window)
    low_d = min(_price_to_decimal(c.low) for c in window)
    return _decimal_result(high_d - low_d, tuple(c.candle_id for c in window))


def average_true_range(
    candles: Sequence[ServedCandle], *, period: int
) -> ComputedFeature:
    """Simple moving average of Wilder's true range over the trailing
    `period` candles (needs `period + 1` candles total: `period` true-range
    values, each of which itself needs one prior close). A deliberate
    simplification of Wilder's classic *exponential* smoothing — that
    variant has effectively infinite memory (every past candle keeps a
    fading influence forever), which conflicts with this engine's bounded,
    stateless-recomputation-from-`MarketView` model (P-01: no hidden
    memory across evaluations). DOC-14 §11 does not mandate a specific
    smoothing method for `atr_period`, only a period length, so this is a
    research-only implementation detail, not a fabricated threshold — and
    it is exactly the fixed-window convention `rolling_range` already
    uses."""
    if period <= 0:
        raise ValueError(f"period must be positive, got {period}")
    if len(candles) < period + 1:
        return _warmup(required=period + 1, available=len(candles))
    window = candles[-(period + 1) :]
    true_ranges = []
    for i in range(1, len(window)):
        previous, current = window[i - 1], window[i]
        high_d = _price_to_decimal(current.high)
        low_d = _price_to_decimal(current.low)
        prev_close_d = _price_to_decimal(previous.close)
        true_ranges.append(
            max(high_d - low_d, abs(high_d - prev_close_d), abs(low_d - prev_close_d))
        )
    value = sum(true_ranges, Decimal(0)) / Decimal(period)
    return _decimal_result(value, tuple(c.candle_id for c in window))


def ema_close(
    candles: Sequence[ServedCandle], *, period: int, burn_in_multiple: int
) -> ComputedFeature:
    """Exponential moving average of `close`, seeded by a simple average
    of the first `period` closes in a bounded `period * burn_in_multiple`
    -candle burn-in window, then recursed forward
    (`ema = (close - ema) * 2/(period+1) + ema`). Bounded and
    stateless-recomputable for the same reason `average_true_range` uses
    a simple rather than exponential window — DOC-14 §4's own lookback
    formula ("`ema_period x 12`") is precisely this burn-in convention,
    so `burn_in_multiple=12` is the spec's own stated value, not an
    invented one."""
    if period <= 0:
        raise ValueError(f"period must be positive, got {period}")
    if burn_in_multiple <= 0:
        raise ValueError(f"burn_in_multiple must be positive, got {burn_in_multiple}")
    required = period * burn_in_multiple
    if len(candles) < required:
        return _warmup(required=required, available=len(candles))
    window = candles[-required:]
    closes = [_price_to_decimal(c.close) for c in window]
    ema = sum(closes[:period], Decimal(0)) / Decimal(period)
    multiplier = Decimal(2) / Decimal(period + 1)
    for close_d in closes[period:]:
        ema = (close_d - ema) * multiplier + ema
    return _decimal_result(ema, tuple(c.candle_id for c in window))


def rolling_data_availability(
    candles: Sequence[ServedCandle], *, lookback: int
) -> ComputedFeature:
    """`len(candles served) / lookback` — a ratio in `[0, 1]` describing
    how much of the requested lookback window was actually available
    (`verified`, present) at evaluation time. Unlike other rolling
    features, this one is meaningful *precisely because* it can be
    partial — it is always `OK` (the ratio itself is the honest answer,
    including `0.0`), never `WARMUP`, since there is no "fuller" version
    of this measurement to wait for."""
    if lookback <= 0:
        raise ValueError(f"lookback must be positive, got {lookback}")
    window = candles[-lookback:]
    ratio = Decimal(len(window)) / Decimal(lookback)
    return ComputedFeature(
        value=DecimalValue.from_decimal(ratio, scale=_OUTPUT_SCALE),
        status="OK",
        source_candle_ids=tuple(c.candle_id for c in window),
    )
