"""Contemporaneous state of other instruments (M92 Part 6C).

Only the same bar or an earlier one is ever read. A missing peer bar yields
`None` rather than the nearest available: filling forward across a gap imports
a later price, which is the same leak as a snapshot-date join wearing different
clothes.

Coverage is reported rather than assumed. A cross-market feature present on 28%
of rows is a different object from one present on 99%, and the difference has to
be visible at the point of use.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Any


@dataclass(frozen=True, slots=True)
class CoverageReport:
    instrument: str
    bars: int
    queries: int
    hits: int

    @property
    def coverage(self) -> float:
        return self.hits / self.queries if self.queries else 0.0


@dataclass
class CrossMarketAttacher:
    """Peer-instrument bar returns, keyed by close time.

    Add each instrument's close series with `add`; query with `at`. Returns are
    computed between ADJACENT KEYS in the supplied series, so a gap in the peer
    produces no return for the bar after the gap — rather than a multi-bar
    return mislabelled as one bar.
    """

    returns: dict[str, dict[str, float]] = field(default_factory=dict)
    _queries: dict[str, int] = field(default_factory=dict)
    _hits: dict[str, int] = field(default_factory=dict)
    _bars: dict[str, int] = field(default_factory=dict)

    def add(
        self, name: str, closes: Mapping[str, float], *, step_seconds: int | None = None
    ) -> None:
        """Attach a peer close series.

        `step_seconds`, when given, requires adjacent keys to be exactly that
        far apart before a return is emitted, so gaps cannot masquerade as
        single-bar moves. Without it, adjacency in the supplied keys is trusted.
        """
        keys = sorted(closes)
        rets: dict[str, float] = {}
        for prev, cur in pairwise(keys):
            p0, p1 = closes[prev], closes[cur]
            if p0 <= 0 or p1 <= 0:
                continue
            if step_seconds is not None:
                from datetime import datetime

                gap = (
                    datetime.fromisoformat(cur) - datetime.fromisoformat(prev)
                ).total_seconds()
                if gap != step_seconds:
                    continue
            rets[cur] = (p1 - p0) / p0
        self.returns[name] = rets
        self._bars[name] = len(closes)
        self._queries[name] = 0
        self._hits[name] = 0

    def at(self, ts: str) -> dict[str, float | None]:
        out: dict[str, float | None] = {}
        for name, rets in self.returns.items():
            self._queries[name] += 1
            v = rets.get(ts)
            if v is not None:
                self._hits[name] += 1
            out[f"xm_{name}_ret"] = v
        return out

    def coverage(self) -> list[CoverageReport]:
        """Hit rate per instrument across every `at` call so far."""
        return [
            CoverageReport(
                instrument=name,
                bars=self._bars[name],
                queries=self._queries[name],
                hits=self._hits[name],
            )
            for name in sorted(self.returns)
        ]

    def coverage_as_dict(self) -> dict[str, Any]:
        return {
            r.instrument: {
                "peer_bars": r.bars,
                "queries": r.queries,
                "hits": r.hits,
                "coverage": r.coverage,
            }
            for r in self.coverage()
        }
