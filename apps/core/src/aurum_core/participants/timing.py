"""The three timestamps every participant source must declare."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class SourceTiming:
    """When a participant observation happened, and when it became knowable.

    `observation` is when the measured thing occurred — the Tuesday a COT
    position was held. `public_availability` is when a participant could have
    acted on it — the Friday it was released. Only the second one may gate a
    feature, which is what `effective` returns.

    Keeping both is not bookkeeping: the gap between them is exactly the
    information a naive join steals.
    """

    source: str
    observation: datetime
    public_availability: datetime

    def __post_init__(self) -> None:
        if self.public_availability < self.observation:
            raise ValueError(
                f"{self.source}: public_availability "
                f"({self.public_availability.isoformat()}) precedes observation "
                f"({self.observation.isoformat()}) — a thing cannot be knowable "
                f"before it happens"
            )

    @property
    def effective(self) -> datetime:
        """The earliest state evaluation time that may carry this observation."""
        return self.public_availability

    @property
    def publication_lag(self) -> float:
        """Seconds between the thing happening and anyone being able to know it."""
        return (self.public_availability - self.observation).total_seconds()

    def visible_at(self, evaluation_time: datetime) -> bool:
        """Was this observation public at `evaluation_time`?"""
        return self.effective <= evaluation_time
