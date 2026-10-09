"""COT positioning features, attached on publication date only (M92 Part 6A).

The CFTC Commitments of Traders report carries two dates. The snapshot date is
the Tuesday positions were held; the release date is the Friday the public could
read them. Attaching on the snapshot date gives a state three days of
information nobody had — and M89 measured that this affects **60.84%** of corpus
rows.

This module attaches on release date, via bisect over release-ordered reports,
so a lookup returns the newest report a participant could actually have read.
"""

from __future__ import annotations

import bisect
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from aurum_core.participants.normalisation import (
    trailing_diff,
    trailing_percentile,
)

DEFAULT_TRAILING_WEEKS = 156
"""Three years of weekly reports for the trailing percentile reference."""


@dataclass(frozen=True, slots=True)
class CotFeatures:
    """Participant positioning as it was knowable at one evaluation time."""

    available: bool
    release_date: str | None = None
    snapshot_date: str | None = None
    net_raw: float | None = None
    net_percentile: float | None = None
    velocity: float | None = None
    acceleration: float | None = None
    open_interest: float | None = None
    staleness_days: int | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "cot_available": self.available,
            "cot_release_date": self.release_date,
            "cot_snapshot_date": self.snapshot_date,
            "cot_net_raw": self.net_raw,
            "cot_net_percentile": self.net_percentile,
            "cot_velocity": self.velocity,
            "cot_acceleration": self.acceleration,
            "cot_open_interest": self.open_interest,
            "cot_staleness_days": self.staleness_days,
        }


def _days_between(a: str, b: str) -> int:
    ya, ma, da = (int(x) for x in a[:10].split("-"))
    yb, mb, db = (int(x) for x in b[:10].split("-"))
    return (date(yb, mb, db) - date(ya, ma, da)).days


class CotAttacher:
    """Attaches the newest COT report that was public at a given time.

    `rows` must carry `release_date` (publication), `date` (snapshot),
    `noncomm_long` and `noncomm_short`. Rows without a release date are dropped
    and counted in `dropped_no_release` rather than silently assumed.

    Velocity and acceleration are first and second differences of net
    positioning across *reports*, not across calendar time. Both are computable
    the moment a report is released — report i's velocity needs reports i and
    i-1, both already public — so neither introduces lookahead.
    """

    def __init__(
        self,
        rows: Sequence[dict[str, Any]],
        *,
        trailing_weeks: int = DEFAULT_TRAILING_WEEKS,
        min_obs: int | None = None,
    ) -> None:
        clean = [r for r in rows if r.get("release_date")]
        clean.sort(key=lambda r: r["release_date"])
        self.dropped_no_release = len(rows) - len(clean)
        self._rows = clean
        self._release = [r["release_date"] for r in clean]

        if any(
            _days_between(r["date"], r["release_date"]) < 0
            for r in clean
            if r.get("date")
        ):
            raise ValueError(
                "a COT row is released before its own snapshot date — "
                "the source's date fields are swapped or corrupt"
            )

        self._net = [
            float(r["noncomm_long"]) - float(r["noncomm_short"]) for r in clean
        ]
        self._percentile = trailing_percentile(
            self._net,
            trailing_weeks,
            min_obs=trailing_weeks if min_obs is None else min_obs,
        )
        self._velocity = trailing_diff(self._net)
        self._acceleration = trailing_diff(self._velocity)

    def __len__(self) -> int:
        return len(self._rows)

    def at(self, evaluation_date: str) -> CotFeatures:
        """The newest report released at or before `evaluation_date`.

        `evaluation_date` is compared as an ISO string, so it must be
        ISO-8601 and in the same timezone convention as the release dates.
        """
        i = bisect.bisect_right(self._release, evaluation_date[:10]) - 1
        if i < 0:
            return CotFeatures(available=False)
        r = self._rows[i]
        return CotFeatures(
            available=True,
            release_date=r["release_date"],
            snapshot_date=r.get("date"),
            net_raw=self._net[i],
            net_percentile=self._percentile[i],
            velocity=self._velocity[i],
            acceleration=self._acceleration[i],
            open_interest=r.get("open_interest"),
            staleness_days=_days_between(r["release_date"], evaluation_date),
        )
