"""A file-based render queue, a review queue and an archive.

Plain files on purpose: no broker, no database, nothing for research to
share or contend with. A job moves between directories by atomic rename,
so a crash leaves it visibly in `running/` rather than half-claimed.

The worker renders in a child process at lowered priority, with a
timeout and capped thread counts, so a render can be slow, crash or hang
without touching a backtest. A failed job is recorded and the worker
moves on; nothing here raises into its caller.

Publishing is never automatic. A finished package waits in
`awaiting_review` until a person approves it; marking it published is a
separate, manual step that records where it went.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import ENGINE_VERSION, TEMPLATE
from .adapters import REGISTRY

STATES = ("pending", "running", "done", "failed")
REVIEW = ("awaiting_review", "approved", "rejected", "published", "failed_qa")


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Job:
    job_id: str
    experiment_id: str
    variant: str
    narration: str
    template: str
    engine: str
    created: str
    attempts: int = 0
    error: str = ""
    package: str = ""

    @staticmethod
    def make(experiment_id: str, variant: str, narration: str) -> Job:
        cls, _ = REGISTRY[experiment_id.upper()]
        key = f"{experiment_id.upper()}|{cls.commit}|{variant}|{narration}|{TEMPLATE}|{ENGINE_VERSION}"
        return Job(
            job_id=hashlib.sha256(key.encode()).hexdigest()[:16],
            experiment_id=experiment_id.upper(),
            variant=variant,
            narration=narration,
            template=TEMPLATE,
            engine=ENGINE_VERSION,
            created=now(),
        )


@dataclass
class Queue:
    home: Path  # e.g. apps/video/var
    library: Path  # e.g. apps/video/library
    repo: Path

    def __post_init__(self) -> None:
        for s in STATES:
            (self.home / "queue" / s).mkdir(parents=True, exist_ok=True)
        (self.home / "logs").mkdir(parents=True, exist_ok=True)
        self.library.mkdir(parents=True, exist_ok=True)

    # --- jobs --------------------------------------------------------------------

    def _path(self, state: str, job_id: str) -> Path:
        return self.home / "queue" / state / f"{job_id}.json"

    def find(self, job_id: str) -> tuple[str, Job] | None:
        for s in STATES:
            p = self._path(s, job_id)
            if p.exists():
                return s, Job(**json.loads(p.read_text()))
        return None

    def enqueue(
        self,
        experiment_id: str,
        variant: str = "standard",
        narration: str = "auto",
        retry: bool = False,
    ) -> tuple[str, Job]:
        """Add a job unless an identical one exists. Returns (outcome, job)."""
        job = Job.make(experiment_id, variant, narration)
        found = self.find(job.job_id)
        if found:
            state, old = found
            if state == "failed" and retry:
                self._path("failed", old.job_id).rename(
                    self._path("pending", old.job_id)
                )
                return "requeued", old
            return f"duplicate ({state})", old
        self._path("pending", job.job_id).write_text(json.dumps(asdict(job), indent=1))
        return "queued", job

    def jobs(self, state: str) -> list[Job]:
        return [
            Job(**json.loads(p.read_text()))
            for p in sorted((self.home / "queue" / state).glob("*.json"))
        ]

    @contextlib.contextmanager
    def _lock(self) -> Iterator[bool]:
        fh = open(self.home / "worker.lock", "w")  # noqa: SIM115 - held for the block
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            fh.close()
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()

    def work(
        self, max_jobs: int = 1, timeout: float = 1800, render_workers: int = 2
    ) -> list[dict[str, Any]]:
        """Run up to `max_jobs` pending jobs, one at a time. Never raises."""
        results: list[dict[str, Any]] = []
        with self._lock() as mine:
            if not mine:
                return [{"outcome": "another worker holds the lock"}]
            for _ in range(max_jobs):
                pending = sorted((self.home / "queue" / "pending").glob("*.json"))
                if not pending:
                    break
                src = pending[0]
                dst = self.home / "queue" / "running" / src.name
                try:
                    src.rename(dst)  # the atomic claim
                except FileNotFoundError:
                    continue
                job = Job(**json.loads(dst.read_text()))
                job.attempts += 1
                results.append(self._run(job, dst, timeout, render_workers))
        return results

    def _run(
        self, job: Job, running: Path, timeout: float, render_workers: int
    ) -> dict[str, Any]:
        log = self.home / "logs" / f"{job.job_id}.log"
        cmd = [
            sys.executable,
            "-m",
            "aurum_video",
            "--repo",
            str(self.repo),
            "build",
            job.experiment_id,
            "--variant",
            job.variant,
            "--narration",
            job.narration,
            "--workers",
            str(render_workers),
            "--out",
            str(self.library),
            "--qa",
            "--json",
        ]
        env = dict(os.environ)
        # keep numeric libraries and the encoder from fanning out across every core
        for var in (
            "OMP_NUM_THREADS",
            "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS",
        ):
            env[var] = "1"
        started = time.monotonic()
        try:
            with open(log, "w") as fh:
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=fh,
                    env=env,
                    timeout=timeout,
                    check=False,
                    preexec_fn=((lambda: os.nice(15)) if hasattr(os, "nice") else None),
                )
            out = proc.stdout.decode().strip().splitlines()
            payload = json.loads(out[-1]) if out else {}
            ok = proc.returncode == 0 and payload.get("qa_passed") is True
            job.package = payload.get("package", "")
            if proc.returncode != 0:
                job.error = f"exit {proc.returncode}; see {log}"
            elif not ok:
                job.error = "QA failed; package kept, not queued for review"
        except subprocess.TimeoutExpired:
            ok, job.error = False, f"timed out after {timeout:.0f}s"
        except Exception as exc:  # a worker must survive any single job
            ok, job.error = False, f"{type(exc).__name__}: {exc}"
        state = "done" if ok else "failed"
        running.rename(self._path(state, job.job_id))
        self._path(state, job.job_id).write_text(json.dumps(asdict(job), indent=1))
        if job.package:
            self.record(
                Path(job.package),
                "awaiting_review" if ok else "failed_qa",
                note=job.error,
            )
        return {
            "job": job.job_id,
            "experiment": job.experiment_id,
            "outcome": state,
            "seconds": round(time.monotonic() - started, 1),
            "error": job.error,
        }

    # --- detection ---------------------------------------------------------------------

    def scan(
        self, variant: str = "standard", narration: str = "auto"
    ) -> list[tuple[str, str]]:
        """Enqueue every completed experiment that has an adapter and whose
        pinned commit is present. Completion means the adapter's evidence
        builds and carries a verdict; anything else is reported, not run."""
        from .sources import GitEvidence

        out = []
        for exp, (cls, _spec) in sorted(REGISTRY.items()):
            adapter = cls()
            try:
                ev = adapter.build(GitEvidence(self.repo, "", adapter.commit))
            except Exception as exc:
                out.append((exp, f"skipped: evidence does not build ({exc})"))
                continue
            if not ev.verdict.status:
                out.append((exp, "skipped: no verdict"))
                continue
            outcome, _job = self.enqueue(exp, variant, narration)
            out.append((exp, outcome))
        return out

    # --- review and archive -------------------------------------------------------------

    def _index_path(self) -> Path:
        return self.library / "index.json"

    def index(self) -> dict[str, dict[str, Any]]:
        p = self._index_path()
        data: dict[str, dict[str, Any]] = (
            json.loads(p.read_text()) if p.exists() else {}
        )
        return data

    def record(
        self, package: Path, status: str, note: str = "", url: str = ""
    ) -> dict[str, Any]:
        if status not in REVIEW:
            raise ValueError(f"unknown review status {status}")
        man = json.loads((package / "manifest.json").read_text())
        idx = self.index()
        entry = idx.get(man["video_id"], {})
        history = entry.get("history", [])
        history.append({"at": now(), "status": status, "note": note})
        entry.update(
            {
                "video_id": man["video_id"],
                "experiment_id": man["experiment_id"],
                "variant": man["variant"],
                "template": man["template"],
                "engine_version": man["engine_version"],
                "evidence_commit": man["versioning"]["pinned_commit"],
                "evidence_files": man["versioning"]["evidence_files"],
                "package": (
                    str(package.relative_to(self.library))
                    if package.is_relative_to(self.library)
                    else str(package)
                ),
                "manifest_sha256": hashlib.sha256(
                    (package / "manifest.json").read_bytes()
                ).hexdigest(),
                "status": status,
                "history": history,
            }
        )
        if url:
            entry["published_url"] = url
        idx[man["video_id"]] = entry
        self._index_path().write_text(json.dumps(idx, indent=1, sort_keys=True))
        (package / "review.json").write_text(
            json.dumps({"status": status, "history": history}, indent=1)
        )
        return entry

    def transition(
        self, video_id: str, status: str, note: str = "", url: str = ""
    ) -> dict[str, Any]:
        idx = self.index()
        if video_id not in idx:
            raise KeyError(f"no video {video_id} in the archive")
        current = idx[video_id]["status"]
        allowed = {
            "awaiting_review": {"approved", "rejected"},
            "approved": {"published", "rejected"},
            "rejected": {"awaiting_review"},
            "failed_qa": set(),
            "published": set(),
        }
        if status not in allowed.get(current, set()):
            raise ValueError(f"{video_id}: cannot go from {current} to {status}")
        if status == "published" and not url:
            raise ValueError(
                "marking a video published needs the URL it was published at"
            )
        return self.record(self.library / idx[video_id]["package"], status, note, url)
