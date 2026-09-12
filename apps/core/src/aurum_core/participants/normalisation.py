"""Strictly trailing normalisation (rule N-TRAIL).

Every level-like participant quantity is non-stationary. Tick activity moves by
14x across adjacent quarters; COT open interest trends for years. Ranking such a
series against its whole history encodes the calendar into the feature: an
observation from a high-activity year scores high because of *when* it is, not
*what* it is. EDC-01 hit this as a Simpson's paradox on `close_price`.

Everything here is backward-only. Index i is ranked against [i-window, i-1] and
never against itself or anything after it.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence

MIN_TRAIL = 200
"""Observations required before any trailing statistic is emitted.

Below this a percentile is mostly an artifact of how few points it ranks
against, so `None` is returned instead. `None` is a usable value — it means
"not yet knowable" — whereas a percentile from nine observations silently is not.
"""


def trailing_percentile(
    values: Sequence[float],
    window: int,
    min_obs: int = MIN_TRAIL,
) -> list[float | None]:
    """Percentile of each value within the preceding `window` values.

    Returns `None` for any position with fewer than `min_obs` prior
    observations. The value at i is never included in its own reference set.
    """
    if window < 1:
        raise ValueError(f"window must be >= 1; got {window}")
    if min_obs < 1:
        raise ValueError(f"min_obs must be >= 1; got {min_obs}")
    out: list[float | None] = [None] * len(values)
    buf: deque[float] = deque()
    for i, v in enumerate(values):
        if len(buf) >= min_obs:
            out[i] = sum(1 for x in buf if x < v) / len(buf)
        buf.append(v)
        if len(buf) > window:
            buf.popleft()
    return out


def trailing_zscore(
    values: Sequence[float],
    window: int,
    min_obs: int = MIN_TRAIL,
) -> list[float | None]:
    """Z-score of each value against the preceding `window` values.

    Uses a rolling sum and sum-of-squares, so it is O(n) rather than O(n*window).
    Returns `None` where history is short or the trailing standard deviation is
    zero — a z-score against a constant window is undefined, not infinite.
    """
    if window < 1:
        raise ValueError(f"window must be >= 1; got {window}")
    out: list[float | None] = [None] * len(values)
    buf: deque[float] = deque()
    total = 0.0
    total_sq = 0.0
    for i, v in enumerate(values):
        n = len(buf)
        if n >= min_obs:
            mean = total / n
            var = total_sq / n - mean * mean
            if var > 1e-18:
                out[i] = (v - mean) / math.sqrt(var)
        buf.append(v)
        total += v
        total_sq += v * v
        if len(buf) > window:
            old = buf.popleft()
            total -= old
            total_sq -= old * old
    return out


def trailing_diff(values: Sequence[float | None], lag: int = 1) -> list[float | None]:
    """First difference at `lag`, backward-only.

    `None` propagates: a difference involving an unknown value is unknown, not
    zero.
    """
    if lag < 1:
        raise ValueError(f"lag must be >= 1; got {lag}")
    out: list[float | None] = [None] * len(values)
    for i in range(lag, len(values)):
        a, b = values[i], values[i - lag]
        if a is not None and b is not None:
            out[i] = a - b
    return out
