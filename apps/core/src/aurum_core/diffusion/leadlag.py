"""Does one market move before another?

This is the module most likely to produce a false discovery, so its
defences are listed before its arithmetic.

**1. Lags are wall-clock, never index offsets.** The obvious implementation
aligns two instruments on their shared bars, puts them in arrays, and
shifts one array by `k`. Inside a session that is a `k`-minute lag; across a
session boundary the same shift is a seventeen-hour lag. Every pairing here
is built by timestamp — `t` against `t + L` minutes, both required to be
present — so a lag means the same thing everywhere in the sample.

**2. A return must span one bar, not one gap.** A "return" computed across
an overnight close is an overnight move wearing a one-minute label, and a
handful of them dominate any correlation they enter. Only moves between
consecutive bars at the series' own modal spacing are used.

**3. The markets must have been open together.** `SynchronisedWindow`
measures the genuine overlap and `MIN_OVERLAP_FRACTION` refuses a pair
without one. The probe behind this: on 2024-06-17 SPY and TLT each return
390 one-minute bars confined to 13:00-19:59 UTC while EUR/USD and BTC/USD
each return 1,439 covering the whole day. Compared on a shared clock with
the closed hours filled in as zero returns, FX leads equities every time,
and it is not leading — it is open.

**4. Autocorrelation makes any two persistent series cross-correlate.** So
the statistic is read against a rotation null: the follower's returns are
rotated within the shared sequence, preserving their own autocorrelation and
destroying only the alignment with the leader.

**5. Scanning lags is itself a search.** The observed statistic is the
largest absolute correlation over the whole ladder, and each rotation is
allowed the same ladder. Scanning seventeen lags is paid for inside the
test.

**What this cannot rule out — stated plainly.** Nonsynchronous trading
produces genuine lag-one cross-correlation between two instruments with no
information flow whatsoever, simply because their last prints land at
different moments within the same minute. A rotation null does *not* remove
it: the effect is real in the data and rotation destroys it along with
everything else, so it reads as significant. `correlation_at_zero` is
carried on every result and `governance` requires the lagged relationship to
*exceed* the contemporaneous one, which is the strictest available defence
and still not a proof of information flow. Any `LEADING` verdict from this
module is a claim about measured precedence, not about causation.

**Float boundary, disclosed.** Correlations are accumulated in float. The
platform's exact-`Decimal` rule exists for money, where a rounding error is
a real loss; a correlation has no such property, and 17 lags by 200
rotations over tens of thousands of pairs is not affordable in `Decimal`.
The same boundary `causal_discovery.normal_cdf` crosses, for the same
reason. Results convert back to `Decimal` and a replay reproduces them
exactly.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from itertools import pairwise

from aurum_core.diffusion.models import (
    DiffusionError,
    LeadLagResult,
    SynchronisedWindow,
)
from aurum_core.diffusion.reaction import bar_spacing_minutes

LAG_LADDER_MINUTES: tuple[int, ...] = (0, 1, 2, 3, 5, 10, 15, 30, 60)
"""Scanned in both directions, giving seventeen signed lags. Geometric
rather than contiguous: a contiguous scan of every minute to an hour is 121
tests whose neighbours are near-identical, which buys resolution nobody can
interpret at the cost of a null that must beat 121 attempts."""

DEFAULT_ROTATIONS = 200
MIN_SHARED = 1000
"""[RESEARCH DEFAULT — UNVALIDATED] Paired observations below which a
correlation is not worth reading. Roughly three trading days of one-minute
overlap."""

MIN_OVERLAP_FRACTION = Decimal("0.5")
"""[RESEARCH DEFAULT — UNVALIDATED] Of the *smaller* series' usable returns,
the fraction that must be shared. Two markets that coincide for under half
of the shorter one's life are not being compared; a slice of one is being
compared to a slice of the other."""

STABILITY_BLOCKS = 5
"""Contiguous sub-periods used to ask whether a lead is one effect or one
episode. M105's lesson, where a single instrument carried a combined z of
19.48 on its own."""


def _minute(when: datetime) -> int:
    return int(when.timestamp() // 60)


def _one_bar_returns(
    series: Sequence[tuple[datetime, Decimal]], spacing: int
) -> dict[int, float]:
    """Returns between consecutive bars exactly `spacing` minutes apart.

    Keyed by the minute the move *completed*. Moves spanning a longer gap
    are dropped rather than kept — an overnight gap is not a one-minute
    return, and a few of them would dominate any correlation.
    """
    out: dict[int, float] = {}
    for (earlier, start), (later, end) in pairwise(series):
        if int((later - earlier).total_seconds() // 60) != spacing:
            continue
        if start <= 0:
            raise DiffusionError(
                f"non-positive price {start} at {earlier.isoformat()}; "
                "a return is undefined there"
            )
        out[_minute(later)] = float((end - start) / start)
    return out


def synchronise(
    left_series: Sequence[tuple[datetime, Decimal]],
    right_series: Sequence[tuple[datetime, Decimal]],
    *,
    left: str,
    right: str,
) -> SynchronisedWindow:
    """The bars two instruments genuinely share, counted before any test.

    Exposed separately so a scan can report what it refused and why, rather
    than silently returning fewer pairs than a reader expects.
    """
    left_spacing = bar_spacing_minutes([t for t, _ in left_series])
    right_spacing = bar_spacing_minutes([t for t, _ in right_series])
    if left_spacing != right_spacing:
        raise DiffusionError(
            f"{left} has {left_spacing}-minute bars and {right} has "
            f"{right_spacing}; a lag ladder in minutes means different things "
            "on the two grids and the comparison is not well posed"
        )
    left_returns = _one_bar_returns(left_series, left_spacing)
    right_returns = _one_bar_returns(right_series, right_spacing)
    return SynchronisedWindow(
        left=left,
        right=right,
        shared_timestamps=len(set(left_returns) & set(right_returns)),
        left_total=len(left_returns),
        right_total=len(right_returns),
    )


def _correlate(
    xs: list[float],
    ys: list[float],
    left_index: list[int],
    right_index: list[int],
    offset: int,
    n: int,
) -> float:
    """Pearson correlation over a precomputed pairing, with `ys` rotated.

    The index lists are built once per lag and reused across every rotation,
    which is what makes the null affordable: a rotation changes which value
    sits at a position, never which positions are paired.
    """
    count = len(left_index)
    if count < 2:
        return 0.0
    sum_x = sum_y = sum_xx = sum_yy = sum_xy = 0.0
    for i, j in zip(left_index, right_index, strict=True):
        x = xs[i]
        y = ys[(j + offset) % n]
        sum_x += x
        sum_y += y
        sum_xx += x * x
        sum_yy += y * y
        sum_xy += x * y
    total = float(count)
    covariance = sum_xy - sum_x * sum_y / total
    spread_x = sum_xx - sum_x * sum_x / total
    spread_y = sum_yy - sum_y * sum_y / total
    if spread_x <= 0 or spread_y <= 0:
        return 0.0
    return covariance / math.sqrt(spread_x * spread_y)


def measure_lead_lag(
    left_series: Sequence[tuple[datetime, Decimal]],
    right_series: Sequence[tuple[datetime, Decimal]],
    *,
    left: str,
    right: str,
    family_size: int,
    lags: Sequence[int] = LAG_LADDER_MINUTES,
    rotations: int = DEFAULT_ROTATIONS,
    blocks: int = STABILITY_BLOCKS,
) -> LeadLagResult:
    """Measure precedence between two instruments. The verdict is `governance`'s.

    Returns a result with `status="UNDETERMINED"` and no failures recorded:
    measurement and verdict are kept apart so a number cannot be produced by
    the same code that decides whether to believe it. Pass the result to
    `governance.classify` to get a status.
    """
    if left == right:
        raise DiffusionError(
            f"cannot measure {left} against itself; M104 shipped a condition "
            "that used EUR/USD as its own cross-market reference and it fired "
            "on every bar"
        )
    if rotations < 20:
        raise DiffusionError(
            "at least 20 rotations are needed for an empirical p below 0.05 "
            "to be expressible at all"
        )
    if blocks < 2:
        raise DiffusionError("stability needs at least two sub-periods")

    window = synchronise(left_series, right_series, left=left, right=right)
    spacing = bar_spacing_minutes([t for t, _ in left_series])
    left_returns = _one_bar_returns(left_series, spacing)
    right_returns = _one_bar_returns(right_series, spacing)

    shared = sorted(set(left_returns) & set(right_returns))
    if len(shared) < MIN_SHARED:
        raise DiffusionError(
            f"{left} and {right} share {len(shared)} usable returns, below "
            f"MIN_SHARED={MIN_SHARED}; {window.left_total} and "
            f"{window.right_total} were available separately"
        )
    if window.overlap_fraction < MIN_OVERLAP_FRACTION:
        raise DiffusionError(
            f"{left} and {right} overlap on {window.overlap_fraction:.3f} of "
            f"the smaller series, below MIN_OVERLAP_FRACTION="
            f"{MIN_OVERLAP_FRACTION}; these two markets are not open together "
            "often enough for precedence between them to mean anything"
        )

    signed_lags = sorted(set(lags) | {-lag for lag in lags})
    n = len(shared)
    base = shared[0]
    widest = max(abs(lag) for lag in signed_lags)
    slots = [-1] * (shared[-1] - base + widest + 1)
    for position, minute in enumerate(shared):
        slots[minute - base] = position
    xs = [left_returns[m] for m in shared]
    ys = [right_returns[m] for m in shared]

    # Pairings are built once per lag by wall-clock time and reused by every
    # rotation and every stability block.
    pairings: dict[int, tuple[list[int], list[int]]] = {}
    for lag in signed_lags:
        lefts: list[int] = []
        rights: list[int] = []
        for position, minute in enumerate(shared):
            target = minute - base + lag
            if target < 0 or target >= len(slots):
                continue
            other = slots[target]
            if other >= 0:
                lefts.append(position)
                rights.append(other)
        pairings[lag] = (lefts, rights)

    observed: dict[int, float] = {
        lag: _correlate(xs, ys, *pairings[lag], 0, n) for lag in signed_lags
    }
    best_lag = max(signed_lags, key=lambda lag: (abs(observed[lag]), -abs(lag)))
    best_correlation = observed[best_lag]
    peak = abs(best_correlation)

    null_peaks: list[float] = []
    for rotation in range(rotations):
        offset = (n * (rotation + 1)) // (rotations + 1)
        if offset == 0:
            continue
        null_peaks.append(
            max(
                abs(_correlate(xs, ys, *pairings[lag], offset, n))
                for lag in signed_lags
            )
        )
    if not null_peaks:
        raise DiffusionError("rotation null is empty")
    ordered_null = sorted(null_peaks)
    beaten = sum(1 for value in null_peaks if value >= peak)

    # Stability: does each sub-period agree on the direction?
    aggregate_sign = (best_lag > 0) - (best_lag < 0)
    agreeing = 0
    size = n // blocks
    for block in range(blocks):
        low = block * size
        high = n if block == blocks - 1 else (block + 1) * size
        block_best = 0
        block_peak = -1.0
        for lag in signed_lags:
            lefts, rights = pairings[lag]
            sub_left = [i for i in lefts if low <= i < high]
            if len(sub_left) < 2:
                continue
            sub_right = [
                j for i, j in zip(lefts, rights, strict=True) if low <= i < high
            ]
            value = abs(_correlate(xs, ys, sub_left, sub_right, 0, n))
            if value > block_peak:
                block_peak = value
                block_best = lag
        if ((block_best > 0) - (block_best < 0)) == aggregate_sign:
            agreeing += 1

    leader, follower = (left, right) if best_lag >= 0 else (right, left)
    return LeadLagResult(
        leader=leader,
        follower=follower,
        best_lag_minutes=abs(best_lag),
        correlation_at_best_lag=Decimal(str(best_correlation)),
        correlation_at_zero=Decimal(str(observed[0])),
        null_median=Decimal(str(ordered_null[len(ordered_null) // 2])),
        null_max=Decimal(str(ordered_null[-1])),
        empirical_p=Decimal(1 + beaten) / Decimal(1 + len(null_peaks)),
        n_shared=n,
        overlap_fraction=window.overlap_fraction,
        lags_scanned=len(signed_lags),
        family_size=family_size,
        stability=Decimal(agreeing) / Decimal(blocks),
        status="UNDETERMINED",
    )
