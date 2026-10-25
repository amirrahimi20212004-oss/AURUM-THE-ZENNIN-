"""Persistent experiment state: the work queue, its event history and
the checkpoint every resume starts from.

SQLite (stdlib, WAL mode) so the lab runs on a laptop with no database
server. Exactly one process writes — the scheduler's parent process;
workers only compute and return — so there is no multi-writer locking
to get wrong. `events` is append-only: rows are inserted, never updated
or deleted, and the experiment row's state can always be re-derived
from it.

Crash safety: an experiment is RUNNING under a *lease* (owner session +
expiry). A scheduler that starts and finds RUNNING rows owned by a
session that is not alive re-queues them (counting the attempt), so an
interrupted run resumes without duplicating or losing work. Results are
written to disk atomically *before* the row is marked SUCCEEDED; a crash
between the two re-runs a deterministic experiment and rewrites
byte-identical output.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.orchestration.experiment import ExperimentSpec
from aurum_core.strategy_lab.vocabulary import require_legal_experiment_transition

SCHEMA = """
CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY,
    family_id TEXT NOT NULL,
    strategy_id TEXT NOT NULL,
    generator_id TEXT NOT NULL,
    partition TEXT NOT NULL,
    instrument_key TEXT NOT NULL,
    state TEXT NOT NULL,
    priority REAL NOT NULL,
    spec_json TEXT NOT NULL,
    depends_on TEXT NOT NULL DEFAULT '[]',
    attempts INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 2,
    lease_owner TEXT,
    lease_expires REAL,
    error TEXT,
    result_path TEXT,
    summary_json TEXT,
    code_commit TEXT,
    created_utc TEXT NOT NULL,
    updated_utc TEXT NOT NULL,
    enqueued_by TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_exp_state ON experiments(state, priority);
CREATE INDEX IF NOT EXISTS ix_exp_family ON experiments(family_id, partition);
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    experiment_id TEXT,
    kind TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    pid INTEGER NOT NULL,
    started_utc TEXT NOT NULL,
    heartbeat REAL NOT NULL,
    ended_utc TEXT,
    budget_json TEXT NOT NULL,
    stats_json TEXT NOT NULL DEFAULT '{}'
);
"""


def _now() -> str:
    return datetime.now(tz=UTC).isoformat()


@dataclass(frozen=True, slots=True)
class QueuedExperiment:
    experiment_id: str
    family_id: str
    strategy_id: str
    partition: str
    state: str
    priority: float
    spec: ExperimentSpec
    depends_on: list[str]
    attempts: int
    max_attempts: int


class ExperimentStore:
    def __init__(self, state_dir: Path) -> None:
        self.state_dir = state_dir
        state_dir.mkdir(parents=True, exist_ok=True)
        (state_dir / "results").mkdir(exist_ok=True)
        self._path = state_dir / "lab.sqlite3"
        self._conn = sqlite3.connect(self._path, isolation_level=None, timeout=30)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        self._conn.close()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield self._conn
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        self._conn.execute("COMMIT")

    def _event(
        self,
        conn: sqlite3.Connection,
        experiment_id: str | None,
        kind: str,
        payload: dict[str, Any],
    ) -> None:
        conn.execute(
            "INSERT INTO events (ts, experiment_id, kind, payload) VALUES (?, ?, ?, ?)",
            (
                _now(),
                experiment_id,
                kind,
                json.dumps(payload, sort_keys=True, default=str),
            ),
        )

    # ------------------------------------------------------------- enqueue
    def enqueue(
        self,
        spec: ExperimentSpec,
        *,
        priority: float,
        depends_on: list[str] | None = None,
        max_attempts: int = 2,
        enqueued_by: str = "",
    ) -> bool:
        """Queue `spec`. Returns False (and records a dedup event) if an
        experiment with the same content-addressed id already exists in
        any state — an identical experiment is never run twice."""
        eid = spec.experiment_id
        with self._tx() as conn:
            existing = conn.execute(
                "SELECT state FROM experiments WHERE experiment_id=?", (eid,)
            ).fetchone()
            if existing is not None:
                self._event(
                    conn,
                    eid,
                    "dedup_skipped",
                    {"existing_state": existing[0], "by": enqueued_by},
                )
                return False
            now = _now()
            conn.execute(
                "INSERT INTO experiments (experiment_id, family_id, strategy_id, generator_id, partition, "
                "instrument_key, state, priority, spec_json, depends_on, max_attempts, created_utc, "
                "updated_utc, enqueued_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    eid,
                    spec.family_id,
                    spec.strategy_id,
                    spec.generator_id,
                    spec.partition,
                    spec.dataset.instrument_key,
                    "QUEUED",
                    priority,
                    spec.to_json(),
                    json.dumps(depends_on or []),
                    max_attempts,
                    now,
                    now,
                    enqueued_by,
                ),
            )
            self._event(
                conn,
                eid,
                "queued",
                {
                    "priority": priority,
                    "depends_on": depends_on or [],
                    "by": enqueued_by,
                },
            )
        return True

    # ------------------------------------------------------------- state
    def _transition(
        self, conn: sqlite3.Connection, eid: str, new: str, **fields: Any
    ) -> None:
        row = conn.execute(
            "SELECT state FROM experiments WHERE experiment_id=?", (eid,)
        ).fetchone()
        if row is None:
            raise KeyError(eid)
        require_legal_experiment_transition(row[0], new)
        sets = ", ".join(f"{k}=?" for k in ("state", "updated_utc", *fields))
        conn.execute(
            f"UPDATE experiments SET {sets} WHERE experiment_id=?",
            (new, _now(), *fields.values(), eid),
        )
        self._event(
            conn,
            eid,
            f"state:{row[0]}->{new}",
            {k: v for k, v in fields.items() if k != "summary_json"},
        )

    def claim(self, eid: str, *, owner: str, lease_seconds: float) -> None:
        with self._tx() as conn:
            attempts = conn.execute(
                "SELECT attempts FROM experiments WHERE experiment_id=?", (eid,)
            ).fetchone()[0]
            self._transition(
                conn,
                eid,
                "RUNNING",
                lease_owner=owner,
                lease_expires=time.time() + lease_seconds,
                attempts=attempts + 1,
            )

    def complete(
        self,
        eid: str,
        *,
        result: dict[str, Any],
        summary: dict[str, Any],
        code_commit: str,
    ) -> Path:
        path = self.state_dir / "results" / f"{eid}.json"
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(result, sort_keys=True, default=str, indent=1), encoding="utf-8"
        )
        os.replace(tmp, path)
        with self._tx() as conn:
            self._transition(
                conn,
                eid,
                "SUCCEEDED",
                result_path=str(path),
                summary_json=json.dumps(summary, default=str),
                code_commit=code_commit,
                lease_owner=None,
                lease_expires=None,
                error=None,
            )
        return path

    def fail(self, eid: str, *, error: str, retryable: bool) -> str:
        """Retry (back to QUEUED) while attempts remain and the error is
        retryable; otherwise FAILED. Returns the new state."""
        with self._tx() as conn:
            attempts, max_attempts = conn.execute(
                "SELECT attempts, max_attempts FROM experiments WHERE experiment_id=?",
                (eid,),
            ).fetchone()
            new = "QUEUED" if retryable and attempts < max_attempts else "FAILED"
            self._transition(
                conn, eid, new, error=error[:2000], lease_owner=None, lease_expires=None
            )
            return new

    def block(self, eid: str, *, reason: str) -> None:
        """A gate refused the experiment: terminal FAILED with a BLOCKED
        marker in the summary, so dashboards separate it from a failure
        of the strategy itself."""
        with self._tx() as conn:
            self._transition(
                conn,
                eid,
                "FAILED",
                error=f"BLOCKED: {reason}"[:2000],
                summary_json=json.dumps({"status": "BLOCKED", "reason": reason}),
                lease_owner=None,
                lease_expires=None,
            )

    def cancel(self, eid: str, *, reason: str) -> bool:
        with self._tx() as conn:
            row = conn.execute(
                "SELECT state FROM experiments WHERE experiment_id=?", (eid,)
            ).fetchone()
            if row is None or row[0] not in ("QUEUED", "RUNNING"):
                return False
            self._transition(conn, eid, "CANCELLED", error=reason)
            return True

    def cancel_all_queued(self, *, reason: str) -> int:
        ids = [
            r[0]
            for r in self._conn.execute(
                "SELECT experiment_id FROM experiments WHERE state='QUEUED'"
            )
        ]
        return sum(self.cancel(eid, reason=reason) for eid in ids)

    def recover(self, *, live_owners: set[str]) -> list[str]:
        """Re-queue RUNNING experiments whose owner is not alive or whose
        lease expired. Returns the recovered ids."""
        recovered: list[str] = []
        now = time.time()
        rows = self._conn.execute(
            "SELECT experiment_id, lease_owner, lease_expires FROM experiments WHERE state='RUNNING'"
        ).fetchall()
        for eid, owner, expires in rows:
            if owner in live_owners and (expires or 0) > now:
                continue
            with self._tx() as conn:
                self._transition(
                    conn,
                    eid,
                    "QUEUED",
                    lease_owner=None,
                    lease_expires=None,
                    error=f"recovered after interruption (owner {owner})",
                )
            recovered.append(eid)
        return recovered

    # ------------------------------------------------------------- queries
    def ready(self, limit: int = 50) -> list[QueuedExperiment]:
        """QUEUED experiments whose dependencies all SUCCEEDED, highest
        priority first, FIFO within a priority."""
        rows = self._conn.execute(
            "SELECT experiment_id, family_id, strategy_id, partition, state, priority, spec_json, "
            "depends_on, attempts, max_attempts FROM experiments WHERE state='QUEUED' "
            "ORDER BY priority DESC, created_utc ASC, experiment_id ASC"
        ).fetchall()
        out: list[QueuedExperiment] = []
        for row in rows:
            deps = json.loads(row[7])
            if deps:
                states = dict(
                    self._conn.execute(
                        f"SELECT experiment_id, state FROM experiments WHERE experiment_id IN ({','.join('?' * len(deps))})",
                        deps,
                    ).fetchall()
                )
                if any(states.get(d) in ("FAILED", "CANCELLED") for d in deps):
                    self.cancel(row[0], reason="dependency failed or was cancelled")
                    continue
                if not all(states.get(d) == "SUCCEEDED" for d in deps):
                    continue
            out.append(
                QueuedExperiment(
                    row[0],
                    row[1],
                    row[2],
                    row[3],
                    row[4],
                    row[5],
                    ExperimentSpec.from_json(row[6]),
                    deps,
                    row[8],
                    row[9],
                )
            )
            if len(out) >= limit:
                break
        return out

    def counts(self) -> dict[str, int]:
        return dict(
            self._conn.execute(
                "SELECT state, COUNT(*) FROM experiments GROUP BY state"
            ).fetchall()
        )

    def get(self, eid: str) -> dict[str, Any] | None:
        cur = self._conn.execute(
            "SELECT * FROM experiments WHERE experiment_id=?", (eid,)
        )
        row = cur.fetchone()
        if row is None:
            return None
        return dict(zip([d[0] for d in cur.description], row, strict=True))

    def rows(
        self, where: str = "1=1", params: tuple[Any, ...] = ()
    ) -> list[dict[str, Any]]:
        cur = self._conn.execute(f"SELECT * FROM experiments WHERE {where}", params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]

    def result(self, eid: str) -> dict[str, Any] | None:
        row = self.get(eid)
        if row is None or not row["result_path"]:
            return None
        loaded: dict[str, Any] = json.loads(
            Path(row["result_path"]).read_text(encoding="utf-8")
        )
        return loaded

    def events(
        self, eid: str | None = None
    ) -> list[tuple[str, str | None, str, dict[str, Any]]]:
        q = "SELECT ts, experiment_id, kind, payload FROM events"
        args: tuple[Any, ...] = ()
        if eid is not None:
            q += " WHERE experiment_id=?"
            args = (eid,)
        return [
            (r[0], r[1], r[2], json.loads(r[3]))
            for r in self._conn.execute(q + " ORDER BY seq", args)
        ]

    def family_trials(self, family_id: str) -> int:
        """Every development variant evaluated for the family, counted for
        multiple-testing adjustment — including the failures."""
        row = self._conn.execute(
            "SELECT COUNT(*) FROM experiments WHERE family_id=? AND partition='development' AND state='SUCCEEDED'",
            (family_id,),
        ).fetchone()
        return int(row[0])

    def total_trials(self) -> int:
        return int(
            self._conn.execute(
                "SELECT COUNT(*) FROM experiments WHERE state='SUCCEEDED' AND partition='development'"
            ).fetchone()[0]
        )

    # ------------------------------------------------------------- sessions
    def open_session(self, session_id: str, budget: dict[str, Any]) -> None:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO sessions (session_id, pid, started_utc, heartbeat, budget_json) VALUES (?,?,?,?,?)",
                (
                    session_id,
                    os.getpid(),
                    _now(),
                    time.time(),
                    json.dumps(budget, default=str),
                ),
            )
            self._event(
                conn,
                None,
                "session_opened",
                {"session_id": session_id, "budget": budget},
            )

    def heartbeat(self, session_id: str, stats: dict[str, Any]) -> None:
        self._conn.execute(
            "UPDATE sessions SET heartbeat=?, stats_json=? WHERE session_id=?",
            (time.time(), json.dumps(stats, default=str), session_id),
        )

    def close_session(self, session_id: str, stats: dict[str, Any]) -> None:
        with self._tx() as conn:
            conn.execute(
                "UPDATE sessions SET ended_utc=?, stats_json=? WHERE session_id=?",
                (_now(), json.dumps(stats, default=str), session_id),
            )
            self._event(
                conn, None, "session_closed", {"session_id": session_id, "stats": stats}
            )

    def live_sessions(self, *, stale_seconds: float = 120.0) -> set[str]:
        now = time.time()
        live: set[str] = set()
        for sid, pid, hb, ended in self._conn.execute(
            "SELECT session_id, pid, heartbeat, ended_utc FROM sessions"
        ).fetchall():
            if ended is None and now - hb < stale_seconds and _pid_alive(pid):
                live.add(sid)
        return live


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
