"""Handing tasks to a worker and collecting what comes back.

The dispatcher is deliberately thin. It does not retry, does not repair a
malformed reply and does not choose a model -- all three are out of scope
per the implementation brief, and each would put a decision inside the
thing being measured.

**A worker that raises is recorded, not dropped.** A benchmark that
silently skips the tasks a worker failed on reports the score of the
subset the worker happened to survive, which is the most flattering number
available and the least true one.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from aurum_core.routing.grading import grade
from aurum_core.routing.models import Arm, Grade, RoutingError, TaskSpec, WorkerReport
from aurum_core.routing.worker import Worker


@dataclass(frozen=True, slots=True)
class DispatchResult:
    """One arm's complete output, including the tasks that failed."""

    arm: Arm
    reports: tuple[WorkerReport, ...]
    grades: tuple[Grade, ...]
    failures: tuple[tuple[str, str], ...]
    """(task_id, error) for every task whose reply could not be parsed."""

    @property
    def attempted(self) -> int:
        return len(self.grades) + len(self.failures)


def dispatch(
    tasks: Sequence[TaskSpec], worker: Worker, arm: Arm = "routed"
) -> DispatchResult:
    """Run every task through one worker and grade what returns."""
    reports: list[WorkerReport] = []
    grades: list[Grade] = []
    failures: list[tuple[str, str]] = []

    for task in tasks:
        try:
            report = worker.answer(task)
        except RoutingError as error:
            failures.append((task.task_id, str(error)))
            continue
        reports.append(report)
        grades.append(grade(task, report, arm=arm))

    return DispatchResult(
        arm=arm,
        reports=tuple(reports),
        grades=tuple(grades),
        failures=tuple(failures),
    )
