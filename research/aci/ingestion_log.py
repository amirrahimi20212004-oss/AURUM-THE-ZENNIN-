"""Durable, hash-chained ingestion log (ACI D-3).

Persistence choice. The project's existing append-only evidence format is reused unchanged:
`research/market_intelligence/mr1/ledger.py` (ChainLog). It writes one canonical-JSON record per line, where
record_hash = sha256(prev_hash + canonical body), and `verify()` detects any edit, deletion or reordering. ACI adds
only:
  * a contiguous sequence number `t` (0, 1, 2, ...) in every body, so gaps and duplicated entries are detected;
  * an fsync after every append (ChainLog flushes but does not fsync);
  * an in-memory mode with the identical hash chain, for ephemeral test stores;
  * head / hash_at(seq), so a consumer can pin the log state it saw (detects tail truncation).
No database, service or distributed component is introduced: single-writer, local files, as everywhere else in the
lab. This is the existing approved architecture.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

_MR1 = Path(__file__).resolve().parents[1] / "market_intelligence" / "mr1"
if str(_MR1) not in sys.path:
    sys.path.insert(0, str(_MR1))
import ledger as L  # noqa: E402  (reused unchanged)


class LogCorrupted(RuntimeError):
    pass


class IngestionLog:
    def __init__(self, path: Path | None = None, _entries: list | None = None):
        self.path = Path(path) if path is not None else None
        self.entries: list[dict] = list(_entries or [])
        if self.path is not None and _entries is None and self.path.exists() and self.path.stat().st_size > 0:
            raise LogCorrupted("log file already exists: open it with FactStore.open(), never overwrite it")
        self._chain = L.ChainLog(self.path) if self.path is not None else None

    @classmethod
    def load(cls, path: Path, expect_seq: int | None = None, expect_head: str | None = None) -> "IngestionLog":
        path = Path(path)
        try:
            ok, msg = L.verify(path)
            entries = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
        except (ValueError, KeyError) as e:          # e.g. a partially written final line after a crash
            raise LogCorrupted(f"ingestion log unreadable: {e}") from None
        if not ok:
            raise LogCorrupted(f"ingestion log failed hash-chain verification: {msg}")
        for i, e in enumerate(entries):
            if e.get("t") != i:
                raise LogCorrupted(f"sequence gap or duplicate at entry {i} (t={e.get('t')})")
        log = cls(path, _entries=entries)
        if expect_seq is not None and log.hash_at(expect_seq) != expect_head:
            raise LogCorrupted("ingestion log does not contain the pinned entry (truncated or rewritten)")
        return log

    def __len__(self) -> int:
        return len(self.entries)

    def head(self) -> str:
        return self.entries[-1]["record_hash"] if self.entries else L.GENESIS

    def hash_at(self, seq: int) -> str | None:
        return self.entries[seq]["record_hash"] if 0 <= seq < len(self.entries) else None

    def append(self, body: dict) -> dict:
        if body.get("t") != len(self.entries):
            raise LogCorrupted("append out of sequence")
        if self._chain is not None:
            rec = self._chain.append(body)
            fd = os.open(self.path, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        else:
            prev = self.head()
            rec = dict(body, prev_hash=prev)
            rec["record_hash"] = hashlib.sha256((prev + L._canon(dict(body))).encode()).hexdigest()
        self.entries.append(rec)
        return rec

    @staticmethod
    def body(entry: dict) -> dict:
        return {k: v for k, v in entry.items() if k not in ("prev_hash", "record_hash")}
