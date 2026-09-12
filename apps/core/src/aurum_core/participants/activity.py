"""Tick-activity features from trailing windows only (M92 Part 6B).

`volume` on an LSE candle is the NUMBER OF TICKS in that candle, not a traded
size — verified directly, a 1-minute bar containing 224 ticks carries
volume = 224 (data_quality/vendor_artifacts.yaml VA-006). It is a usable proxy
for quote-update frequency, and this module names it `activity` so nothing
downstream reads it as participation size.

The series is strongly non-stationary, so every statistic here is trailing.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from aurum_core.participants.normalisation import (
    MIN_TRAIL,
    trailing_percentile,
    trailing_zscore,
)

DEFAULT_WINDOW = 5760
"""20 sessions of 5-minute bars — the M89 tick-activity window."""


class ActivityRegime(StrEnum):
    """Terciles of the trailing activity distribution.

    The cuts are the terciles themselves, not chosen numbers: an observation is
    LOW if it sits below a third of its trailing window, HIGH above two thirds.
    That is a definition, so there is no parameter here to tune.
    """

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    UNKNOWN = "unknown"

    @classmethod
    def from_percentile(cls, pct: float | None) -> ActivityRegime:
        if pct is None:
            return cls.UNKNOWN
        if pct < 1 / 3:
            return cls.LOW
        if pct > 2 / 3:
            return cls.HIGH
        return cls.NORMAL


@dataclass(frozen=True, slots=True)
class ActivityFeatures:
    raw: float | None
    percentile: float | None
    zscore: float | None
    regime: ActivityRegime

    def as_dict(self) -> dict[str, Any]:
        return {
            "activity_raw": self.raw,
            "activity_percentile": self.percentile,
            "activity_zscore": self.zscore,
            "activity_regime": self.regime.value,
        }


class TickActivityAttacher:
    """Trailing percentile, z-score and regime for a tick-activity series.

    `values` must be in corpus order — the same order the states will be read
    in — because every statistic is positional and backward-looking. Passing an
    unsorted series produces features that look fine and are wrong, so the
    constructor takes the series once and indexes into it, rather than accepting
    ad-hoc lookups.
    """

    def __init__(
        self,
        values: Sequence[float],
        *,
        window: int = DEFAULT_WINDOW,
        min_obs: int = MIN_TRAIL,
    ) -> None:
        self._values = list(values)
        self._percentile = trailing_percentile(self._values, window, min_obs=min_obs)
        self._zscore = trailing_zscore(self._values, window, min_obs=min_obs)
        self.window = window
        self.min_obs = min_obs

    def __len__(self) -> int:
        return len(self._values)

    @property
    def warm_from(self) -> int:
        """First index at which a trailing statistic exists."""
        for i, p in enumerate(self._percentile):
            if p is not None:
                return i
        return len(self._values)

    def at(self, index: int) -> ActivityFeatures:
        if not 0 <= index < len(self._values):
            raise IndexError(
                f"index {index} outside the attached series of "
                f"{len(self._values)} observations"
            )
        pct = self._percentile[index]
        return ActivityFeatures(
            raw=self._values[index],
            percentile=pct,
            zscore=self._zscore[index],
            regime=ActivityRegime.from_percentile(pct),
        )
