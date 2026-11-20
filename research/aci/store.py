"""Bitemporal, append-only fact store with idempotent ingestion (OBS; WS-A §5, INV-2/4/8/9).

* Exact re-delivery (same identity, same content) is a no-op (DUPLICATE).
* Same identity, different content: QUARANTINED; downstream sees only the first accepted version.
* Revisions are new vintages; as_of(T) returns the latest vintage with available_time <= T.
* LIVE mode late-fact policy: a fact whose source availability is at or behind the processed frontier is re-stamped
  to frontier + 1 ns (quality RESTAMPED_LATE); it is never back-dated. REPLAY facts behind the frontier are refused.
* Protected period (GR-11): any timestamp >= 2022-01-01 is refused.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

from .schemas import Fact

END_NS = 1_640_995_200 * 1_000_000_000            # 2022-01-01T00:00:00Z


class ProtectedPeriodError(PermissionError):
    pass


class OrderingError(RuntimeError):
    pass


class FactStore:
    def __init__(self, protect: bool = True):
        self.protect = protect
        self._by_identity: dict[tuple, Fact] = {}
        self._accepted: list[Fact] = []
        self.quarantine: list[Fact] = []
        self.counts: dict[str, int] = defaultdict(int)

    def add(self, fact: Fact, mode: str = "REPLAY", frontier: int | None = None) -> str:
        fact.validate()
        if self.protect and max(fact.event_time, fact.available_time) >= END_NS:
            raise ProtectedPeriodError("timestamp at or after 2022-01-01 refused (GR-11)")
        prev = self._by_identity.get(fact.identity())
        if prev is not None:
            status = "DUPLICATE" if prev.content_id() == fact.content_id() else "QUARANTINED"
            if status == "QUARANTINED":
                self.quarantine.append(fact)
            self.counts[status] += 1
            return status
        status = "ACCEPTED"
        if frontier is not None and fact.available_time <= frontier:
            if mode == "LIVE":
                fact = replace(fact, available_time=frontier + 1, quality="RESTAMPED_LATE")
                status = "RESTAMPED"
            else:
                raise OrderingError("replay fact behind the processed frontier")
        self._by_identity[fact.identity()] = fact
        self._accepted.append(fact)
        self.counts[status] += 1
        return status

    def extend(self, facts, mode="REPLAY", frontier=None):
        return [self.add(f, mode, frontier) for f in facts]

    @staticmethod
    def _order(f: Fact):
        return (f.available_time, f.content_id())

    def at(self, t: int) -> list[Fact]:
        return sorted((f for f in self._accepted if f.available_time == t), key=self._order)

    def eval_times(self, after: int, upto: int) -> list[int]:
        return sorted({f.available_time for f in self._accepted if after < f.available_time <= upto})

    def as_of(self, t: int) -> list[Fact]:
        best: dict[tuple, Fact] = {}
        for f in self._accepted:
            if f.available_time <= t:
                b = best.get(f.base_identity())
                if b is None or f.vintage > b.vintage:
                    best[f.base_identity()] = f
        return sorted(best.values(), key=lambda f: (f.event_time, f.series, f.key, f.vintage))

    def accepted(self) -> list[Fact]:
        return sorted(self._accepted, key=self._order)
