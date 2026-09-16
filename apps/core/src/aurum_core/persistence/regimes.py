"""Phase 2 — regimes, defined by what can be observed rather than named.

The brief asks whether information survives longer in high volatility, in
trends, and in risk-on conditions. Two of those are computable from price.
The third is a narrative, and this module refuses to treat it as anything
else.

**M103's rule, carried forward.** That milestone rejected retail,
institutional and market-maker classifications because none was directly
observable — the labels were interpretations wearing the costume of data.
"Risk on" is the same shape of claim. What can be observed is the sign of
one asset's trailing return minus another's; what cannot be observed is
whether anyone felt risk-seeking. So `CROSS_ASSET` carries the observable
rule in `RegimeDefinition.basis`, and the friendly labels `ON` and `OFF`
are a reader's convenience that the evidence never rests on.

**Every cut is a quantile of the observed distribution.** Not a number, not
a round figure, not a level from a textbook: the median for a two-way split
and terciles for three. This matters more than it looks. A hand-chosen
volatility threshold is the single easiest way to manufacture a regime
result — move it until the two sides differ — and a quantile removes the
choice entirely. The cost is that the sides are balanced by construction
and cannot show "volatility was high all year"; that is a property of the
question, not a defect, and `RegimeDefinition.cut_value` reports where the
data actually put the boundary.

**Regimes are measured on a trailing window that closes before the event.**
An event's regime must be knowable at the moment the event arrives. A
window that extends past it would classify the event using its own
reaction, which is the purest form of look-ahead available here and would
make every large event land in the high-volatility bucket by construction.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import pairwise

from aurum_core.persistence.models import (
    PersistenceError,
    RegimeDefinition,
    RegimeKind,
    RegimeSide,
)

DEFAULT_LOOKBACK_MINUTES = 1440
"""One calendar day of trailing bars. Disclosed as a round number and used
identically for every regime so the three are comparable; the sensitivity
of any finding to this choice is a question for the run, not a constant to
tune here."""

MIN_LOOKBACK_BARS = 30
"""[RESEARCH DEFAULT — UNVALIDATED] Below this a realised volatility or an
autocorrelation is dominated by its own sampling error and the resulting
regime label is close to a coin flip."""


def realised_volatility(returns: Sequence[Decimal]) -> Decimal:
    """Root mean square of the returns. No mean subtraction.

    Over a trailing intraday window the mean return is indistinguishable
    from zero and estimating it costs a degree of freedom while adding
    noise. RMS is the standard intraday convention for the same reason.
    """
    if len(returns) < 2:
        raise PersistenceError("realised volatility needs at least two returns")
    total = sum((r * r for r in returns), Decimal(0))
    return Decimal(str(math.sqrt(float(total / Decimal(len(returns))))))


def first_autocorrelation(returns: Sequence[Decimal]) -> Decimal:
    """Lag-1 autocorrelation — positive trends, negative mean-reverts.

    This is the observable that separates "trending" from "mean reverting"
    without anyone deciding what a trend looks like. It is computed on the
    trailing window only.
    """
    n = len(returns)
    if n < 3:
        raise PersistenceError("autocorrelation needs at least three returns")
    mean = sum(returns, Decimal(0)) / Decimal(n)
    centred = [r - mean for r in returns]
    denominator = sum((c * c for c in centred), Decimal(0))
    if denominator <= 0:
        return Decimal(0)
    numerator = sum((centred[i] * centred[i + 1] for i in range(n - 1)), Decimal(0))
    return numerator / denominator


def quantile(values: Sequence[Decimal], fraction: Decimal) -> Decimal:
    """The value at `fraction` of the sorted distribution.

    The boundary comes from the data. Nothing here is a level anyone chose,
    which is the whole point of the module.
    """
    if not values:
        raise PersistenceError("cannot take a quantile of nothing")
    if fraction < 0 or fraction > 1:
        raise PersistenceError(f"fraction {fraction} is outside [0, 1]")
    ordered = sorted(values)
    index = int(Decimal(len(ordered)) * fraction)
    return ordered[min(index, len(ordered) - 1)]


def _returns_in_window(
    series: Sequence[tuple[datetime, Decimal]],
    end: datetime,
    lookback_minutes: int,
) -> list[Decimal]:
    """One-bar returns strictly before `end`, within the lookback.

    Strictly before: a bar at the event minute is the event, and including
    it would let the reaction classify its own regime.
    """
    start = end - timedelta(minutes=lookback_minutes)
    window = [(t, p) for t, p in series if start <= t < end]
    out: list[Decimal] = []
    for (_t0, p0), (_t1, p1) in pairwise(window):
        if p0 > 0:
            out.append((p1 - p0) / p0)
    return out


def classify_events(
    event_times: Sequence[datetime],
    series: Sequence[tuple[datetime, Decimal]],
    *,
    kind: RegimeKind,
    basis: str,
    lookback_minutes: int = DEFAULT_LOOKBACK_MINUTES,
    reference: Sequence[tuple[datetime, Decimal]] | None = None,
) -> tuple[RegimeDefinition, dict[datetime, RegimeSide]]:
    """Assign each event a regime side, using only what preceded it.

    `VOLATILITY` splits on trailing realised volatility. `TREND` splits on
    trailing lag-1 autocorrelation. `CROSS_ASSET` splits on the trailing
    return of `series` minus that of `reference` — the observable behind the
    risk-on / risk-off labels, and the reason `reference` exists.

    Events whose trailing window holds too few bars are **omitted from the
    mapping** rather than assigned a default. A default side would put every
    quiet-data event in one bucket and call it a regime.
    """
    if not event_times:
        raise PersistenceError("cannot classify an empty event set")
    if lookback_minutes <= 0:
        raise PersistenceError("lookback must be positive")
    if kind == "CROSS_ASSET" and reference is None:
        raise PersistenceError(
            "a CROSS_ASSET regime is the difference between two instruments' "
            "trailing returns; it needs a reference series, and without one "
            "the label would be an assertion rather than an observation"
        )

    statistic: dict[datetime, Decimal] = {}
    for when in sorted(set(event_times)):
        returns = _returns_in_window(series, when, lookback_minutes)
        if len(returns) < MIN_LOOKBACK_BARS:
            continue
        if kind == "VOLATILITY":
            statistic[when] = realised_volatility(returns)
        elif kind == "TREND":
            statistic[when] = first_autocorrelation(returns)
        else:
            assert reference is not None  # guarded above
            other = _returns_in_window(reference, when, lookback_minutes)
            if len(other) < MIN_LOOKBACK_BARS:
                continue
            statistic[when] = sum(returns, Decimal(0)) - sum(other, Decimal(0))

    if len(statistic) < 2:
        raise PersistenceError(
            f"only {len(statistic)} events have a usable {lookback_minutes}-"
            f"minute trailing window (MIN_LOOKBACK_BARS={MIN_LOOKBACK_BARS}); "
            "a regime split needs both sides populated"
        )

    cut = quantile(list(statistic.values()), Decimal("0.5"))
    high: RegimeSide
    low: RegimeSide
    if kind == "VOLATILITY":
        high, low = "HIGH", "LOW"
    elif kind == "TREND":
        high, low = "TRENDING", "MEAN_REVERTING"
    else:
        high, low = "ON", "OFF"

    mapping = {
        when: (high if value > cut else low) for when, value in statistic.items()
    }
    definition = RegimeDefinition(
        kind=kind,
        basis=basis,
        lookback_minutes=lookback_minutes,
        cut_rule="median of the observed distribution over the event set",
        cut_value=cut,
    )
    return definition, mapping
