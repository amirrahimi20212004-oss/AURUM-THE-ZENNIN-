"""Bitemporal point-in-time store (M-R1). Append-only, sealed before replay, content-hashed.

Every fact distinguishes:
  event_time    — what the datum describes (observation period / instant)
  published_at  — when the publisher released it (None if unknown)
  available_at  — when a participant could first act on it (the ONLY time used for replay visibility)
  vintage       — revision identifier; a revision is a NEW fact with revision_of pointing at the vintage it revises
Market bars are held columnar (same rule: available_at = bar end + capture latency).
Protected data (>= 2022-01-01: VAL 2022-2023 and holdout 2024-2026) is refused at ingest and at query.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

import numpy as np

NS = 1_000_000_000
PROTECTED_FROM_NS = 1_640_995_200 * NS            # 2022-01-01T00:00:00Z


class ProtectedDataError(PermissionError):
    pass


class FutureAccessError(PermissionError):
    pass


class ImmutableStoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class Fact:
    source: str
    series: str
    event_time: str
    available_at: int                     # ns UTC
    published_at: int | None = None       # ns UTC
    vintage: str = "v0"
    value: float | None = None
    quality: str = "OK"                   # OK | ASSUMED_TIME | ASSUMED_AVAILABILITY | BASELINE_VINTAGE | UNAVAILABLE | BLOCKED
    revision_of: str | None = None
    payload: str = "{}"                   # canonical JSON text
    provenance: str = "{}"                # canonical JSON text (file + sha256 / derivation)

    @property
    def fact_id(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


def canon(d: dict) -> str:
    return json.dumps(d, sort_keys=True, separators=(",", ":"), default=str)


@dataclass
class BarTable:
    ts_start: np.ndarray                  # ns UTC, sorted
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    instrument_id: np.ndarray
    bar_ns: int = 60 * NS
    latency_ns: int = 1 * NS

    @property
    def available_at(self) -> np.ndarray:
        return self.ts_start + self.bar_ns + self.latency_ns


@dataclass
class PITStore:
    facts: list[Fact] = field(default_factory=list)
    bars: BarTable | None = None
    sealed: bool = False

    def add(self, f: Fact):
        if self.sealed:
            raise ImmutableStoreError("store is sealed; facts are append-only before replay")
        if f.available_at >= PROTECTED_FROM_NS or (f.published_at or 0) >= PROTECTED_FROM_NS or f.event_time >= "2022":
            raise ProtectedDataError(f"protected-period fact refused: {f.series} {f.event_time}")
        self.facts.append(f)

    def set_bars(self, b: BarTable):
        if self.sealed:
            raise ImmutableStoreError("store is sealed")
        if len(b.ts_start) and b.ts_start.max() >= PROTECTED_FROM_NS:
            raise ProtectedDataError("protected-period bars refused")
        if np.any(np.diff(b.ts_start) <= 0):
            raise ValueError("bars must be strictly increasing in time")
        self.bars = b

    def seal(self):
        ids = [f.fact_id for f in self.facts]
        if len(set(ids)) != len(ids):
            raise ImmutableStoreError("duplicate facts")
        self.facts.sort(key=lambda f: (f.available_at, f.series, f.event_time, f.vintage))
        self._avail = np.array([f.available_at for f in self.facts], dtype=np.int64)
        self.sealed = True
        return self

    def content_hash(self) -> str:
        h = hashlib.sha256()
        for f in self.facts:
            h.update(f.fact_id.encode())
        if self.bars is not None:
            for a in (self.bars.ts_start, self.bars.open, self.bars.close, self.bars.instrument_id):
                h.update(np.ascontiguousarray(a).tobytes())
        return h.hexdigest()

    def view(self, as_of: int) -> "StoreView":
        if not self.sealed:
            raise ImmutableStoreError("seal the store before replay")
        if as_of >= PROTECTED_FROM_NS:
            raise ProtectedDataError("as_of inside the protected period")
        return StoreView(self, int(as_of))


class StoreView:
    """Everything known at `as_of`, and nothing else. The only read path for replay components."""

    def __init__(self, store: PITStore, as_of: int):
        self._s, self.as_of = store, as_of
        self._n = int(np.searchsorted(store._avail, as_of, "right"))
        b = store.bars
        self._nb = int(np.searchsorted(b.available_at, as_of, "right")) if b is not None else 0

    # ---- facts
    def facts(self, series: str | None = None, prefix: str | None = None) -> list[Fact]:
        fs = self._s.facts[: self._n]
        if series is not None:
            fs = [f for f in fs if f.series == series]
        if prefix is not None:
            fs = [f for f in fs if f.series.startswith(prefix)]
        return fs

    def latest(self, series: str) -> dict[str, Fact]:
        """event_time -> latest vintage known at as_of."""
        out: dict[str, Fact] = {}
        for f in self.facts(series):
            out[f.event_time] = f            # sorted by available_at, so later vintages overwrite
        return out

    # ---- bars
    def bar_index(self, ts_start: int) -> int:
        b = self._s.bars
        i = int(np.searchsorted(b.ts_start, ts_start, "left"))
        if i >= len(b.ts_start) or b.ts_start[i] != ts_start:
            return -1
        if i >= self._nb:
            raise FutureAccessError(f"bar starting {ts_start} not available at {self.as_of}")
        return i

    def bars_between(self, t_from: int, t_to: int) -> slice:
        """Index slice of bars with ts_start in [t_from, t_to); refuses any bar not yet available."""
        b = self._s.bars
        lo = int(np.searchsorted(b.ts_start, t_from, "left"))
        hi = int(np.searchsorted(b.ts_start, t_to, "left"))
        if hi > self._nb:
            raise FutureAccessError(f"bars up to {t_to} requested at {self.as_of}")
        return slice(lo, hi)

    @property
    def bars(self) -> BarTable:
        """Only the available prefix of the bar table (indices match the full table)."""
        b, n = self._s.bars, self._nb
        return BarTable(b.ts_start[:n], b.open[:n], b.high[:n], b.low[:n], b.close[:n], b.volume[:n],
                        b.instrument_id[:n], b.bar_ns, b.latency_ns)
