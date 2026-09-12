"""M89 — participant-feature attachment for the state corpus.

Attaches participant-state information to every sampled market state under one
rule: **a feature may only use information that was public at the state's own
evaluation time.**

Three timestamps are tracked for every source, because conflating them is how
positioning data leaks:

  timestamp_of_observation    when the measured thing happened
  timestamp_of_public_availability   when a participant could have known it
  effective_timestamp         the earliest state that may carry it
                              (= timestamp_of_public_availability)

COT is the dangerous case: the CFTC snapshot is Tuesday, publication is Friday.
Joining on the snapshot uses information three days before anyone had it. The
vendor supplies `release_date`, so this is avoidable rather than a modelling
compromise -- and M86's Phase 1 study joined on it correctly.

Normalisation follows the two rules the programme paid for:
  N-TRAIL  level-like quantities become strictly trailing percentiles, because
           the tick-activity series is non-stationary by 14x across adjacent
           quarters and global ranking would encode calendar (EDC-01's
           close_price Simpson's paradox).
  N-RAW    magnitude studies use raw returns, never ATR-normalised ones; M86
           showed the ATR denominator inverts the sign of every
           volatility-correlated relationship.
"""

from __future__ import annotations

import bisect
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from itertools import pairwise

MIN_TRAIL = 200
"""Observations required before a trailing percentile is emitted at all."""


@dataclass(frozen=True, slots=True)
class SourceTiming:
    """The three timestamps M89 requires every participant source to declare."""

    source: str
    observation: datetime
    public_availability: datetime

    @property
    def effective(self) -> datetime:
        """The earliest state evaluation time that may carry this observation."""
        return self.public_availability

    def visible_at(self, evaluation_time: datetime) -> bool:
        return self.effective <= evaluation_time


def trailing_percentile(values, window: int, min_obs: int = MIN_TRAIL):
    """Percentile of each value within the preceding `window` values.

    Strictly backward: index i is ranked against [i-window, i-1] and never
    against itself or anything after it. Returns None until `min_obs` history
    exists, rather than emitting a percentile computed from a handful of points.
    """
    out: list[float | None] = [None] * len(values)
    buf: deque = deque()
    for i, v in enumerate(values):
        if len(buf) >= min_obs:
            out[i] = sum(1 for x in buf if x < v) / len(buf)
        buf.append(v)
        if len(buf) > window:
            buf.popleft()
    return out


class CotAttacher:
    """Attaches the most recent COT observation that was PUBLIC at a state.

    `rows` are the vendor's COT records; each must carry `release_date`. Rows
    are indexed by release date, so a lookup returns the newest report a
    participant could actually have read at `evaluation_time`.
    """

    def __init__(self, rows, trailing_weeks: int = 156) -> None:
        clean = [r for r in rows if r.get("release_date")]
        clean.sort(key=lambda r: r["release_date"])
        self._release = [r["release_date"] for r in clean]
        self._rows = clean
        nets = [r["noncomm_long"] - r["noncomm_short"] for r in clean]
        self._net = nets
        self._index = trailing_percentile(nets, trailing_weeks, min_obs=trailing_weeks)
        self.dropped_no_release = len(rows) - len(clean)

    def at(self, evaluation_date: str) -> dict:
        """Newest COT report released at or before `evaluation_date`."""
        i = bisect.bisect_right(self._release, evaluation_date) - 1
        if i < 0:
            return {"cot_available": False}
        r = self._rows[i]
        return {
            "cot_available": True,
            "cot_release_date": r["release_date"],
            "cot_snapshot_date": r["date"],
            "cot_net_raw": self._net[i],
            "cot_index": self._index[i],
            "cot_open_interest": r.get("open_interest"),
            "cot_staleness_days": _days_between(r["release_date"], evaluation_date),
        }


def _days_between(a: str, b: str) -> int:
    from datetime import date

    ya, ma, da = (int(x) for x in a[:10].split("-"))
    yb, mb, db = (int(x) for x in b[:10].split("-"))
    return (date(yb, mb, db) - date(ya, ma, da)).days


@dataclass
class CrossMarketAttacher:
    """Contemporaneous state of other instruments, keyed by close time.

    Only the SAME bar or an earlier one is ever read. Nothing forward-looking
    enters, and a missing peer bar yields None rather than the nearest
    available -- filling forward across a gap would import a later price.
    """

    returns: dict[str, dict[str, float]] = field(default_factory=dict)

    def add(self, name: str, closes: dict[str, float]) -> None:
        keys = sorted(closes)
        rets: dict[str, float] = {}
        for prev, cur in pairwise(keys):
            p0, p1 = closes[prev], closes[cur]
            if p0 > 0 and p1 > 0:
                rets[cur] = (p1 - p0) / p0
        self.returns[name] = rets

    def at(self, ts: str) -> dict:
        out: dict[str, float | None] = {}
        for name, rets in self.returns.items():
            out[f"xm_{name}_ret"] = rets.get(ts)
        return out
