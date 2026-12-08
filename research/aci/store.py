"""Bitemporal fact store with a durable ingestion log (OBS). Rules: TIMESTAMP_SPEC.md v1.2 (Phase 1, D-1 … D-4).

Timestamps. Source times (source_event_time, source_available_time) are never modified. At ingestion the store sets
received_at and effective_available_at once, using the STORE'S OWN committed frontier (D-1; no caller argument):
    e0 = max(source_available_time, received_at)
    effective = frontier + 1 ns if (frontier is set and e0 <= frontier)    [LATE_AFTER_FRONTIER]
              = e0                otherwise                                [DELAYED_RECEIPT if received_at > source]
The frontier is committed by consumers (Coordinator.advance) BEFORE they process up to it, so no fact can ever become
effective inside an interval that a consumer has processed.

Identity and conflicts (D-4). identity = (source, series, key, source_event_time, vintage). Every delivery is kept.
  * same identity, same content id  -> DUPLICATE (idempotent: visibility uses the earliest effective copy);
  * same identity, different content -> CONFLICT. While two or more distinct contents of the highest visible vintage
    are effective at T, the datum is CONFLICTED at T: withdrawn from as_of(T), listed by conflicts().
  * Resolution procedure: a correction (vintage + 1) that cites exactly one of the conflicting versions. Nothing is
    ever resolved by arrival order.
Visibility at T is a function of the SET of admitted deliveries and their stored times, not of insertion order.

Corrections (D-2). A fact with vintage v > 1 must cite (revision_of) the content id of an admitted delivery of the
same datum with vintage v - 1. An original (v = 1) cannot cite anything. A wrong-lineage citation is
REJECTED_INVALID_CORRECTION. A citation of a not-yet-ingested version is PENDING_CORRECTION (never visible) until the
target arrives; it is then promoted under the frontier rule. Content addressing (revision_of is inside the content id)
plus the strict v-1 rule makes circular chains impossible to construct, and any malformed chain is rejected.

Durable log (D-3). Every delivery, promotion and frontier commit is appended to the hash-chained IngestionLog BEFORE it
changes state. FactStore.open() rebuilds the store by RE-DECIDING every logged event with the same rules and requiring
byte-equal bodies, so a tampered, reordered, truncated-within or semantically altered log is refused.
Protected period (GR-11): any timestamp >= 2022-01-01 is refused.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, replace
from pathlib import Path

from .canon import canon
from .ingestion_log import IngestionLog, LogCorrupted
from .schemas import Fact, SchemaError

END_NS = 1_640_995_200 * 1_000_000_000            # 2022-01-01T00:00:00Z
ADMITTED = ("ACCEPTED", "ACCEPTED_LATE", "DUPLICATE", "CONFLICT")
CONFLICTED = "CONFLICTED"


class ProtectedPeriodError(PermissionError):
    pass


class FrontierError(RuntimeError):
    pass


def effective_availability(source_available_time: int, received_at: int, frontier: int | None) -> tuple[int, str]:
    """The single rule (TIMESTAMP_SPEC.md §2). Returns (effective_available_at, quality)."""
    e0 = max(source_available_time, received_at)
    if frontier is not None and e0 <= frontier:
        return frontier + 1, "LATE_AFTER_FRONTIER"
    return e0, ("DELAYED_RECEIPT" if received_at > source_available_time else "OK")


class FactStore:
    def __init__(self, log_path: Path | None = None, protect: bool = True):
        self.protect = protect
        self.log = IngestionLog(log_path)
        self._init_state()

    def _init_state(self):
        self.frontier: int | None = None                  # None = INITIAL (no consumer has committed)
        self._admitted: dict[tuple, list[Fact]] = {}      # identity -> admitted copies
        self._bases: dict[tuple, set] = defaultdict(set)  # base identity -> vintages
        self._by_cid: dict[str, Fact] = {}                # content id -> first admitted copy (lineage lookup)
        self._pending: dict[str, list[Fact]] = {}         # content id -> pending correction copies
        self.events: list[tuple[Fact, str, str]] = []     # (fact, status, reason) in log order
        self.counts: dict[str, int] = defaultdict(int)
        self._replay: list | None = None
        self._rp = 0

    # ------------------------------------------------------------------ persistence
    @classmethod
    def open(cls, log_path: Path, protect: bool = True) -> "FactStore":
        """Rebuild a store from its durable log by re-deciding every event (D-3)."""
        log = IngestionLog.load(log_path)
        st = cls.__new__(cls)
        st.protect = protect
        st._init_state()
        st.log = log
        st._replay = [IngestionLog.body(e) for e in log.entries]
        st._rp = 0
        while st._rp < len(st._replay):
            b = st._replay[st._rp]
            if b["kind"] == "DELIVERY":
                st.add(Fact(**b["raw"]), b["received_at"])
            elif b["kind"] == "FRONTIER":
                if not st.commit_frontier(b["frontier"], b["consumer"]):
                    raise LogCorrupted(f"logged frontier commit at entry {st._rp} is not an advance")
            else:
                raise LogCorrupted(f"unexpected {b['kind']} entry at {st._rp}")
        st._replay = None
        return st

    def _seq(self) -> int:
        return self._rp if self._replay is not None else len(self.log)

    def _emit(self, body: dict):
        if self._replay is not None:
            if self._rp >= len(self._replay) or canon(self._replay[self._rp]) != canon(body):
                raise LogCorrupted(f"ingestion log entry {self._rp} does not match the deterministic re-decision")
            self._rp += 1
        else:
            self.log.append(body)

    # ------------------------------------------------------------------ ingestion
    def _check_protected(self, f: Fact):
        ts = [f.source_event_time, f.source_available_time, f.received_at, f.effective_available_at]
        if self.protect and max(t for t in ts if t is not None) >= END_NS:
            raise ProtectedPeriodError("timestamp at or after 2022-01-01 refused (GR-11)")

    def _classify(self, f: Fact) -> tuple[str, str]:
        if f.vintage == 1 and f.revision_of is not None:
            return "REJECTED_INVALID_CORRECTION", "an original (vintage 1) cannot cite revision_of"
        if f.vintage > 1:
            tgt = self._by_cid.get(f.revision_of)
            if tgt is None:
                return "PENDING_CORRECTION", "cited version not (yet) ingested"
            if tgt.base_identity() != f.base_identity() or tgt.vintage != f.vintage - 1:
                return "REJECTED_INVALID_CORRECTION", "lineage: must cite vintage v-1 of the same datum"
        copies = self._admitted.get(f.identity(), [])
        if any(c.content_id() == f.content_id() for c in copies):
            return "DUPLICATE", ""
        if copies:
            return "CONFLICT", "same identity, different content"
        return ("ACCEPTED_LATE" if f.quality == "LATE_AFTER_FRONTIER" else "ACCEPTED"), ""

    def _apply(self, f: Fact, status: str, reason: str):
        self.counts[status] += 1
        self.events.append((f, status, reason))
        if status in ADMITTED:
            self._admitted.setdefault(f.identity(), []).append(f)
            self._bases[f.base_identity()].add(f.vintage)
            self._by_cid.setdefault(f.content_id(), f)
        elif status == "PENDING_CORRECTION":
            self._pending.setdefault(f.content_id(), []).append(f)

    def add(self, fact: Fact, received_at: int | None = None) -> str:
        """Deliver a fact. received_at None = replay of held data (receipt assumed at source availability)."""
        if fact.received_at is not None or fact.effective_available_at is not None:
            raise SchemaError("receipt times are set only at ingestion")
        fact.validate()
        basis = "OBSERVED_RECEIPT" if received_at is not None else "ASSUMED_AT_SOURCE_AVAILABILITY"
        r = fact.source_available_time if received_at is None else int(received_at)
        eff, q = effective_availability(fact.source_available_time, r, self.frontier)
        f = replace(fact, received_at=r, effective_available_at=eff, quality=q, receipt_basis=basis).validate()
        self._check_protected(f)
        status, reason = self._classify(f)
        self._emit(dict(t=self._seq(), kind="DELIVERY", raw=asdict(fact), received_at=received_at,
                        frontier=self.frontier, status=status, reason=reason, effective_available_at=eff, quality=q,
                        receipt_basis=basis, content_id=f.content_id()))
        self._apply(f, status, reason)
        if status in ADMITTED:
            self._promote(f)
        return status

    def extend(self, facts, received_at=None):
        return [self.add(f, received_at) for f in facts]

    def _promote(self, target: Fact):
        queue = [target]
        while queue:
            tgt = queue.pop(0)
            for cid in sorted(k for k, fs in self._pending.items() if fs[0].revision_of == tgt.content_id()):
                for p in sorted(self._pending.pop(cid), key=lambda x: (x.effective_available_at, x.received_at)):
                    eff, q = p.effective_available_at, p.quality
                    if self.frontier is not None and eff <= self.frontier:
                        eff, q = self.frontier + 1, "LATE_AFTER_FRONTIER"
                    pf = replace(p, effective_available_at=eff, quality=q)
                    status, reason = self._classify(pf)
                    self._emit(dict(t=self._seq(), kind="PROMOTION", content_id=cid, received_at=p.received_at,
                                    frontier=self.frontier, status=status, reason=reason,
                                    effective_available_at=eff, quality=q))
                    self._apply(pf, status, reason)
                    if status in ADMITTED:
                        queue.append(pf)

    def commit_frontier(self, t: int, consumer: str) -> bool:
        """Advance the processing frontier (logged). Consumers call this BEFORE processing up to t."""
        if self.frontier is not None and t <= self.frontier:
            return False
        if self.protect and t >= END_NS:
            raise ProtectedPeriodError("frontier in the protected period refused")
        self._emit(dict(t=self._seq(), kind="FRONTIER", frontier=int(t), consumer=consumer))
        self.frontier = int(t)
        return True

    # ------------------------------------------------------------------ visibility
    @staticmethod
    def _canonical(copies: list[Fact], t: int):
        vis = [c for c in copies if c.effective_available_at <= t]
        if not vis:
            return None
        if len({c.content_id() for c in vis}) > 1:
            return CONFLICTED
        return min(vis, key=lambda c: (c.effective_available_at, c.received_at))

    def visible(self, base: tuple, t: int):
        """The version of one datum available at t: a Fact, CONFLICTED, or None."""
        for v in sorted(self._bases.get(base, ()), reverse=True):
            r = self._canonical(self._admitted[base + (v,)], t)
            if r is not None:
                return r
        return None

    @staticmethod
    def _sig(v) -> str | None:
        return v if v is None or v == CONFLICTED else v.content_id()

    def as_of(self, t: int) -> list[Fact]:
        out = [v for b in self._bases if isinstance(v := self.visible(b, t), Fact)]
        return sorted(out, key=lambda f: (f.source_event_time, f.series, f.key, f.vintage))

    def changes_at(self, t: int) -> list[tuple]:
        """Data whose visible state changes exactly at t: [(base, Fact | None, signature)] sorted by base."""
        cands = sorted({c.base_identity() for cs in self._admitted.values() for c in cs if c.effective_available_at == t})
        out = []
        for b in cands:
            before, after = self.visible(b, t - 1), self.visible(b, t)
            if self._sig(before) != self._sig(after):
                out.append((b, after if isinstance(after, Fact) else None, self._sig(after) or "ABSENT"))
        return out

    def eval_times(self, after: int, upto: int) -> list[int]:
        ts = sorted({c.effective_available_at for cs in self._admitted.values() for c in cs
                     if after < c.effective_available_at <= upto})
        return [t for t in ts if self.changes_at(t)]

    # ------------------------------------------------------------------ provenance
    def accepted(self) -> list[Fact]:
        return sorted((c for cs in self._admitted.values() for c in cs),
                      key=lambda f: (f.effective_available_at, f.content_id(), f.received_at))

    def pending(self) -> list[Fact]:
        return [p for cid in sorted(self._pending) for p in self._pending[cid]]

    def rejected(self) -> list[tuple[Fact, str]]:
        return [(f, r) for f, s, r in self.events if s.startswith("REJECTED")]

    def provenance(self, base: tuple) -> list[tuple[Fact, str]]:
        """Every delivery of one datum (admitted, pending, rejected) with its status, by vintage then time."""
        ev = [(f, s) for f, s, _ in self.events if f.base_identity() == base]
        return sorted(ev, key=lambda x: (x[0].vintage, x[0].effective_available_at, x[0].received_at,
                                         x[0].content_id()))

    def lineage(self, content_id: str) -> list[Fact]:
        """Correction chain from a version back to its original (vintage 1)."""
        chain, f = [], self._by_cid.get(content_id)
        while f is not None:
            chain.append(f)
            if f.vintage == 1:
                return chain
            f = self._by_cid.get(f.revision_of)
        raise LookupError("broken lineage")

    def conflicts(self) -> list[dict]:
        """Every identity with two or more distinct contents, with each version's earliest effective time."""
        out = []
        for idt, cs in sorted(self._admitted.items()):
            first: dict[str, int] = {}
            for c in cs:
                first[c.content_id()] = min(first.get(c.content_id(), c.effective_available_at), c.effective_available_at)
            if len(first) > 1:
                times = sorted(first.values())
                out.append(dict(identity=list(idt), versions=sorted(first.items()), conflicted_from=times[1]))
        return out
