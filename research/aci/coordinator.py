"""Incremental watermark coordinator (Lifecycle & Operations Plane; WS-A §2, §5).

advance(to_T), with target = to_T - lateness:
  0. commits the store's processing frontier to target FIRST (logged in the ingestion log; D-1), so every fact
     delivered from then on is effective after target and can never enter the interval being processed;
  then processes every evaluation time in (watermark, target] (FactStore.eval_times / changes_at), and commits:
  1. records segment (temp file, fsync, rename);
  2. state checkpoint (temp file, fsync, rename);
  3. MANIFEST.json (temp file, fsync, os.replace)  <- the single commit point. It pins the ingestion-log entry (seq and
     hash) that the run saw; on restart a store whose log lacks that entry, or whose frontier is behind the watermark,
     is refused (MissingFrontierContext / LogCorrupted).
A crash before step 3 leaves the previous manifest in force; orphan files are ignored and overwritten on resume.
Outputs live in a version namespace <root>/<stream>/<version>/; a new version never touches an old namespace.
The coordinator computes nothing about markets (forbidden edge F-6): it orders, persists and hashes.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from .canon import canon, chash
from .schemas import DerivedRecord, HealthRecord

_MR1 = Path(__file__).resolve().parents[1] / "market_intelligence" / "mr1"
if str(_MR1) not in sys.path:
    sys.path.insert(0, str(_MR1))
from ledger import ChainLog  # noqa: E402  (reused unchanged: hash-chained job log)

FAULT_POINTS = ("after_records", "after_checkpoint", "before_manifest")


class InjectedFault(RuntimeError):
    pass


class VersionMismatch(RuntimeError):
    pass


class MissingFrontierContext(RuntimeError):
    """The store does not know the frontier of an active workflow (D-1)."""


def _write_atomic(path: Path, data: bytes, fault=None, point=None):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    if fault == point and point == "before_manifest":
        raise InjectedFault(point)
    os.replace(tmp, path)


def _sha(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()


def evidence_mode(mode: str) -> str:
    """Coordinator mode -> GR-31 (draft) evidence mode. FORWARD_INDEPENDENT is never assigned here (needs GR-32)."""
    return {"REPLAY": "REPLAY", "LIVE": "LIVE_OBSERVATION"}[mode]


def make_record(stream, t, payload, changes, mode) -> dict:
    r = DerivedRecord(stream=stream.name, version=stream.version, eval_time=t, payload=payload,
                      inputs_hash=chash([[list(b), sig] for b, _f, sig in changes]),
                      evidence_mode=evidence_mode(mode)).validate()
    return dict(asdict(r), record_hash=r.record_hash())


class Coordinator:
    def __init__(self, store, stream, root: Path, mode: str = "REPLAY", lateness_ns: int = 0, fault: str | None = None):
        self.store, self.stream, self.mode, self.lateness, self.fault = store, stream, mode, lateness_ns, fault
        self.ns = Path(root) / stream.name / stream.version
        self.ns.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.ns / "MANIFEST.json"
        self.jobs = ChainLog(self.ns / "jobs.jsonl")
        if self.manifest_path.exists():
            m = json.loads(self.manifest_path.read_text())
            for seg in m["segments"]:
                if _sha((self.ns / seg["file"]).read_bytes()) != seg["sha256"]:
                    raise RuntimeError(f"segment {seg['file']} does not match the manifest")
            sb = (self.ns / m["state_file"]).read_bytes()
            if _sha(sb) != m["state_hash"]:
                raise RuntimeError("state checkpoint does not match the manifest")
            self.watermark, self.segments, self.state = m["watermark"], m["segments"], json.loads(sb)
            self.seq = m["seq"]
            if store.frontier is None or store.frontier < self.watermark:
                raise MissingFrontierContext(
                    f"store frontier {store.frontier} is behind this workflow's watermark {self.watermark}")
            if store.log.hash_at(m["store_log_seq"]) != m["store_log_head"]:
                from .ingestion_log import LogCorrupted
                raise LogCorrupted("store ingestion log lacks the entry pinned by this workflow (truncated/rewritten)")
        else:
            self.watermark, self.segments, self.state, self.seq = -1, [], stream.init_state(), 0

    @property
    def frontier(self) -> int:
        return self.watermark

    def advance(self, to_t: int) -> int:
        target = to_t - self.lateness
        if target <= self.watermark:
            return 0
        self.store.commit_frontier(target, consumer=f"{self.stream.name}/{self.stream.version}")   # D-1: before processing
        recs = []
        state = json.loads(canon(self.state))                       # work on a copy; commit replaces it
        for t in self.store.eval_times(self.watermark, target):
            changes = self.store.changes_at(t)
            state, payloads = self.stream.apply(state, changes, t)
            recs += [make_record(self.stream, t, p, changes, self.mode) for p in payloads]
        segments = list(self.segments)
        if recs:
            seg_name = f"seg-{self.seq:06d}.jsonl"
            data = "".join(canon(r) + "\n" for r in recs).encode()
            seg_path = self.ns / seg_name
            tmp = seg_path.with_suffix(".jsonl.tmp")
            with open(tmp, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            if self.fault == "after_records":
                raise InjectedFault("after_records")
            os.replace(tmp, seg_path)
            segments.append(dict(file=seg_name, sha256=_sha(data), n=len(recs)))
        state_b = canon(state).encode()
        state_name = f"state-{self.seq:06d}.json"
        _write_atomic(self.ns / state_name, state_b)
        if self.fault == "after_checkpoint":
            raise InjectedFault("after_checkpoint")
        manifest = dict(stream=self.stream.name, version=self.stream.version, watermark=target, segments=segments,
                        state_file=state_name, state_hash=_sha(state_b), seq=self.seq + 1,
                        store_log_seq=len(self.store.log) - 1, store_log_head=self.store.log.head())
        _write_atomic(self.manifest_path, json.dumps(manifest, indent=1, sort_keys=True).encode(), self.fault,
                      "before_manifest")
        prev = self.watermark
        self.watermark, self.segments, self.state, self.seq = target, segments, state, self.seq + 1
        self.jobs.append(dict(t=target, kind="JOB_RUN", from_watermark=prev, to_watermark=target, n_records=len(recs),
                              status="COMMITTED", label="METADATA"))
        return len(recs)

    def records(self) -> list[dict]:
        out = []
        for seg in self.segments:
            out += [json.loads(l) for l in (self.ns / seg["file"]).read_text().splitlines() if l.strip()]
        return out

    def head(self) -> str:
        return chash([r["record_hash"] for r in self.records()])

    def state_hash(self) -> str:
        return chash(self.state)

    def health(self, t: int) -> HealthRecord:
        return HealthRecord(stream=self.stream.name, t=t, counts=dict(self.store.counts,
                                                                       conflicts_total=len(self.store.conflicts()),
                                                                       pending_corrections=len(self.store.pending())))


def full_recompute(store, stream, upto: int, mode: str = "REPLAY") -> list[dict]:
    """Oracle: every evaluation time t <= upto, from as_of(t) only."""
    out = []
    for t in store.eval_times(-1, upto):
        changes = store.changes_at(t)
        out += [make_record(stream, t, p, changes, mode) for p in stream.recompute(store.as_of(t), changes, t)]
    return out


def head_of(records: list[dict]) -> str:
    return chash([r["record_hash"] for r in records])


def assert_single_version(records: list[dict]) -> str:
    """INV-7: a consumer refuses inputs that mix versions of an upstream stream."""
    versions = {(r["stream"], r["version"]) for r in records}
    streams = {s for s, _ in versions}
    if len(versions) != len(streams):
        raise VersionMismatch(f"mixed versions: {sorted(versions)}")
    return next(iter(versions))[1] if versions else ""
