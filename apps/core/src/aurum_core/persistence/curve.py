"""Phase 1 — how much of the initial reaction is left at each horizon.

`Persistence(h) = excess(h) / excess(reference)`, where `excess` is the
elevation of a horizon's response above an ordinary same-clock-time window
and the reference is the shortest horizon measured. It is 1.0 at the
reference by construction and 0 when the market is back to ordinary.

**Three properties of that ratio decide how this module is written.**

*The denominator is an estimate, not a constant.* Dividing by a measured
quantity carries its error into every point on the curve, and a small
denominator makes the whole curve explode. So a curve is only built when
the reference horizon's reaction beat its own null: **no persistence
without an established reaction to persist.** A cell that fails that test
is `DEAD`, its points are still reported for audit, and nothing downstream
may read them as decay — they are ratios to noise.

*Negative persistence is real.* A market quieter than an ordinary window
after an event gives `excess < 0` and a negative ratio. It is not clipped.
Flooring it at zero would turn a measurement into a floor and hide the one
shape that says the event did something strange.

*The status boundaries must not be numbers I chose.* `PERSISTING`,
`DECAYING`, `ABSORBED` and `DEAD` are decided entirely by which horizons
beat their own nulls — the same discipline `diffusion.decay` used for
absorption after its first draft defined it as "within 10% of 1", which is
a threshold waiting to be tuned. The only constant here is the alpha the
rest of the platform already gates on.

The half-life is the exception that proves it: 0.5 appears, because 0.5 is
the *definition* of a half-life rather than a cut-off, and it is read off
the measured points by interpolation rather than fitted.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from decimal import Decimal

from aurum_core.persistence.models import (
    MeasuredHorizon,
    PersistenceCurve,
    PersistenceError,
    PersistencePoint,
    PersistenceStatus,
)

PERSISTENCE_HORIZONS: tuple[tuple[str, int], ...] = (
    ("1m", 1),
    ("5m", 5),
    ("15m", 15),
    ("30m", 30),
    ("1h", 60),
    ("4h", 240),
    ("1d", 1440),
)
"""The brief's seven horizons. It adds 30 minutes to M108's ladder and drops
five days — the right trade for this question, since persistence is decided
long before five days and the extra short point is where the decay actually
happens."""

SIGNIFICANCE_ALPHA = Decimal("0.05")
"""The same 0.05 as `diffusion.PERMUTATION_ALPHA`, `feature.
PERMUTATION_ALPHA` and `causal_discovery.DEFAULT_ALPHA`. A platform with
several significance bars would eventually quote whichever one passed."""

HALF = Decimal("0.5")


def _interpolate_log(
    lower_minutes: int,
    lower_value: Decimal,
    upper_minutes: int,
    upper_value: Decimal,
    target: Decimal,
) -> Decimal:
    """Where between two horizons the curve crosses `target`.

    Linear in `log(horizon)` because the horizons are geometric — 1, 5, 15,
    30, 60, 240, 1440. Interpolating linearly in minutes would put almost
    every crossing between 240 and 1440 at 240, which is an artefact of the
    spacing rather than a measurement.
    """
    if upper_value == lower_value:
        return Decimal(lower_minutes)
    span = Decimal(str(math.log(upper_minutes) - math.log(lower_minutes)))
    fraction = (lower_value - target) / (lower_value - upper_value)
    crossing = Decimal(str(math.log(lower_minutes))) + span * fraction
    return Decimal(str(math.exp(float(crossing))))


def build_persistence_curve(
    horizons: Sequence[MeasuredHorizon],
    *,
    cell: str,
    source: str,
    instrument: str,
    control_days: int,
    alpha: Decimal = SIGNIFICANCE_ALPHA,
) -> PersistenceCurve:
    """Turn one cell's measured horizons into a persistence curve.

    `control_days` is the number of null placements behind the measurement.
    It is required rather than inferred because it fixes the p-floor, and a
    curve that cannot say what its floor is cannot say whether any verdict
    applied to it was reachable.
    """
    if len(horizons) < 2:
        raise PersistenceError(
            f"{cell}: persistence needs at least two horizons; one horizon is "
            "a reaction, not a curve"
        )
    if control_days < 1:
        raise PersistenceError(f"{cell}: control_days must be at least 1")
    if alpha <= 0 or alpha >= 1:
        raise PersistenceError(f"alpha must lie in (0, 1); got {alpha}")

    ordered = sorted(horizons, key=lambda h: h.horizon_minutes)
    if len({h.horizon_minutes for h in ordered}) != len(ordered):
        raise PersistenceError(f"{cell}: duplicate horizons")

    reference = ordered[0]
    p_floor = Decimal(1) / Decimal(control_days + 1)
    reference_live = reference.empirical_p <= alpha and reference.excess > 0

    points: list[PersistencePoint] = []
    for horizon in ordered:
        if reference_live:
            persistence = horizon.excess / reference.excess
        else:
            # No established reaction: the ratio would be a division by noise.
            # Zero is recorded as a placeholder and the status says DEAD, so
            # nothing downstream can mistake it for a measured decay.
            persistence = Decimal(0)
        points.append(
            PersistencePoint(
                horizon_minutes=horizon.horizon_minutes,
                persistence=persistence,
                excess_ratio=horizon.excess_ratio,
                empirical_p=horizon.empirical_p,
                significant=horizon.empirical_p <= alpha,
                n=horizon.n,
            )
        )

    later = points[1:]
    significant_later = [p for p in later if p.significant]
    longest = points[-1]

    status: PersistenceStatus
    if not reference_live:
        status = "DEAD"
        notes = (
            f"the reference horizon ({reference.horizon_minutes}m) is not "
            f"separable from its null (p={reference.empirical_p}, excess="
            f"{reference.excess}); there is no reaction to persist, and every "
            "ratio on this curve would be a ratio to noise"
        )
        if significant_later:
            # A reaction that starts late is not an absent reaction, and the
            # four statuses the brief specifies cannot say so. Rather than
            # invent a fifth, the case is named in the notes and
            # `last_significant_minutes` keeps reporting the truth — a
            # DEAD record whose later horizons beat their nulls is the most
            # interesting thing this curve can produce, not the least.
            notes += (
                f". DELAYED REACTION: nothing at the reference horizon but "
                f"{len(significant_later)} later horizon(s) beat their own "
                f"nulls, through {significant_later[-1].horizon_minutes}m. "
                "The persistence ratio is undefined here because its "
                "denominator is noise; the delay itself is measurable and "
                "this cell should be re-measured with a later reference"
            )
    elif longest.significant:
        status = "PERSISTING"
        notes = (
            f"still separable from its null at the longest horizon measured "
            f"({longest.horizon_minutes}m, p={longest.empirical_p})"
        )
    elif significant_later:
        status = "DECAYING"
        last = significant_later[-1]
        notes = (
            f"separable through {last.horizon_minutes}m and not at "
            f"{longest.horizon_minutes}m"
        )
    else:
        status = "ABSORBED"
        notes = (
            f"separable at {reference.horizon_minutes}m and at no later "
            "horizon; the price had finished moving before the reaction could "
            "be observed, let alone acted on"
        )

    half_life: Decimal | None = None
    if reference_live:
        previous = points[0]
        for point in later:
            if point.persistence == HALF:
                # An exact crossing is a measured point. Routing it through
                # log/exp would return 4.999999999999999 for 5.
                half_life = Decimal(point.horizon_minutes)
                break
            if point.persistence < HALF:
                half_life = _interpolate_log(
                    previous.horizon_minutes,
                    previous.persistence,
                    point.horizon_minutes,
                    point.persistence,
                    HALF,
                )
                break
            previous = point

    last_significant = (
        significant_later[-1].horizon_minutes
        if significant_later
        else (reference.horizon_minutes if reference_live else None)
    )

    return PersistenceCurve(
        cell=cell,
        source=source,
        instrument=instrument,
        reference_horizon_minutes=reference.horizon_minutes,
        reference_excess=reference.excess,
        points=tuple(points),
        status=status,
        half_life_minutes=half_life,
        last_significant_minutes=last_significant,
        control_days=control_days,
        p_floor=p_floor,
        notes=notes,
    )
