"""Bounded parallel research scheduler (directive §13).

Independent experiments — across families and instruments — run
concurrently in separate worker processes; dependent experiments within
a family (validation after development, controls after their parent)
wait for their dependencies through the store's `depends_on` gate.

What it guarantees:

* **Bounded**: at most `Budget.max_workers` processes; no dispatch when
  available memory or free disk falls below the budget's floor.
* **Budgeted**: hard caps on experiments per session and wall-clock
  time; when either is reached, dispatch stops and running work drains.
* **Deterministic results under concurrency**: workers only compute;
  every write (store, ledger, MLflow, memory) happens in this process in
  completion order, and each experiment's output depends only on its
  spec, so results are bit-identical whatever the worker count.
* **Resumable**: experiments left RUNNING by a dead session are
  re-queued on start; completed ones are never re-run (content ids).
* **Cancellable**: `request_cancel()` or a `CANCEL` file in the state
  directory stops dispatch, cancels the queue, and drains running work.
* **Observable**: `progress.json` is rewritten after every completion.
"""

from __future__ import annotations

import json
import multiprocessing
import os
import time
import traceback
import uuid
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.orchestration.experiment import (
    ExperimentBlockedError,
    ExperimentSpec,
    run_experiment,
    summarise_for_index,
)
from aurum_core.strategy_lab.orchestration.ledger import EvidenceLedger
from aurum_core.strategy_lab.orchestration.resources import (
    default_worker_count,
    snapshot,
)
from aurum_core.strategy_lab.orchestration.store import ExperimentStore


@dataclass(frozen=True, slots=True)
class Budget:
    max_workers: int | None = None
    """None = cpu count - 1, capped at 6."""
    max_experiments: int = 200
    max_wall_seconds: float = 3600.0
    min_available_memory_gb: float = 1.5
    max_memory_fraction: float = 0.75
    """Never dispatch while used memory exceeds this share of total."""
    min_free_disk_gb: float = 2.0
    experiment_timeout_seconds: float = 1800.0
    lease_seconds: float = 7200.0
    max_tasks_per_worker: int = 40
    max_pool_restarts: int = 3


@dataclass(slots=True)
class SessionStats:
    session_id: str
    started: float
    dispatched: int = 0
    succeeded: int = 0
    failed: int = 0
    blocked: int = 0
    retried: int = 0
    timed_out: int = 0
    recovered: list[str] = field(default_factory=list)
    cancelled: int = 0
    stop_reason: str = ""
    worker_count: int = 0
    peak_parallel: int = 0

    def as_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["elapsed_seconds"] = round(time.time() - self.started, 1)
        return out


ResultHook = Callable[[dict[str, Any], ExperimentSpec], None]


def _worker(spec_json: str, state_dir: str) -> dict[str, Any]:
    """Runs in a worker process. Raises ExperimentBlockedError for gate
    refusals (pickled back to the parent)."""
    spec = ExperimentSpec.from_json(spec_json)
    return run_experiment(spec, state_dir=Path(state_dir))


_NON_RETRYABLE = (
    ValueError,
    KeyError,
    TypeError,
    AssertionError,
    ZeroDivisionError,
    IndexError,
)


def git_commit(cwd: Path | None = None) -> str:
    env = os.environ.get("AURUM_CODE_COMMIT")
    if env:
        return env
    head = Path(cwd or Path(__file__).resolve()).resolve()
    for parent in [head, *head.parents]:
        git = parent / ".git"
        if git.is_dir():
            ref = (git / "HEAD").read_text().strip()
            if ref.startswith("ref: "):
                ref_path = git / ref[5:]
                if ref_path.exists():
                    return ref_path.read_text().strip()[:12]
                packed = git / "packed-refs"
                if packed.exists():
                    for line in packed.read_text().splitlines():
                        if line.endswith(ref[5:]):
                            return line.split()[0][:12]
                return "unknown"
            return ref[:12]
    return "unknown"


class ParallelResearchScheduler:
    def __init__(
        self,
        state_dir: Path,
        *,
        budget: Budget | None = None,
        on_result: ResultHook | None = None,
        mirror: Any | None = None,
        log: Callable[[str], None] = print,
    ) -> None:
        self.state_dir = state_dir
        self.store = ExperimentStore(state_dir)
        self.ledger = EvidenceLedger(state_dir / "evidence.jsonl")
        self.budget = budget or Budget()
        self.on_result = on_result
        self.mirror = mirror
        self.log = log
        self.code_commit = git_commit()
        self._cancel = False

    def request_cancel(self) -> None:
        self._cancel = True

    def _cancel_requested(self) -> bool:
        return self._cancel or (self.state_dir / "CANCEL").exists()

    def _resources_ok(self) -> tuple[bool, str]:
        snap = snapshot(self.state_dir)
        if snap.disk_free_gb < self.budget.min_free_disk_gb:
            return (
                False,
                f"disk free {snap.disk_free_gb}GB < {self.budget.min_free_disk_gb}GB",
            )
        if snap.available_memory_gb is not None:
            if snap.available_memory_gb < self.budget.min_available_memory_gb:
                return (
                    False,
                    f"available memory {snap.available_memory_gb}GB below floor",
                )
            if snap.total_memory_gb:
                used = 1 - snap.available_memory_gb / snap.total_memory_gb
                if used > self.budget.max_memory_fraction:
                    return (
                        False,
                        f"memory {used:.0%} used > {self.budget.max_memory_fraction:.0%}",
                    )
        return True, ""

    def _write_progress(
        self,
        stats: SessionStats,
        running: dict[Future[dict[str, Any]], tuple[str, float]],
    ) -> None:
        payload = {
            "session": stats.as_dict(),
            "counts": self.store.counts(),
            "running": [eid for eid, _ in running.values()],
            "resources": snapshot(self.state_dir).as_dict(),
            "budget": asdict(self.budget),
            "budget_remaining": {
                "experiments": max(0, self.budget.max_experiments - stats.dispatched),
                "seconds": max(
                    0.0,
                    round(
                        self.budget.max_wall_seconds - (time.time() - stats.started), 1
                    ),
                ),
            },
            "updated": time.time(),
        }
        tmp = self.state_dir / "progress.json.tmp"
        tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
        os.replace(tmp, self.state_dir / "progress.json")
        self.store.heartbeat(stats.session_id, stats.as_dict())

    def run(self) -> SessionStats:
        snap = snapshot(self.state_dir)
        workers = self.budget.max_workers or default_worker_count(snap)
        session_id = f"sched-{uuid.uuid4().hex[:10]}"
        stats = SessionStats(
            session_id=session_id, started=time.time(), worker_count=workers
        )
        self.store.open_session(
            session_id,
            {**asdict(self.budget), "workers": workers, "resources": snap.as_dict()},
        )
        stats.recovered = self.store.recover(
            live_owners=self.store.live_sessions() - {session_id}
        )
        if stats.recovered:
            self.log(f"recovered {len(stats.recovered)} interrupted experiment(s)")
        ctx = multiprocessing.get_context("spawn")
        running: dict[Future[dict[str, Any]], tuple[str, float]] = {}
        specs: dict[str, ExperimentSpec] = {}
        pool = ProcessPoolExecutor(
            max_workers=workers,
            mp_context=ctx,
            max_tasks_per_child=self.budget.max_tasks_per_worker,
        )
        restarts = 0
        try:
            while True:
                elapsed = time.time() - stats.started
                if self._cancel_requested() and not stats.stop_reason:
                    stats.stop_reason = "cancel requested"
                    stats.cancelled = self.store.cancel_all_queued(
                        reason="cancel requested"
                    )
                can_dispatch = not stats.stop_reason
                if can_dispatch and stats.dispatched >= self.budget.max_experiments:
                    stats.stop_reason = "experiment budget reached"
                    can_dispatch = False
                if can_dispatch and elapsed >= self.budget.max_wall_seconds:
                    stats.stop_reason = "wall-clock budget reached"
                    can_dispatch = False
                if can_dispatch and len(running) < workers:
                    ok, why = self._resources_ok()
                    if not ok:
                        if not running:
                            stats.stop_reason = f"resource floor: {why}"
                        else:
                            self.log(f"holding dispatch: {why}")
                    else:
                        free = workers - len(running)
                        remaining = self.budget.max_experiments - stats.dispatched
                        for q in self.store.ready(limit=min(free, remaining)):
                            if q.experiment_id in specs:
                                continue
                            self.store.claim(
                                q.experiment_id,
                                owner=session_id,
                                lease_seconds=self.budget.lease_seconds,
                            )
                            fut = pool.submit(
                                _worker, q.spec.to_json(), str(self.state_dir)
                            )
                            running[fut] = (q.experiment_id, time.time())
                            specs[q.experiment_id] = q.spec
                            stats.dispatched += 1
                        stats.peak_parallel = max(stats.peak_parallel, len(running))
                if not running:
                    if stats.stop_reason or not self.store.ready(limit=1):
                        stats.stop_reason = stats.stop_reason or "queue empty"
                        break
                    continue
                done, _ = wait(list(running), timeout=1.0, return_when=FIRST_COMPLETED)
                broken = False
                for fut in done:
                    eid, _started = running.pop(fut)
                    broken |= self._handle(fut, eid, specs.pop(eid), stats)
                if broken:
                    # A worker died (OOM kill, segfault). Every in-flight
                    # experiment is re-queued and the pool rebuilt — a
                    # bounded number of times, then the session stops.
                    for _fut, (eid, _s) in list(running.items()):
                        self.store.fail(eid, error="worker pool broke", retryable=True)
                        stats.retried += 1
                    running.clear()
                    specs.clear()
                    pool.shutdown(wait=False, cancel_futures=True)
                    restarts += 1
                    if restarts > self.budget.max_pool_restarts:
                        stats.stop_reason = f"worker pool broke {restarts} times"
                        break
                    pool = ProcessPoolExecutor(
                        max_workers=workers,
                        mp_context=ctx,
                        max_tasks_per_child=self.budget.max_tasks_per_worker,
                    )
                now = time.time()
                for fut, (eid, started) in list(running.items()):
                    if now - started > self.budget.experiment_timeout_seconds:
                        running.pop(fut)
                        specs.pop(eid, None)
                        fut.cancel()
                        self.store.fail(eid, error="timeout", retryable=False)
                        self.ledger.record_failure(eid, error="timeout", final=True)
                        stats.timed_out += 1
                self._write_progress(stats, running)
        finally:
            timed_out = stats.timed_out > 0
            pool.shutdown(wait=not timed_out, cancel_futures=True)
            if timed_out:
                for proc in list(getattr(pool, "_processes", {}).values()):
                    proc.terminate()
            self._write_progress(stats, {})
            self.store.close_session(session_id, stats.as_dict())
        return stats

    def _handle(
        self,
        fut: Future[dict[str, Any]],
        eid: str,
        spec: ExperimentSpec,
        stats: SessionStats,
    ) -> bool:
        """Records one finished future. Returns True if the pool broke."""
        try:
            result = fut.result()
        except ExperimentBlockedError as exc:
            self.store.block(eid, reason=str(exc))
            self.ledger.record_blocked(
                eid,
                strategy_id=spec.strategy_id,
                family_id=spec.family_id,
                reason=str(exc),
            )
            stats.blocked += 1
            if self.on_result:
                self.on_result({"experiment_id": eid, "blocked": str(exc)}, spec)
            return False
        except BrokenProcessPool as exc:
            new = self.store.fail(eid, error=f"worker crashed: {exc}", retryable=True)
            self.ledger.record_failure(
                eid, error=f"worker crashed: {exc}", final=new == "FAILED"
            )
            stats.retried += new == "QUEUED"
            stats.failed += new == "FAILED"
            return True
        except Exception as exc:
            retryable = not isinstance(exc, _NON_RETRYABLE)
            error = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            new = self.store.fail(eid, error=error, retryable=retryable)
            self.ledger.record_failure(eid, error=error, final=new == "FAILED")
            if new == "QUEUED":
                stats.retried += 1
            else:
                stats.failed += 1
            self.log(f"{eid} {new}: {error}")
            return False
        summary = summarise_for_index(result)
        self.store.complete(
            eid, result=result, summary=summary, code_commit=self.code_commit
        )
        self.ledger.record_result(result, code_commit=self.code_commit, summary=summary)
        if self.mirror is not None:
            try:
                self.mirror.log(
                    result,
                    code_commit=self.code_commit,
                    lineage={
                        "parent": spec.parent_experiment_id,
                        "replication_of": spec.replication_of,
                    },
                )
            except Exception as exc:
                self.ledger.append(
                    "mlflow_mirror_failed",
                    {"experiment_id": eid, "error": str(exc)[:500]},
                )
        stats.succeeded += 1
        self.log(
            f"{eid} {result['strategy_id']} {result['partition']} trades={summary['n_trades']} "
            f"avgR={summary['avg_r']} status={summary['status']}"
        )
        if self.on_result:
            self.on_result(result, spec)
        return False
