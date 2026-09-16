"""How long an event's effect stays visible.

**The confound this module is built around, stated before anything else.**
A reaction curve's excess ratio falls toward 1 as the horizon grows *even
when the price jumped and never came back*. The reason is arithmetic, not
markets: a permanent 100 bp displacement is enormous next to an ordinary
one-minute move and invisible next to an ordinary five-day move, because
the baseline window grows around a fixed displacement until the two cannot
be told apart. The synthetic check behind this module makes it concrete — a
one-off permanent +100 bp jump, injected with no reversal whatsoever,
produces excess ratios of 17.6, 8.1, 4.5, 2.0, 0.96 across the first five
horizons. Read naively that is a beautiful decay curve for information
that never decayed at all.

So `absorption_minutes` here means exactly one thing: **the horizon beyond
which the event window is no longer distinguishable from an ordinary
window.** It is a statement about what remains detectable, not about what
remains true. `signed_at_peak_bps` and `signed_at_longest_bps` are carried
on the profile so the two cases can be told apart — a signed response that
holds its size and sign is a permanent repricing that the absolute measure
has merely lost the power to see; one that decays toward zero is a genuine
reversal.

**Absorption is defined by the null, not by a tolerance.** The first draft
of this module used "excess ratio within 10% of 1", which is a threshold,
and a threshold on a research statistic is a parameter waiting to be tuned
until the answer is interesting. Instead a horizon counts as absorbed when
its own null p rises above `ABSORPTION_ALPHA` — the response there is not
separable from the same events placed at the same clock time on other days.
The number that decides is the same one the rest of the platform gates on.
"""

from __future__ import annotations

import math
from decimal import Decimal

from aurum_core.diffusion.models import DecayProfile, DiffusionError, ReactionCurve

ABSORPTION_ALPHA = Decimal("0.05")
"""A horizon is absorbed once its own null p exceeds this. The same
0.05 the platform gates on everywhere else, for the same reason
`causal_discovery.DEFAULT_ALPHA` is one value: a platform with several
significance bars would eventually quote whichever one passed."""


def _interpolate_log_horizon(
    lower_minutes: int,
    lower_excess: Decimal,
    upper_minutes: int,
    upper_excess: Decimal,
    target: Decimal,
) -> Decimal:
    """Where between two horizons the curve crosses `target`.

    Interpolation is linear in `log(horizon)` because the horizons are
    geometric — 1, 5, 15, 60, 240, 1440, 7200. Interpolating linearly in
    minutes would put the crossing between 1,440 and 7,200 almost at 1,440
    regardless of the values, which is an artefact of the spacing rather
    than a measurement.
    """
    if upper_excess == lower_excess:
        return Decimal(lower_minutes)
    span = Decimal(str(math.log(upper_minutes) - math.log(lower_minutes)))
    fraction = (lower_excess - target) / (lower_excess - upper_excess)
    crossing = Decimal(str(math.log(lower_minutes))) + span * fraction
    return Decimal(str(math.exp(float(crossing))))


def build_decay_profile(curve: ReactionCurve) -> DecayProfile:
    """Derive absorption and half-life from a measured reaction curve.

    Nothing is re-measured here. Every number is a reading of the curve the
    reaction engine already produced, so a profile can never disagree with
    the curve it came from.
    """
    if not curve.points:
        raise DiffusionError("cannot profile a curve with no horizons")
    if any(p.empirical_p is None for p in curve.points):
        raise DiffusionError(
            "a decay profile needs each horizon's own null p; absorption "
            "is defined by the null rather than by a tolerance, and a curve "
            "measured without per-horizon nulls cannot supply it"
        )

    ordered = sorted(curve.points, key=lambda p: p.horizon_minutes)
    decay_curve = tuple((p.horizon_minutes, p.excess_ratio) for p in ordered)

    peak = max(ordered, key=lambda p: (p.excess_ratio, -p.horizon_minutes))
    after_peak = [p for p in ordered if p.horizon_minutes > peak.horizon_minutes]

    # Nothing to describe unless the peak itself beat its null. A curve that
    # never rose above what the same clock time on other days produces has
    # no decay to describe: the
    # crossing points would be readings of noise, so they are `None` and the
    # p that says so is carried on the profile.
    assert peak.empirical_p is not None  # guarded above
    detected = peak.empirical_p <= ABSORPTION_ALPHA

    # Absorption: the first horizon past the peak that the null explains.
    absorption: Decimal | None = None
    if detected:
        for point in after_peak:
            assert point.empirical_p is not None  # guarded above
            if point.empirical_p > ABSORPTION_ALPHA:
                absorption = Decimal(point.horizon_minutes)
                break

    # Half-life: where the excess falls halfway from its peak to 1, which is
    # the no-information level. Halfway to *zero* would be a different and
    # meaningless target — an excess ratio of 0 is not "no reaction", it is
    # a market that stopped moving entirely.
    half_life: Decimal | None = None
    if detected and peak.excess_ratio > 1:
        target = (peak.excess_ratio + Decimal(1)) / Decimal(2)
        previous = peak
        for point in after_peak:
            if point.excess_ratio <= target:
                half_life = _interpolate_log_horizon(
                    previous.horizon_minutes,
                    previous.excess_ratio,
                    point.horizon_minutes,
                    point.excess_ratio,
                    target,
                )
                break
            previous = point

    shortest = ordered[0]
    instant = (
        peak.horizon_minutes == shortest.horizon_minutes
        and len(ordered) > 1
        and absorption is not None
        and absorption == Decimal(ordered[1].horizon_minutes)
    )

    return DecayProfile(
        source=curve.source,
        instrument=curve.instrument,
        half_life_minutes=half_life,
        absorption_minutes=absorption,
        peak_horizon_minutes=peak.horizon_minutes,
        peak_excess=peak.excess_ratio,
        decay_curve=decay_curve,
        absorbed_instantly=instant,
        peak_empirical_p=peak.empirical_p,
        signed_at_peak_bps=peak.signed_excess_bps,
        signed_at_longest_bps=ordered[-1].signed_excess_bps,
    )
