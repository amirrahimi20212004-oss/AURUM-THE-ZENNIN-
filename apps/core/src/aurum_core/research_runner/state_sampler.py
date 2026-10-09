"""EDC-01 StateSampler and ForwardOutcomeLabeller (M79).

Turns certified L2 candles into **strategy-independent** `state -> future
outcome` observations. Every eligible candle becomes one state; no
strategy is consulted, no candidate is generated, and no decision is
taken. The unit of observation is the market state, not a trade.

**Why this exists.** Every measurement Aurum has made so far was
conditioned on trades a strategy chose to take -- 130 trades drawn from
247,737 candles, selected by a strategy with negative expectancy. A
conditional expectancy measured on that sample cannot be compared
against anything, because no unconditional baseline exists. This module
produces that baseline.

**What it structurally cannot do.** `research_runner` is forbidden by
import-linter from importing `strategies`, `risk`, `signals` and
`pipeline`. Requirements 2-4 of the M79 brief (no strategy logic, no
candidate generation, no coordinator dependency) are therefore enforced
by the contract graph, not by convention -- this module could not call a
strategy even if a future edit tried to.

**Holdout (requirement 5).** `holdout_start` is mandatory and is applied
to the *labelled* instant, not merely the sampled one: a state whose
furthest horizon would read a candle at or after the boundary is dropped
rather than truncated. Looking `h` bars into the future is a read of
that future bar, and DOC-15 §5.4 does not care that the read was
indirect.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_contracts import DecimalValue, Price
from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.intelligence import (
    DEFAULT_ATR_PERIOD,
    DEFAULT_ROLLING_LOOKBACK,
)
from aurum_core.intelligence import features as intelligence_features
from aurum_core.intelligence.db import session_scope as intelligence_session
from aurum_core.intelligence.features import ComputedFeature
from aurum_core.intelligence.models import RegimeRecordRow
from aurum_core.marketdata.db import session_scope as marketdata_session
from aurum_core.marketdata.market_view import ServedCandle
from aurum_core.marketdata.models import Candle, DataQualityState

HORIZONS: tuple[int, ...] = (1, 3, 6, 12, 24, 72)
"""Forward horizons in candles of the sampled timeframe (M79 brief).

The default. `sample_states(horizons=...)` overrides it without changing this
constant, so existing callers keep the M79 set. M92 uses the override to add
144, 288 and 720 for the horizon-decay study; see `EXTENDED_HORIZONS`.
"""

EXTENDED_HORIZONS: tuple[int, ...] = (1, 3, 6, 12, 24, 72, 144, 288, 720)
"""M92 horizon-expansion set. On 5m candles 720 bars is 60 hours.

Longer horizons cost states: a state needs `max(horizons) + label_start_offset`
candles of future inside the window, so the sample shrinks from the end.
"""

_FIVE_MIN_FEATURES = (
    "candle_return",
    "close_price",
    "candle_body",
    "candle_upper_wick",
    "candle_lower_wick",
    "true_range",
    "distance_from_prev_high",
    "distance_from_prev_low",
    "session_id",
    "rolling_range",
    "atr",
    "rolling_data_availability",
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ForwardOutcome:
    """What actually happened after a state, at one horizon.

    `mfe`/`mae` are stated in the **long convention** (favourable = up).
    A short reading is the sign-flip of the same measurement; no
    direction is assumed here because no strategy exists at this layer.
    """

    horizon: int
    forward_return: Decimal
    forward_return_atr: Decimal | None
    max_favourable_excursion: Decimal
    max_adverse_excursion: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class MarketState:
    instrument: str
    timeframe: str
    evaluation_time: datetime
    regime: str | None
    previous_regime: str | None
    dwell_count: int | None
    session: str | None
    features: dict[str, Decimal]
    outcomes: dict[int, ForwardOutcome]


def _verified_candles(
    *, instrument: str, timeframe: str, start: datetime, end: datetime
) -> list[ServedCandle]:
    """Certified L2 candles in `[start, end)`, newest-quality-state-wins.

    The same `region_start < close_time <= region_end`, newest
    `occurred_at` predicate `MarketView` applies, resolved once in bulk
    rather than per candle.
    """
    with marketdata_session() as session:
        rows = (
            session.execute(
                select(Candle)
                .where(
                    Candle.instrument == instrument,
                    Candle.timeframe == timeframe,
                    Candle.open_time >= start,
                    Candle.open_time < end,
                )
                .order_by(Candle.close_time)
            )
            .scalars()
            .all()
        )
        regions = (
            session.execute(
                select(DataQualityState)
                .where(
                    DataQualityState.instrument == instrument,
                    DataQualityState.layer == "L2",
                    DataQualityState.timeframe_or_resolution == timeframe,
                )
                .order_by(DataQualityState.occurred_at.desc())
            )
            .scalars()
            .all()
        )
        spans = [(r.region_start, r.region_end, r.new_state) for r in regions]
        out: list[ServedCandle] = []
        for row in rows:
            for lo, hi, state in spans:  # newest first
                if lo < row.close_time <= hi:
                    if state == "verified":
                        out.append(
                            ServedCandle(
                                candle_id=row.candle_id,
                                instrument=row.instrument,
                                timeframe=row.timeframe,
                                open=Price(
                                    mantissa=row.open_mantissa, scale=row.open_scale
                                ),
                                high=Price(
                                    mantissa=row.high_mantissa, scale=row.high_scale
                                ),
                                low=Price(
                                    mantissa=row.low_mantissa, scale=row.low_scale
                                ),
                                close=Price(
                                    mantissa=row.close_mantissa, scale=row.close_scale
                                ),
                                open_time=row.open_time,
                                close_time=row.close_time,
                            )
                        )
                    break
        return out


def _d(price: Price) -> Decimal:
    return Decimal(price.mantissa).scaleb(-price.scale)


def _compute_5m_features(window: Sequence[ServedCandle]) -> dict[str, Decimal]:
    """The real `intelligence.features` functions, called on a window
    ending at the state's own candle. Never a reimplementation: a second
    copy of these formulas could drift from the ones the live pipeline
    uses, and every comparison between discovery and production would
    silently stop meaning anything."""
    computed: dict[str, ComputedFeature] = {
        "candle_return": intelligence_features.candle_return(window),
        "close_price": intelligence_features.close_price(window),
        "candle_body": intelligence_features.candle_body(window),
        "candle_upper_wick": intelligence_features.candle_upper_wick(window),
        "candle_lower_wick": intelligence_features.candle_lower_wick(window),
        "true_range": intelligence_features.true_range(window),
        "distance_from_prev_high": intelligence_features.distance_from_prev_high(
            window
        ),
        "distance_from_prev_low": intelligence_features.distance_from_prev_low(window),
        "rolling_range": intelligence_features.rolling_range(
            window, lookback=DEFAULT_ROLLING_LOOKBACK
        ),
        "atr": intelligence_features.average_true_range(
            window, period=DEFAULT_ATR_PERIOD
        ),
        "rolling_data_availability": intelligence_features.rolling_data_availability(
            window, lookback=DEFAULT_ROLLING_LOOKBACK
        ),
        "session_id": intelligence_features.session_id(window),
    }
    out: dict[str, Decimal] = {}
    for name, result in computed.items():
        if result.status != "OK":
            continue
        value = result.value
        if isinstance(value, DecimalValue):
            out[name] = value.to_decimal()
    return out


def _session_label(window: Sequence[ServedCandle]) -> str | None:
    """`session_id` is the one categorical feature — a string, not a
    `DecimalValue` — so it is carried separately rather than coerced."""
    result = intelligence_features.session_id(window)
    return (
        result.value
        if result.status == "OK" and isinstance(result.value, str)
        else None
    )


def _label(
    candles: Sequence[ServedCandle],
    index: int,
    atr: Decimal | None,
    *,
    start_offset: int,
    horizons: Sequence[int] = HORIZONS,
) -> dict[int, ForwardOutcome]:
    """Outcomes anchored `start_offset` candles after the state's own.

    `start_offset=0` anchors on C_t — the state's own close — which is also an
    input to six of the thirteen features. Noise in C_t then enters feature and
    label with opposite signs and manufactures correlation from arithmetic
    (M80: this predicted all ten measured IC signs from the formulas alone).
    `start_offset=1` anchors on C_t+1, which no feature computed at t touches.
    """
    anchor = index + start_offset
    close_now = _d(candles[anchor].close)
    outcomes: dict[int, ForwardOutcome] = {}
    for h in horizons:
        end = anchor + h
        if end >= len(candles):
            continue
        forward = candles[anchor + 1 : end + 1]
        close_then = _d(candles[end].close)
        move = close_then - close_now
        outcomes[h] = ForwardOutcome(
            horizon=h,
            forward_return=move / close_now,
            forward_return_atr=(move / atr) if atr and atr > 0 else None,
            max_favourable_excursion=max(_d(c.high) for c in forward) - close_now,
            max_adverse_excursion=min(_d(c.low) for c in forward) - close_now,
        )
    return outcomes


def sample_states(
    *,
    instrument: str,
    timeframe: str,
    start: datetime,
    end: datetime,
    holdout_start: datetime,
    label_start_offset: int = 0,
    horizons: Sequence[int] = HORIZONS,
) -> tuple[MarketState, ...]:
    """Every eligible candle in `[start, end)` as a labelled state.

    A candle is *eligible* when it is certified-verified, its feature
    window is warm, and every horizon it is labelled at stays strictly
    before `holdout_start`.

    `horizons` defaults to the M79 set. Passing a longer set (see
    `EXTENDED_HORIZONS`) shortens the sample, because eligibility is decided by
    the furthest horizon: the holdout guard and the end-of-window guard both key
    off `max(horizons)`.
    """
    for name, value in (
        ("start", start),
        ("end", end),
        ("holdout_start", holdout_start),
    ):
        require_utc(value, field_name=name)
    if end > holdout_start:
        raise ValueError(
            f"end ({end.isoformat()}) reaches into the holdout region "
            f"(holdout_start={holdout_start.isoformat()}) — DOC-15 §5.4"
        )

    if label_start_offset < 0:
        raise ValueError("label_start_offset must be >= 0")
    horizons = tuple(horizons)
    if not horizons:
        raise ValueError("horizons must not be empty")
    if any(h < 1 for h in horizons):
        raise ValueError(f"every horizon must be >= 1; got {horizons}")
    if len(set(horizons)) != len(horizons):
        raise ValueError(f"horizons must be unique; got {horizons}")
    candles = _verified_candles(
        instrument=instrument, timeframe=timeframe, start=start, end=end
    )
    warmup = max(DEFAULT_ATR_PERIOD + 1, DEFAULT_ROLLING_LOOKBACK)
    max_h = max(horizons) + label_start_offset

    with intelligence_session() as session:
        regimes = {
            row.evaluation_time: (row.regime, row.previous_regime, row.dwell_count)
            for row in session.execute(
                select(RegimeRecordRow).where(
                    RegimeRecordRow.instrument == instrument,
                    RegimeRecordRow.evaluation_time >= start,
                    RegimeRecordRow.evaluation_time < end,
                )
            ).scalars()
        }

    states: list[MarketState] = []
    for i in range(warmup, len(candles)):
        if i + max_h >= len(candles):
            break  # cannot be labelled at every horizon without reading past `end`
        if candles[i + max_h].close_time >= holdout_start:
            break  # fail closed: an indirect read of the holdout is still a read
        window = candles[max(0, i - warmup) : i + 1]
        feats = _compute_5m_features(window)
        atr = feats.get("atr")
        session_label = _session_label(window)
        regime, previous_regime, dwell = regimes.get(
            candles[i].close_time, (None, None, None)
        )
        states.append(
            MarketState(
                instrument=instrument,
                timeframe=timeframe,
                evaluation_time=candles[i].close_time,
                regime=regime,
                previous_regime=previous_regime,
                dwell_count=dwell,
                features=feats,
                session=session_label,
                outcomes=_label(
                    candles,
                    i,
                    atr,
                    start_offset=label_start_offset,
                    horizons=horizons,
                ),
            )
        )
    return tuple(states)
