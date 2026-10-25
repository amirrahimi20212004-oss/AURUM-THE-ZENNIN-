"""Queue: dedupe, failure isolation, and a review step nobody can skip."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from aurum_video.queue import Queue


@pytest.fixture
def q(tmp_path: Path) -> Queue:
    return Queue(tmp_path / "var", tmp_path / "library", tmp_path / "not-a-repo")


def test_identical_jobs_are_deduplicated(q: Queue) -> None:
    first, job = q.enqueue("P812", "standard", "none")
    again, same = q.enqueue("P812", "standard", "none")
    other, diff = q.enqueue("P812", "short", "none")
    assert (first, again, other) == ("queued", "duplicate (pending)", "queued")
    assert job.job_id == same.job_id != diff.job_id


def test_a_failing_job_is_recorded_and_never_raises(q: Queue) -> None:
    q.enqueue("P812", "short", "none")
    results = q.work(max_jobs=3, timeout=120)
    assert len(results) == 1 and results[0]["outcome"] == "failed"
    assert q.jobs("failed") and not q.jobs("running") and not q.jobs("pending")
    outcome, _ = q.enqueue("P812", "short", "none")
    assert outcome == "duplicate (failed)"
    outcome, _ = q.enqueue("P812", "short", "none", retry=True)
    assert outcome == "requeued" and q.jobs("pending")


def test_one_worker_at_a_time(q: Queue) -> None:
    with q._lock() as first:
        assert first
        assert q.work() == [{"outcome": "another worker holds the lock"}]


def _package(q: Queue, vid: str) -> Path:
    pkg = q.library / "P812" / vid
    pkg.mkdir(parents=True)
    man = {
        "video_id": vid,
        "experiment_id": "P812",
        "variant": "standard",
        "template": "t",
        "engine_version": "0",
        "versioning": {"pinned_commit": "c" * 40, "evidence_files": {"a.json": "h"}},
    }
    (pkg / "manifest.json").write_text(json.dumps(man))
    return pkg


def test_review_cannot_be_skipped(q: Queue) -> None:
    pkg = _package(q, "abc")
    q.record(pkg, "awaiting_review")
    with pytest.raises(ValueError, match="cannot go from awaiting_review to published"):
        q.transition("abc", "published", url="https://example.invalid/v")
    q.transition("abc", "approved", note="numbers checked")
    with pytest.raises(ValueError, match="needs the URL"):
        q.transition("abc", "published")
    e = q.transition("abc", "published", url="https://example.invalid/v")
    assert e["status"] == "published" and e["evidence_commit"] == "c" * 40
    assert [h["status"] for h in e["history"]] == [
        "awaiting_review",
        "approved",
        "published",
    ]


def test_failed_qa_is_terminal(q: Queue) -> None:
    pkg = _package(q, "bad")
    q.record(pkg, "failed_qa")
    with pytest.raises(ValueError):
        q.transition("bad", "approved")
