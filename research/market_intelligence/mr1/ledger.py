"""Append-only, hash-chained JSONL logs (decisions, evaluations, investigations, proposals).

Each record carries prev_hash and record_hash = sha256(prev_hash + canonical JSON of the record body). Records are
never edited; a correction would be a new record of kind SUPERSEDES. `verify` detects any edit, deletion or
reordering. Timestamps (`t`) must be non-decreasing within a log (the replay clock only moves forward).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

GENESIS = "0" * 64


def _canon(body: dict) -> str:
    return json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)


class ChainLog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._last_hash, self._last_t, self.n = GENESIS, None, 0
        if self.path.exists():
            for rec in self.records():
                self._last_hash, self._last_t, self.n = rec["record_hash"], rec["t"], self.n + 1

    def append(self, body: dict) -> dict:
        if "t" not in body:
            raise ValueError("record needs a timestamp t")
        if self._last_t is not None and body["t"] < self._last_t:
            raise ValueError("log time cannot move backwards")
        rec = dict(body, prev_hash=self._last_hash)
        rec["record_hash"] = hashlib.sha256((self._last_hash + _canon(dict(body))).encode()).hexdigest()
        with open(self.path, "a") as fh:
            fh.write(_canon(rec) + "\n")
            fh.flush()
        self._last_hash, self._last_t, self.n = rec["record_hash"], body["t"], self.n + 1
        return rec

    def records(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text().splitlines() if l.strip()]

    def head(self) -> str:
        return self._last_hash


def verify(path: Path) -> tuple[bool, str]:
    prev = GENESIS
    for i, line in enumerate(Path(path).read_text().splitlines()):
        rec = json.loads(line)
        body = {k: v for k, v in rec.items() if k not in ("prev_hash", "record_hash")}
        if rec["prev_hash"] != prev:
            return False, f"chain broken at record {i}"
        h = hashlib.sha256((prev + _canon(body)).encode()).hexdigest()
        if h != rec["record_hash"]:
            return False, f"record {i} altered"
        prev = h
    return True, prev
