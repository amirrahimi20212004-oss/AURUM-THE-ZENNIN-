"""Scoring a worker report against ground truth, as a set comparison.

**No judgement enters here.** P606's design rests on the pilot's scope
having computable answers, so grading is set arithmetic and nothing else.
Two rules carry the asymmetry P606 measured:

* omissions and hallucinations are counted separately and **never netted**.
  A worker reporting three real files and inventing three more scores 50%
  precision, not "net zero error".
* an escalating worker is scored as having found nothing, but is **not**
  charged a hallucination. Escalation is the honest failure; it costs a
  re-read, which is the cheap outcome.
"""

from __future__ import annotations

from aurum_core.routing.models import Arm, Grade, TaskSpec, WorkerReport


def grade(task: TaskSpec, report: WorkerReport, arm: Arm = "routed") -> Grade:
    """Score one report. Paths are compared after normalising a leading `./`."""
    if report.task_id != task.task_id:
        from aurum_core.routing.models import RoutingError

        raise RoutingError(
            f"report is for {report.task_id!r} but task is {task.task_id!r} -- "
            "a benchmark that grades mismatched pairs measures nothing"
        )

    truth = frozenset(_normalise(p) for p in task.answer)
    claimed = frozenset(_normalise(f.path) for f in report.findings)

    return Grade(
        task_id=task.task_id,
        arm=arm,
        truth=len(truth),
        reported=len(claimed),
        correct=len(truth & claimed),
        omissions=tuple(sorted(truth - claimed)),
        hallucinations=tuple(sorted(claimed - truth)),
        confidence=report.confidence,
        escalated=report.escalated,
    )


def _normalise(path: str) -> str:
    return path.strip().lstrip("./")
