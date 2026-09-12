"""Participant Feature Layer (M92 Part 6).

Attaches what market participants were doing to a sampled market state, under
one rule that the rest of this package exists to enforce:

    A feature may only use information that was PUBLIC at the state's own
    evaluation time.

Three timestamps are tracked for every source, because conflating them is how
positioning data leaks:

    observation           when the measured thing happened
    public_availability   when a participant could have known it
    effective             the earliest state that may carry it
                          (== public_availability, always)

COT is the case that motivated this. The CFTC snapshot is Tuesday and
publication is Friday, so joining on the snapshot date uses information three
days before anyone had it. M89 measured the damage: **60.84%** of corpus rows
carry leaked information under a naive snapshot-date join.

Normalisation follows two rules the programme paid to learn:

    N-TRAIL   level-like quantities become strictly trailing percentiles.
              The tick-activity series is non-stationary by 14x across adjacent
              quarters, so a global ranking encodes the calendar.
    N-RAW     magnitude work uses raw returns, never ATR-normalised ones. The
              ATR denominator inverts the sign of every volatility-correlated
              relationship (4 of 4 tested cells).

This package is pure: no database, no network, no configuration. Callers supply
data and receive features. That is deliberate — it is the layer most likely to
be wrong in a way that looks right, so it must be testable in isolation.
"""

from aurum_core.participants.activity import ActivityRegime, TickActivityAttacher
from aurum_core.participants.cot import CotAttacher, CotFeatures
from aurum_core.participants.cross_market import CrossMarketAttacher
from aurum_core.participants.leakage import LeakageReport, validate_no_leakage
from aurum_core.participants.normalisation import (
    MIN_TRAIL,
    trailing_percentile,
    trailing_zscore,
)
from aurum_core.participants.timing import SourceTiming

__all__ = [
    "MIN_TRAIL",
    "ActivityRegime",
    "CotAttacher",
    "CotFeatures",
    "CrossMarketAttacher",
    "LeakageReport",
    "SourceTiming",
    "TickActivityAttacher",
    "trailing_percentile",
    "trailing_zscore",
    "validate_no_leakage",
]
