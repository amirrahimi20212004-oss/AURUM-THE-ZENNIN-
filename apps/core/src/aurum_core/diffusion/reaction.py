"""How much a market moves after information arrives, at each horizon.

An event study is arithmetic. What makes it hard is that three ordinary
facts about market data each produce a convincing reaction curve when
nothing happened, and each is handled here explicitly.

**1. The market must have been open.** An event that lands at 02:00 UTC has
no one-minute SPY reaction, because SPY is shut. Measured naively, the
anchor bar is the previous close and the "one-minute move" is zero, which
drags the short end of the curve toward zero and makes every release look
absorbed before it happened. So an event is measurable for an instrument
only when the instrument was *trading* at the moment the information became
public — the anchor bar must be within one bar-spacing of the event. The
probe behind this rule is concrete: on 2024-06-17, SPY and TLT return
exactly 390 one-minute bars covering 13:00-19:59 UTC and nothing outside
it, while EUR/USD and BTC/USD return 1,439 bars covering all 24 hours.
Roughly three quarters of the day, a US-hours event is unmeasurable on a US
equity, and that shows up as `dropped_events` rather than as a flat curve.

**2. The horizons must share one event sample.** If the 5-day horizon
silently drops events near the end of the series, the curve's shape is a
record of which events had five days of data after them. Every horizon here
is measured on the *same* events: an event enters only if the series covers
the longest horizon past it.

**3. Absolute moves grow with horizon regardless.** A five-day move is
larger than a one-minute move in any series, event or not. The number that
means anything is therefore the ratio to the same measurement at ordinary
moments, and the curve's p-value comes from rotating the events against the
price series — which preserves both the price series' autocorrelation and
the events' own clustering, and destroys only their alignment.

**What the p-value covers.** The curve statistic is the *largest* excess
ratio over all seven horizons, and the null is the largest excess ratio the
rotated events achieve over the same seven. The null is allowed to pick its
best horizon too, so scanning seven horizons is paid for inside the test
rather than left for a reader to correct.
"""

from __future__ import annotations

import bisect
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import pairwise

from aurum_core.diffusion.models import (
    DiffusionError,
    InformationEvent,
    ReactionCurve,
    ReactionPoint,
)

HORIZONS: tuple[tuple[str, int], ...] = (
    ("1m", 1),
    ("5m", 5),
    ("15m", 15),
    ("1h", 60),
    ("4h", 240),
    ("1d", 1440),
    ("5d", 7200),
)
"""The brief's seven horizons, in wall-clock minutes. `1d` is 1,440 minutes
and `5d` is 7,200 — calendar time, not trading time. Trading-time horizons
would be a different measurement and are not silently substituted: a market
that is shut for two of those days simply shows the move across the
closure, which is what a holder experienced."""

MIN_EVENTS = 20
"""[RESEARCH DEFAULT — UNVALIDATED] Below this the mean absolute move is
dominated by one or two events and the rotation null cannot separate the
curve from an arbitrary window. Disclosed as a round number."""

DEFAULT_ROTATIONS = 200
"""Floors the empirical p at 1/201 = 0.00498, which is below the tightest
Bonferroni alpha these studies use. Fewer rotations would make the gate
unreachable rather than strict — M104 shipped with 8 and a floor of 0.11,
which made the placebo test decorative."""

MAX_BASELINE_POINTS = 5000
"""Baseline anchors are every k-th bar, k chosen so at most this many are
used. Deterministic, replayable, and independent of the events."""


@dataclass(frozen=True, slots=True)
class _Observed:
    """One horizon's measured statistics, before the null has run."""

    mean_abs: Decimal
    mean_signed: Decimal
    baseline_abs: Decimal
    baseline_signed: Decimal
    excess: Decimal


def bar_spacing_minutes(times: Sequence[datetime]) -> int:
    """The series' modal gap between consecutive bars, in minutes.

    Measured, never assumed. A series described as one-minute bars that is
    really hourly would otherwise make every short horizon read zero, and
    the zero would look like a finding.
    """
    counts: dict[int, int] = {}
    for earlier, later in pairwise(times):
        gap = int((later - earlier).total_seconds() // 60)
        if gap <= 0:
            raise DiffusionError(
                f"series is not strictly increasing at {later.isoformat()}; "
                "duplicate or out-of-order bars corrupt every horizon lookup"
            )
        counts[gap] = counts.get(gap, 0) + 1
    if not counts:
        raise DiffusionError("a series of fewer than two bars has no spacing")
    # Ties resolve to the smaller gap: overstating the spacing would let a
    # stale anchor pass the liveness check.
    return min(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]


def _index_at_or_before(times: Sequence[datetime], when: datetime) -> int:
    """Position of the last bar at or before `when`, or -1 if there is none."""
    return bisect.bisect_right(times, when) - 1


def _move_bps(
    times: Sequence[datetime],
    prices: Sequence[Decimal],
    anchor: int,
    horizon_minutes: int,
) -> Decimal:
    """Return from the anchor bar to the last bar at or before anchor + h.

    The endpoint is *not* required to be live. A market's price over a
    weekend is its Friday close — that is the price, not a stale
    observation. The liveness requirement belongs on the anchor, where a
    closed market means the event could not have been traded on.
    """
    start = prices[anchor]
    if start <= 0:
        raise DiffusionError(
            f"non-positive price {start} at {times[anchor].isoformat()}; "
            "a return is undefined there"
        )
    end_index = _index_at_or_before(
        times, times[anchor] + timedelta(minutes=horizon_minutes)
    )
    if end_index < 0:
        # Python would read `prices[-1]` as the *last* price in the series.
        # Only reachable for a negative horizon at the very start of the
        # data, which the anchor range is supposed to exclude.
        raise DiffusionError(
            f"no bar at or before {horizon_minutes} minutes from "
            f"{times[anchor].isoformat()}; the anchor range is wrong"
        )
    return (prices[end_index] - start) / start * Decimal(10000)


def _mean_abs_and_signed(
    times: Sequence[datetime],
    prices: Sequence[Decimal],
    anchors: Sequence[int],
    horizon_minutes: int,
) -> tuple[Decimal, Decimal]:
    total_abs = Decimal(0)
    total_signed = Decimal(0)
    for anchor in anchors:
        move = _move_bps(times, prices, anchor, horizon_minutes)
        total_abs += abs(move)
        total_signed += move
    count = Decimal(len(anchors))
    return total_abs / count, total_signed / count


def measure_reaction(
    events: Sequence[InformationEvent],
    series: Sequence[tuple[datetime, Decimal]],
    *,
    instrument: str,
    rotations: int = DEFAULT_ROTATIONS,
    horizons: Sequence[tuple[str, int]] = HORIZONS,
) -> ReactionCurve:
    """Measure one instrument's response to one class of event.

    `instrument` is the instrument that *reacts*, which is deliberately
    separate from `event.instrument`, the instrument the event is *about*.
    A US CPI release is about the US economy; the question M108 asks is what
    it does to gold, and conflating the two would make cross-market
    diffusion inexpressible.

    Every event must share a source and a category, because a curve labelled
    with one source and built from several is not attributable to either.
    """
    if not events:
        raise DiffusionError("cannot measure a reaction to no events")
    sources = {e.source for e in events}
    categories = {e.category for e in events}
    if len(sources) != 1 or len(categories) != 1:
        raise DiffusionError(
            f"events span {sorted(sources)} and {sorted(categories)}; a curve "
            "carries one source and one category, and mixing them would "
            "attribute a reaction to whichever label was printed"
        )
    if len(series) < 2:
        raise DiffusionError("a price series needs at least two bars")
    if rotations < 20:
        raise DiffusionError(
            "at least 20 rotations are needed for an empirical p below 0.05 "
            "to be expressible at all"
        )
    if not horizons:
        raise DiffusionError("no horizons to measure")

    times = [t for t, _ in series]
    prices = [p for _, p in series]
    spacing = bar_spacing_minutes(times)
    forward = max(0, max(minutes for _, minutes in horizons))
    backward = max(0, -min(minutes for _, minutes in horizons))

    # Valid anchors are a contiguous slice: every bar with the furthest
    # forward horizon still inside the data, and the furthest backward one
    # too. Baselines and rotations both draw from exactly this slice, so a
    # rotated event can never land somewhere a real event could not have.
    # The backward bound exists for the pre-event study, which passes
    # negative horizons to ask whether the market moved *before* a release.
    floor = _index_at_or_before(times, times[0] + timedelta(minutes=backward))
    floor = max(floor, 0)
    cut = _index_at_or_before(times, times[-1] - timedelta(minutes=forward)) + 1
    if cut - floor < 2:
        raise DiffusionError(
            f"series spans less than the horizon range ({backward} minutes "
            f"back, {forward} forward); no event could be measured at every "
            "horizon"
        )

    anchors: list[int] = []
    dropped = 0
    for event in sorted(events, key=lambda e: (e.event_time, e.event_id)):
        index = _index_at_or_before(times, event.event_time)
        if index < floor or index >= cut:
            dropped += 1
            continue
        stale = (event.event_time - times[index]).total_seconds() / 60
        if stale > spacing:
            # The instrument was not trading when the information arrived.
            dropped += 1
            continue
        anchors.append(index)

    if len(anchors) < MIN_EVENTS:
        raise DiffusionError(
            f"{len(anchors)} of {len(events)} events are measurable on "
            f"{instrument} at every horizon (MIN_EVENTS={MIN_EVENTS}); "
            f"{dropped} were dropped because the instrument was not trading "
            "when the information arrived or the series ended too soon"
        )

    span = cut - floor
    stride = max(1, span // MAX_BASELINE_POINTS)
    baseline_anchors = list(range(floor, cut, stride))

    observed: dict[int, _Observed] = {}
    observed_excess = Decimal(0)
    for _label, minutes in horizons:
        mean_abs, mean_signed = _mean_abs_and_signed(times, prices, anchors, minutes)
        baseline_abs, baseline_signed = _mean_abs_and_signed(
            times, prices, baseline_anchors, minutes
        )
        excess = mean_abs / baseline_abs if baseline_abs > 0 else Decimal(0)
        observed_excess = max(observed_excess, excess)
        observed[minutes] = _Observed(
            mean_abs=mean_abs,
            mean_signed=mean_signed,
            baseline_abs=baseline_abs,
            baseline_signed=baseline_signed,
            excess=excess,
        )

    # One pass over the rotations serves both tests. The curve-level count
    # compares the rotation's *best* horizon against the observed best, so
    # the null gets the same seven attempts the measurement did; the
    # per-horizon counts compare like with like and are left uncorrected,
    # for describing the shape only.
    beaten = 0
    beaten_at: dict[int, int] = {minutes: 0 for _label, minutes in horizons}
    used = 0
    for rotation in range(rotations):
        offset = (span * (rotation + 1)) // (rotations + 1)
        if offset == 0:
            continue
        used += 1
        rotated = [floor + (a - floor + offset) % span for a in anchors]
        null_excess = Decimal(0)
        for _label, minutes in horizons:
            stats = observed[minutes]
            if stats.baseline_abs <= 0:
                continue
            mean_abs, _ = _mean_abs_and_signed(times, prices, rotated, minutes)
            null_at_horizon = mean_abs / stats.baseline_abs
            null_excess = max(null_excess, null_at_horizon)
            if null_at_horizon >= stats.excess:
                beaten_at[minutes] += 1
        if null_excess >= observed_excess:
            beaten += 1
    if used == 0:
        raise DiffusionError("rotation null is empty")

    denominator = Decimal(1 + used)
    points = tuple(
        ReactionPoint(
            horizon=label,
            horizon_minutes=minutes,
            mean_abs_move_bps=observed[minutes].mean_abs,
            mean_signed_move_bps=observed[minutes].mean_signed,
            baseline_abs_move_bps=observed[minutes].baseline_abs,
            baseline_signed_move_bps=observed[minutes].baseline_signed,
            excess_ratio=observed[minutes].excess,
            n=len(anchors),
            empirical_p=Decimal(1 + beaten_at[minutes]) / denominator,
        )
        for label, minutes in horizons
    )

    return ReactionCurve(
        source=next(iter(sources)),
        instrument=instrument,
        category=next(iter(categories)),
        event_count=len(anchors),
        dropped_events=dropped,
        bar_spacing_minutes=spacing,
        points=points,
        empirical_p=Decimal(1 + beaten) / denominator,
    )
