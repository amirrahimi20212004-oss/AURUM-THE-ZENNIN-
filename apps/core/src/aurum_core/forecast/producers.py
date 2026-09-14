"""Baseline forecast producers.

**These are not alpha. They are the bar.** Every conditional forecaster the
platform ever builds has to beat one of these out of sample, and the point
of shipping them first is that a producer with nothing to beat can always
be made to look good.

Four producers, in increasing order of what they assume:

* **Random walk** — `P(up) = 0.5` exactly. Assumes nothing. It is the null
  a directional claim must clear before any other question is worth asking.
* **Climatology** — the unconditional base rate over the history supplied.
  Assumes only that the past frequency is the best guess at the next one.
  This is the default `baseline_id` for everything else.
* **Persistence** — conditions on the sign of the last move. The cheapest
  possible conditional forecaster, and the one that catches momentum and
  mean reversion alike depending on which way it comes out.
* **Regime-conditional** — conditions on a caller-named boolean condition.
  **This is a "cause" in its only resolvable form**: not a claim that the
  condition drove anything, but a measured lift over the same producer's
  own baseline, which dies when the lift stops appearing.

All four are pure functions of the history they are given, so replaying the
same history reproduces the same forecast exactly. No fitting, no
optimisation, no randomness — the random walk is named for the process it
models, not for anything it does.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.forecast.identity import compute_forecast_id
from aurum_core.forecast.models import Forecast, ForecastInvariantError

UP = "up"
DOWN = "down"

MIN_HISTORY = 30
"""[RESEARCH DEFAULT — UNVALIDATED] Below this many observations a
conditional producer returns `None` rather than a probability computed
from too little evidence. Mirrors `edge.calibration`'s own
`MIN_SAMPLE_SIZE_FOR_CALIBRATION` discipline: a number from a handful of
samples presented as a forecast is worse than no forecast, because it
will be scored and will pollute the calibration it lands in."""


@dataclass(frozen=True, slots=True)
class Bar:
    """One dated close. Deliberately minimal: a producer that needs more
    than a date and a close is not a baseline."""

    date: str
    close: Decimal


def _returns(bars: Sequence[Bar]) -> list[Decimal]:
    return [
        bars[i].close - bars[i - 1].close
        for i in range(1, len(bars))
        if bars[i - 1].close > 0
    ]


def _up_rate(moves: Sequence[Decimal]) -> Decimal | None:
    """Fraction of strictly-positive moves. Flat moves are excluded from
    both numerator and denominator — encoding "unchanged" as either up or
    down would bias every downstream calibration, the same exclusion
    `edge.calibration` makes for breakeven outcomes."""
    directional = [m for m in moves if m != 0]
    if not directional:
        return None
    ups = sum(1 for m in directional if m > 0)
    return Decimal(ups) / Decimal(len(directional))


def _emit(
    *,
    producer: str,
    instrument: str,
    horizon_days: int,
    p_up: Decimal,
    created_at: datetime,
    baseline_id: str,
    decision_relevance: str,
    rationale: str,
) -> Forecast:
    resolves_at = created_at + timedelta(days=horizon_days)
    fields = {
        "created_at": created_at,
        "producer": producer,
        "instrument": instrument,
        "forecast_type": "direction",
        "horizon": f"{horizon_days}d",
        "probabilities": {UP: p_up, DOWN: Decimal(1) - p_up},
        "resolves_at": resolves_at,
        "resolution_key": f"{instrument}:close:{resolves_at.date().isoformat()}",
        "baseline_id": baseline_id,
        "decision_relevance": decision_relevance,
    }
    return Forecast(
        forecast_id=compute_forecast_id(**fields),  # type: ignore[arg-type]
        rationale=rationale,
        **fields,  # type: ignore[arg-type]
    )


RANDOM_WALK_ID = "random_walk/1.0"
CLIMATOLOGY_ID = "climatology/1.0"
PERSISTENCE_ID = "persistence/1.0"
REGIME_CONDITIONAL_ID = "regime_conditional/1.0"


def forecast_random_walk(
    *, instrument: str, horizon_days: int, created_at: datetime
) -> Forecast:
    """`P(up) = 0.5`. Takes no history because it uses none."""
    return _emit(
        producer=RANDOM_WALK_ID,
        instrument=instrument,
        horizon_days=horizon_days,
        p_up=Decimal("0.5"),
        created_at=created_at,
        baseline_id=RANDOM_WALK_ID,
        decision_relevance="the null a directional claim must clear",
        rationale="assumes nothing; 0.5 by construction",
    )


def forecast_climatology(
    bars: Sequence[Bar], *, instrument: str, horizon_days: int, created_at: datetime
) -> Forecast | None:
    """The unconditional base rate of up-moves at this horizon."""
    if len(bars) < MIN_HISTORY + horizon_days:
        return None
    moves = [
        bars[i + horizon_days].close - bars[i].close
        for i in range(len(bars) - horizon_days)
    ]
    p_up = _up_rate(moves)
    if p_up is None:
        return None
    return _emit(
        producer=CLIMATOLOGY_ID,
        instrument=instrument,
        horizon_days=horizon_days,
        p_up=p_up,
        created_at=created_at,
        baseline_id=RANDOM_WALK_ID,
        decision_relevance="the unconditional baseline every conditional producer must beat",
        rationale=f"base rate over {len(moves)} overlapping {horizon_days}d windows",
    )


def forecast_persistence(
    bars: Sequence[Bar], *, instrument: str, horizon_days: int, created_at: datetime
) -> Forecast | None:
    """`P(up | last move was up or down)`.

    Overlapping windows share data, so the effective sample is smaller than
    the count. The forecast is still honest — it is one probability — but a
    caller aggregating many of these must not treat them as independent.
    """
    if len(bars) < MIN_HISTORY + horizon_days + 1:
        return None
    last_move = bars[-1].close - bars[-2].close
    if last_move == 0:
        return None
    want_up = last_move > 0
    matching: list[Decimal] = []
    for i in range(1, len(bars) - horizon_days):
        prior = bars[i].close - bars[i - 1].close
        if prior == 0 or (prior > 0) != want_up:
            continue
        matching.append(bars[i + horizon_days].close - bars[i].close)
    if len(matching) < MIN_HISTORY:
        return None
    p_up = _up_rate(matching)
    if p_up is None:
        return None
    return _emit(
        producer=PERSISTENCE_ID,
        instrument=instrument,
        horizon_days=horizon_days,
        p_up=p_up,
        created_at=created_at,
        baseline_id=CLIMATOLOGY_ID,
        decision_relevance="whether the last move's direction carries information",
        rationale=f"conditioned on prior move {'up' if want_up else 'down'}, n={len(matching)}",
    )


def forecast_regime_conditional(
    bars: Sequence[Bar],
    *,
    condition_name: str,
    condition: Sequence[bool],
    instrument: str,
    horizon_days: int,
    created_at: datetime,
) -> Forecast | None:
    """`P(up | condition)` — a cause in its only resolvable form.

    `condition[i]` states whether the named condition held at `bars[i]`.
    The producer makes no claim that the condition *causes* anything. It
    states a conditional probability, carries `climatology` as its
    baseline, and is scored on every occurrence — so the condition's
    reliability is a measurement rather than an assertion, and stops being
    believed the moment the lift stops appearing.
    """
    if len(condition) != len(bars):
        raise ForecastInvariantError(
            f"condition has {len(condition)} entries against {len(bars)} bars; a "
            "misaligned condition silently forecasts on the wrong days"
        )
    if len(bars) < MIN_HISTORY + horizon_days:
        return None
    if not condition[-1]:
        return None  # the condition does not hold now; there is nothing to forecast
    matching = [
        bars[i + horizon_days].close - bars[i].close
        for i in range(len(bars) - horizon_days)
        if condition[i]
    ]
    if len(matching) < MIN_HISTORY:
        return None
    p_up = _up_rate(matching)
    if p_up is None:
        return None
    return _emit(
        producer=f"{REGIME_CONDITIONAL_ID}:{condition_name}",
        instrument=instrument,
        horizon_days=horizon_days,
        p_up=p_up,
        created_at=created_at,
        baseline_id=CLIMATOLOGY_ID,
        decision_relevance=f"whether {condition_name} carries directional information",
        rationale=f"conditioned on {condition_name}, n={len(matching)}",
    )


def resolve_direction(entry_close: Decimal, exit_close: Decimal) -> str | None:
    """The realised outcome name, or `None` when the move was exactly flat.

    `None` is the caller's cue to record an `unresolvable` resolution with
    a reason, not to drop the forecast.
    """
    if exit_close == entry_close:
        return None
    return UP if exit_close > entry_close else DOWN
