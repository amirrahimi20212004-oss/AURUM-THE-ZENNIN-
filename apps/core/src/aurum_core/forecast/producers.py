"""The baseline battery — six producers, ternary, no alpha.

**These are not alpha. They are the bar.** Every conditional forecaster the
platform ever builds has to beat one of these, and the point of shipping
them first is that a producer with nothing to beat can always be made to
look good.

Six producers, in increasing order of what they assume. Each is defined by
its **information set** — exactly what it is allowed to look at — and none
of them predicts anything: each reports the empirical distribution of
outcomes conditional on its own information set, and is then scored on
whether that distribution was any good.

| Producer | Information set | Baseline it must beat |
|---|---|---|
| `random_walk` | nothing at all | itself |
| `climatology` | the unconditional outcome frequencies | `random_walk` |
| `persistence` | the sign of the last one-bar move | `climatology` |
| `momentum` | the sign of the trailing `horizon`-bar return | `climatology` |
| `mean_reversion` | close above or below its trailing median | `climatology` |
| `regime_conditional` | a caller-named boolean condition | `climatology` |

**Why ternary.** A two-outcome direction forecast has to do something with
the days that go nowhere, and the honest options are both bad: call them
`down` and every hit rate is biased, or drop them and the forecast stops
covering what happened. The third outcome makes every forecast resolvable
and every resolution scoreable.

**Where the flat band comes from, and why it is not a tuned parameter.**
`FLAT_BAND_BPS` is the round-trip cost already used by the expectancy
layer. A move smaller than what it costs to trade it is flat *for decision
purposes*, so `P(up)` here means "up by more than it costs to capture",
which is the quantity a decision actually needs. It was taken from an
existing constant, not searched over — and the whole battery is re-run at
whatever band the caller states, so the sensitivity is measurable rather
than assumed.

All six are pure functions of the history they are given, so replaying the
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
FLAT = "flat"
DOWN = "down"

OUTCOME_ORDER: tuple[str, ...] = (DOWN, FLAT, UP)
"""The ordered outcome space. CRPS and PIT are undefined without an order,
and this is the one the outcomes actually have: a down move, no move, an up
move. Passed explicitly to `compute_crps` and `compute_pit` rather than
inferred, because inferring it from dict order would make the metric depend
on how a producer happened to build its distribution."""

FLAT_BAND_BPS = Decimal(10)
"""The half-width of the flat band, in basis points of the entry price.

**Not a tuned parameter.** It is the round-trip cost the expectancy layer
already charges. A move that does not clear the cost of trading it is flat
for every decision the platform can take, so this band makes `up` and
`down` mean "worth acting on" rather than "the last digit moved".
"""

MIN_HISTORY = 30
"""[RESEARCH DEFAULT — UNVALIDATED] Below this many conditional
observations a producer returns `None` rather than a distribution computed
from too little evidence. Mirrors `edge.calibration`'s own
`MIN_SAMPLE_SIZE_FOR_CALIBRATION` discipline: a number from a handful of
samples presented as a forecast is worse than no forecast, because it will
be scored and will pollute the calibration it lands in."""

TRAILING_WINDOW = 60
"""[RESEARCH DEFAULT — UNVALIDATED] Lookback for `mean_reversion`'s median.
A round number, disclosed as one and never searched over."""

RANDOM_WALK_ID = "random_walk/2.0"
CLIMATOLOGY_ID = "climatology/2.0"
PERSISTENCE_ID = "persistence/2.0"
MOMENTUM_ID = "momentum/2.0"
MEAN_REVERSION_ID = "mean_reversion/2.0"
REGIME_CONDITIONAL_ID = "regime_conditional/2.0"

ALL_BASELINE_IDS: tuple[str, ...] = (
    RANDOM_WALK_ID,
    CLIMATOLOGY_ID,
    PERSISTENCE_ID,
    MOMENTUM_ID,
    MEAN_REVERSION_ID,
    REGIME_CONDITIONAL_ID,
)


@dataclass(frozen=True, slots=True)
class Bar:
    """One dated close. Deliberately minimal: a producer that needs more
    than a date and a close is not a baseline."""

    date: str
    close: Decimal


def classify_move(
    entry_close: Decimal, exit_close: Decimal, *, band_bps: Decimal = FLAT_BAND_BPS
) -> str:
    """The realised ternary outcome. Always one of the three — never `None`.

    The band is symmetric and measured in basis points of the entry price,
    so it scales across instruments priced at 1.03 and at 94,000 without a
    per-instrument constant.
    """
    if entry_close <= 0:
        raise ForecastInvariantError(
            f"entry close must be positive to measure a relative move; got {entry_close}"
        )
    if band_bps < 0:
        raise ForecastInvariantError(f"band_bps must not be negative; got {band_bps}")
    move_bps = (exit_close - entry_close) / entry_close * Decimal(10_000)
    if move_bps > band_bps:
        return UP
    if move_bps < -band_bps:
        return DOWN
    return FLAT


def _distribution(outcomes: Sequence[str]) -> dict[str, Decimal] | None:
    """Empirical frequencies over the full outcome space.

    Every outcome is present even at zero count, so a forecast always
    covers what can happen — `scoring._observed` refuses a forecast that
    does not name the outcome that occurred, and a producer that omitted a
    zero-count outcome would fail the moment it finally happened.
    """
    n = len(outcomes)
    if n == 0:
        return None
    counts = dict.fromkeys(OUTCOME_ORDER, 0)
    for o in outcomes:
        if o not in counts:
            raise ForecastInvariantError(f"unknown outcome {o!r}")
        counts[o] += 1
    return {o: Decimal(counts[o]) / Decimal(n) for o in OUTCOME_ORDER}


def realised_outcomes(
    bars: Sequence[Bar], horizon_days: int, band_bps: Decimal = FLAT_BAND_BPS
) -> tuple[tuple[int, str], ...]:
    """`(entry_index, outcome)` for every window fully resolved inside `bars`.

    **Loop-invariant across producers and across walk-forward steps**, which
    is why it is public: recomputing it inside every producer on every bar
    is the difference between a battery that runs in a minute and one that
    runs in hours. A caller that precomputes it once over the full history
    may pass the prefix back through each producer's `realised` argument;
    a caller that does not gets the same answer computed on the spot.
    """
    return tuple(
        (
            i,
            classify_move(
                bars[i].close, bars[i + horizon_days].close, band_bps=band_bps
            ),
        )
        for i in range(len(bars) - horizon_days)
        if bars[i].close > 0
    )


def _resolved(
    bars: Sequence[Bar],
    horizon_days: int,
    band_bps: Decimal,
    realised: Sequence[tuple[int, str]] | None,
) -> Sequence[tuple[int, str]]:
    """Precomputed windows if given, **trimmed to what `bars` can see**; else
    computed on the spot.

    The trim is what makes a precomputed full-history series safe to pass at
    every walk-forward step: a window whose exit bar lies beyond `bars` has
    not happened yet and is dropped. A caller therefore cannot leak the
    future by handing over more than the step should see.
    """
    if realised is None:
        return realised_outcomes(bars, horizon_days, band_bps)
    limit = len(bars) - horizon_days
    return [pair for pair in realised if pair[0] < limit]


def _emit(
    *,
    producer: str,
    instrument: str,
    horizon_days: int,
    probabilities: dict[str, Decimal],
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
        "probabilities": probabilities,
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


def forecast_random_walk(
    *, instrument: str, horizon_days: int, created_at: datetime
) -> Forecast:
    """Uniform over the three outcomes. Takes no history because it uses none.

    A producer with no history parameter cannot receive the future, so the
    no-look-ahead guarantee here is structural rather than asserted.
    """
    third = Decimal(1) / Decimal(3)
    return _emit(
        producer=RANDOM_WALK_ID,
        instrument=instrument,
        horizon_days=horizon_days,
        probabilities={DOWN: third, FLAT: third, UP: third},
        created_at=created_at,
        baseline_id=RANDOM_WALK_ID,
        decision_relevance="the uninformed null every distribution must clear",
        rationale="assumes nothing; uniform by construction",
    )


def forecast_climatology(
    bars: Sequence[Bar],
    *,
    instrument: str,
    horizon_days: int,
    created_at: datetime,
    band_bps: Decimal = FLAT_BAND_BPS,
    realised: Sequence[tuple[int, str]] | None = None,
) -> Forecast | None:
    """The unconditional outcome frequencies at this horizon and band.

    This is the baseline every conditional producer must beat. Beating
    `random_walk` is nearly free — the base rates are not uniform — so a
    conditional producer that only beats the uniform null has shown nothing.
    """
    resolved = _resolved(bars, horizon_days, band_bps, realised)
    if len(resolved) < MIN_HISTORY:
        return None
    probabilities = _distribution([o for _, o in resolved])
    if probabilities is None:
        return None
    return _emit(
        producer=CLIMATOLOGY_ID,
        instrument=instrument,
        horizon_days=horizon_days,
        probabilities=probabilities,
        created_at=created_at,
        baseline_id=RANDOM_WALK_ID,
        decision_relevance="the unconditional baseline every conditional producer must beat",
        rationale=f"base rate over {len(resolved)} overlapping {horizon_days}d windows",
    )


def _conditional(
    bars: Sequence[Bar],
    *,
    holds: Sequence[bool],
    producer: str,
    condition_label: str,
    instrument: str,
    horizon_days: int,
    created_at: datetime,
    band_bps: Decimal,
    decision_relevance: str,
    realised: Sequence[tuple[int, str]] | None = None,
) -> Forecast | None:
    """Shared body for every conditional producer.

    `holds[i]` states whether the condition held at `bars[i]`. The producer
    emits only when it holds *now*, and its distribution is the empirical
    frequency over every past bar where it also held.
    """
    if len(holds) != len(bars):
        raise ForecastInvariantError(
            f"condition has {len(holds)} entries against {len(bars)} bars; a "
            "misaligned condition silently forecasts on the wrong days"
        )
    if not holds[-1]:
        return None  # the condition does not hold now; there is nothing to forecast
    matching = [
        o for i, o in _resolved(bars, horizon_days, band_bps, realised) if holds[i]
    ]
    if len(matching) < MIN_HISTORY:
        return None
    probabilities = _distribution(matching)
    if probabilities is None:
        return None
    return _emit(
        producer=producer,
        instrument=instrument,
        horizon_days=horizon_days,
        probabilities=probabilities,
        created_at=created_at,
        baseline_id=CLIMATOLOGY_ID,
        decision_relevance=decision_relevance,
        rationale=f"conditioned on {condition_label}, n={len(matching)}",
    )


def _median(values: Sequence[Decimal]) -> Decimal:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / Decimal(2)


def direction_state(bars: Sequence[Bar]) -> tuple[bool, ...]:
    """`True` where bar `i` closed above bar `i-1`. Index 0 is `False`
    (no prior bar) and is excluded by every caller."""
    return (False, *(bars[i].close > bars[i - 1].close for i in range(1, len(bars))))


def trailing_return_state(bars: Sequence[Bar], horizon_days: int) -> tuple[bool, ...]:
    """`True` where the trailing `horizon_days`-bar return is positive."""
    h = horizon_days
    return (
        *((False,) * min(h, len(bars))),
        *(bars[i].close > bars[i - h].close for i in range(h, len(bars))),
    )


def median_side_state(
    bars: Sequence[Bar], window: int = TRAILING_WINDOW
) -> tuple[bool, ...]:
    """`True` where the close sits above the median of the trailing
    `window` closes, itself included.

    Computed with one sorted pass per bar; this is the expensive series in
    the battery, which is exactly why it is hoisted out of the per-step
    path rather than recomputed inside the producer on every bar.
    """
    out: list[bool] = []
    for i in range(len(bars)):
        if i + 1 < window:
            out.append(False)
            continue
        out.append(
            bars[i].close > _median([b.close for b in bars[i + 1 - window : i + 1]])
        )
    return tuple(out)


def forecast_persistence(
    bars: Sequence[Bar],
    *,
    instrument: str,
    horizon_days: int,
    created_at: datetime,
    band_bps: Decimal = FLAT_BAND_BPS,
    realised: Sequence[tuple[int, str]] | None = None,
    state: Sequence[bool] | None = None,
) -> Forecast | None:
    """Conditions on the sign of the last one-bar move.


    STATE SERIES
        `state[i]` is the raw per-bar observable this producer conditions on;
        the condition is `state[i] == state[-1]`, i.e. "the same side as
        today". Like `realised`, it is identical at every walk-forward step, so
        a caller may compute it once with the matching `*_state` helper and
        pass it in. Computed on the spot when omitted.
    """
    if len(bars) < 2:
        return None
    raw = direction_state(bars) if state is None else state
    if len(raw) != len(bars):
        raise ForecastInvariantError(
            f"state has {len(raw)} entries against {len(bars)} bars"
        )
    last_up = raw[-1]
    holds = [False] + [raw[i] == last_up for i in range(1, len(bars))]
    return _conditional(
        bars,
        holds=holds,
        realised=realised,
        producer=PERSISTENCE_ID,
        condition_label=f"prior bar {'up' if last_up else 'down'}",
        instrument=instrument,
        horizon_days=horizon_days,
        created_at=created_at,
        band_bps=band_bps,
        decision_relevance="whether the last bar's direction carries information",
    )


def forecast_momentum(
    bars: Sequence[Bar],
    *,
    instrument: str,
    horizon_days: int,
    created_at: datetime,
    band_bps: Decimal = FLAT_BAND_BPS,
    realised: Sequence[tuple[int, str]] | None = None,
    state: Sequence[bool] | None = None,
) -> Forecast | None:
    """Conditions on the sign of the trailing `horizon_days`-bar return.

        The lookback equals the forecast horizon deliberately: it asks whether
        a move of the same length as the one being forecast carries information
        about it, and it keeps the producer free of a lookback parameter that
        could be searched.


    STATE SERIES
        `state[i]` is the raw per-bar observable this producer conditions on;
        the condition is `state[i] == state[-1]`, i.e. "the same side as
        today". Like `realised`, it is identical at every walk-forward step, so
        a caller may compute it once with the matching `*_state` helper and
        pass it in. Computed on the spot when omitted.
    """
    h = horizon_days
    if len(bars) < h + 1:
        return None
    raw = trailing_return_state(bars, h) if state is None else state
    if len(raw) != len(bars):
        raise ForecastInvariantError(
            f"state has {len(raw)} entries against {len(bars)} bars"
        )
    trailing_up = raw[-1]
    holds = [False] * h + [raw[i] == trailing_up for i in range(h, len(bars))]
    return _conditional(
        bars,
        holds=holds,
        realised=realised,
        producer=MOMENTUM_ID,
        condition_label=f"trailing {h}d return {'positive' if trailing_up else 'negative'}",
        instrument=instrument,
        horizon_days=horizon_days,
        created_at=created_at,
        band_bps=band_bps,
        decision_relevance="whether a trend of the same length as the horizon continues",
    )


def forecast_mean_reversion(
    bars: Sequence[Bar],
    *,
    instrument: str,
    horizon_days: int,
    created_at: datetime,
    band_bps: Decimal = FLAT_BAND_BPS,
    window: int = TRAILING_WINDOW,
    realised: Sequence[tuple[int, str]] | None = None,
    state: Sequence[bool] | None = None,
) -> Forecast | None:
    """Conditions on the close sitting above or below its trailing median.

    The mirror of `momentum`: extremity rather than direction of travel.
    Note it makes no claim that price reverts — it reports what followed
    when price sat on this side of its own median, and the measurement
    decides whether that is reversion, continuation, or nothing.
    """
    if window < 2 or len(bars) < window:
        return None
    raw = median_side_state(bars, window) if state is None else state
    if len(raw) != len(bars):
        raise ForecastInvariantError(
            f"state has {len(raw)} entries against {len(bars)} bars"
        )
    above_now = raw[-1]
    holds = [False] * (window - 1) + [
        raw[i] == above_now for i in range(window - 1, len(bars))
    ]
    return _conditional(
        bars,
        holds=holds,
        realised=realised,
        producer=MEAN_REVERSION_ID,
        condition_label=(
            f"close {'above' if above_now else 'below'} its {window}d median"
        ),
        instrument=instrument,
        horizon_days=horizon_days,
        created_at=created_at,
        band_bps=band_bps,
        decision_relevance="whether displacement from the trailing median carries information",
    )


def forecast_regime_conditional(
    bars: Sequence[Bar],
    *,
    condition_name: str,
    condition: Sequence[bool],
    instrument: str,
    horizon_days: int,
    created_at: datetime,
    band_bps: Decimal = FLAT_BAND_BPS,
    realised: Sequence[tuple[int, str]] | None = None,
) -> Forecast | None:
    """`P(outcome | condition)` — a cause in its only resolvable form.

    The producer makes no claim that the condition *causes* anything. It
    states a conditional distribution, carries `climatology` as its
    baseline, and is scored on every occurrence — so the condition's
    reliability is a measurement rather than an assertion, and stops being
    believed the moment the lift stops appearing.
    """
    return _conditional(
        bars,
        holds=condition,
        realised=realised,
        producer=f"{REGIME_CONDITIONAL_ID}:{condition_name}",
        condition_label=condition_name,
        instrument=instrument,
        horizon_days=horizon_days,
        created_at=created_at,
        band_bps=band_bps,
        decision_relevance=f"whether {condition_name} carries directional information",
    )
