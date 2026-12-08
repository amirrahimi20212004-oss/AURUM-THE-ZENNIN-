"""Availability timestamp controls (GMI-1; ADR v1.1 G1, G4, G5, G7; prereg v1.1 §6.3).

* Every record has independent event_time, available_time (UTC ns) and recorded_time (wall clock, METADATA).
* available_time >= event_time is enforced; recorded_time is never part of a content hash.
* RecordStore: versioned, append-only main store over the UNCHANGED mr1.pit_store.PITStore (protected period refused).
* SideStore: separate append-only store for retrospective rows and (SYN-10 only) injected outcomes. Retrospective
  rows carry available_time = their real computation time (2026), which PITStore refuses by design (>= 2022), so the
  side store is a separate minimal class. Nothing in the state / transition / engine modules can import this module
  (AST allow-list), and as_of(T) on a side store returns nothing computed after T.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/market_intelligence/mr1"))
import pit_store as PS  # noqa: E402  (frozen; unchanged)


def canon(rec: dict) -> str:
    return json.dumps(rec, sort_keys=True, separators=(",", ":"), allow_nan=False)


def iso(ns: int) -> str:
    import pandas as pd
    return pd.Timestamp(int(ns), tz="UTC").isoformat()


class RecordStore:
    def __init__(self, name: str):
        self.name = name
        self.store = PS.PITStore()
        self.recorded: dict[str, int] = {}

    def add(self, rec: dict) -> str:
        if rec["available_time"] < rec["event_time"]:
            raise ValueError("available_time < event_time")
        if "recorded_time" in rec:
            raise ValueError("recorded_time must not be inside the hashed payload")
        f = PS.Fact(source="sui1", series=f"sui1.{rec['kind']}", event_time=iso(rec["event_time"]),
                    available_at=int(rec["available_time"]), payload=canon(rec))
        self.store.add(f)                         # refuses the protected period (frozen PITStore rule)
        self.recorded[f.fact_id] = time.time_ns()
        return f.fact_id

    def extend(self, recs) -> "RecordStore":
        for r in recs:
            self.add(r)
        return self

    def seal(self) -> "RecordStore":
        self.store.seal()
        return self

    def content_hash(self) -> str:
        return self.store.content_hash()

    def as_of(self, t_ns: int, kind: str | None = None) -> list[dict]:
        v = self.store.view(int(t_ns))
        fs = v.facts(series=f"sui1.{kind}") if kind else v.facts(prefix="sui1.")
        return [json.loads(f.payload) for f in fs]


class SideStore:
    """Retrospective / outcome rows. available_time = actual computation time unless given (injected rows)."""

    def __init__(self, name: str):
        self.name, self.rows = name, []

    def add(self, rec: dict, available_time: int | None = None):
        r = dict(rec)
        r["available_time"] = int(time.time_ns() if available_time is None else available_time)
        self.rows.append(r)

    def as_of(self, t_ns: int) -> list[dict]:
        return [r for r in self.rows if r["available_time"] <= t_ns]
