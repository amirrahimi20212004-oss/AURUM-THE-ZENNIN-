"""Bitemporal, append-only fact store with idempotent ingestion (OBS). Timestamp rules: TIMESTAMP_SPEC.md v1.1.

* Source timestamps (source_event_time, source_available_time) are never modified.
* At ingestion the store sets received_at and computes effective_available_at ONCE:
      e0 = max(source_available_time, received_at)
      if a processed frontier W is given and e0 <= W:  effective = W + 1   (quality LATE_AFTER_FRONTIER)
      else:                                             effective = e0      (quality DELAYED_RECEIPT if received_at >
                                                                             source_available_time, else OK)
  Effective availability is therefore never earlier than receipt, never earlier than source availability and never
  inside an already-processed interval. Nothing is back-dated.
* load_recorded() re-ingests already-ingested facts with their stored timestamps (deterministic reprocessing of an
  ingestion log); it validates them but never recomputes them.
* Exact re-delivery is a no-op (DUPLICATE). Same identity with different content is QUARANTINED.
* Corrections are new vintages citing revision_of; every vintage is kept (provenance()).
* Protected period (GR-11): any timestamp >= 2022-01-01 is refused.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

from .schemas import Fact, SchemaError

END_NS = 1_640_995_200 * 1_000_000_000            # 2022-01-01T00:00:00Z


class ProtectedPeriodError(PermissionError):
    pass


def effective_availability(source_available_time: int, received_at: int, frontier: int | None) -> tuple[int, str]:
    """The single rule (TIMESTAMP_SPEC.md §2). Returns (effective_available_at, quality)."""
    e0 = max(source_available_time, received_at)
    if frontier is not None and e0 <= frontier:
        return frontier + 1, "LATE_AFTER_FRONTIER"
    return e0, ("DELAYED_RECEIPT" if received_at > source_available_time else "OK")


class FactStore:
    def __init__(self, protect: bool = True):
        self.protect = protect
        self._by_identity: dict[tuple, Fact] = {}
        self._accepted: list[Fact] = []
        self.quarantine: list[Fact] = []
        self.ingestion_log: list[dict] = []
        self.counts: dict[str, int] = defaultdict(int)

    def _check_protected(self, f: Fact):
        ts = [f.source_event_time, f.source_available_time] + [t for t in (f.received_at, f.effective_available_at)
                                                                if t is not None]
        if self.protect and max(ts) >= END_NS:
            raise ProtectedPeriodError("timestamp at or after 2022-01-01 refused (GR-11)")

    def _admit(self, f: Fact, frontier) -> str:
        prev = self._by_identity.get(f.identity())
        if prev is not None:
            status = "DUPLICATE" if prev.content_id() == f.content_id() else "QUARANTINED"
            if status == "QUARANTINED":
                self.quarantine.append(f)
        else:
            status = "ACCEPTED" if f.quality in ("OK", "DELAYED_RECEIPT") else "ACCEPTED_LATE"
            self._by_identity[f.identity()] = f
            self._accepted.append(f)
        self.counts[status] += 1
        self.ingestion_log.append(dict(content_id=f.content_id(), received_at=f.received_at, frontier=frontier,
                                       effective_available_at=f.effective_available_at, status=status))
        return status

    def add(self, fact: Fact, received_at: int | None = None, frontier: int | None = None) -> str:
        """Ingest a new delivery. received_at None = replay of held data: receipt assumed at source availability."""
        if fact.received_at is not None or fact.effective_available_at is not None:
            raise SchemaError("use load_recorded() for already-ingested facts; add() sets the receipt times")
        fact.validate()
        basis = "OBSERVED_RECEIPT" if received_at is not None else "ASSUMED_AT_SOURCE_AVAILABILITY"
        r = fact.source_available_time if received_at is None else int(received_at)
        eff, q = effective_availability(fact.source_available_time, r, frontier)
        f = replace(fact, received_at=r, effective_available_at=eff, quality=q, receipt_basis=basis).validate()
        self._check_protected(f)
        return self._admit(f, frontier)

    def load_recorded(self, fact: Fact) -> str:
        """Re-ingest an already-ingested fact with its stored times (deterministic reprocessing)."""
        if fact.effective_available_at is None:
            raise SchemaError("load_recorded() needs a fact with stored receipt and effective times")
        fact.validate()
        self._check_protected(fact)
        return self._admit(fact, None)

    def extend(self, facts, received_at=None, frontier=None):
        return [self.add(f, received_at, frontier) for f in facts]

    @staticmethod
    def _order(f: Fact):
        return (f.effective_available_at, f.content_id())

    def at(self, t: int) -> list[Fact]:
        return sorted((f for f in self._accepted if f.effective_available_at == t), key=self._order)

    def eval_times(self, after: int, upto: int) -> list[int]:
        return sorted({f.effective_available_at for f in self._accepted if after < f.effective_available_at <= upto})

    def as_of(self, t: int) -> list[Fact]:
        best: dict[tuple, Fact] = {}
        for f in self._accepted:
            if f.effective_available_at <= t:
                b = best.get(f.base_identity())
                if b is None or f.vintage > b.vintage:
                    best[f.base_identity()] = f
        return sorted(best.values(), key=lambda f: (f.source_event_time, f.series, f.key, f.vintage))

    def accepted(self) -> list[Fact]:
        return sorted(self._accepted, key=self._order)

    def provenance(self, base_identity: tuple) -> list[Fact]:
        """Every accepted vintage of one datum, oldest vintage first, with all four timestamps intact."""
        return sorted((f for f in self._accepted if f.base_identity() == base_identity), key=lambda f: f.vintage)
