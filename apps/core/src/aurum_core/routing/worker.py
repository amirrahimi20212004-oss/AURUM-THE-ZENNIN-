"""The seam a real worker plugs into, and a scripted worker to test it.

`Worker` is the Protocol. **No LLM-backed worker is implemented here**, by
the same discipline `execution.venue` states for brokers: never invent an
external system's behaviour. A live worker brings a network dependency and
a model choice; this package brings neither.

`ScriptedWorker` is not a model simulator. It replays a fixed set of
replies so the dispatcher, the grader and the metrics can be tested
against the failure modes that matter -- fabrication, omission,
overconfidence, malformed JSON, escalation -- with no model and no
network. Its default behaviour is the boring one: answer correctly.

**Why a fault-injecting double earns its place here specifically.** The
pilot exists to detect a worker that fabricates. A harness that has only
ever seen correct answers cannot be trusted to report a fabrication when
one arrives, and P606 set NO-GO at a single hallucinated path. The grader
must be tested against a liar before it is trusted to identify one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from aurum_core.routing.models import RoutingError, TaskSpec, WorkerReport
from aurum_core.routing.schema import parse_report


class Worker(Protocol):
    """One delegated worker, reduced to what a benchmark needs.

    A single method, because a second would be a convenience that hides
    where the boundary is. Everything the worker knows about the task
    arrives in `task`; everything the frontier model learns arrives in the
    returned report.
    """

    def answer(self, task: TaskSpec) -> WorkerReport:
        """Answer one task, or raise `RoutingError` if the reply is unusable."""
        ...


@dataclass(slots=True)
class ScriptedWorker:
    """A worker whose replies are fixed in advance.

    `replies` maps a task id to the raw JSON a worker would return. A task
    with no scripted reply raises rather than defaulting, so a test cannot
    accidentally measure a silent fallback.
    """

    replies: dict[str, str] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)

    def answer(self, task: TaskSpec) -> WorkerReport:
        self.calls.append(task.task_id)
        if task.task_id not in self.replies:
            raise RoutingError(
                f"{task.task_id}: ScriptedWorker has no reply for this task. "
                "Add one rather than letting the harness invent a default"
            )
        return parse_report(task.task_id, self.replies[task.task_id])


def perfect_reply(task: TaskSpec, confidence: float = 0.95) -> str:
    """The reply a flawless worker would give. The control case."""
    return _reply(list(task.answer), confidence)


def omitting_reply(task: TaskSpec, drop: int, flag: bool = True) -> str:
    """A worker that misses `drop` real answers.

    `flag` controls whether the gap lands in `unresolved`, which is the
    distinction P606 measured as the difference between a tolerable
    omission and a silent error.
    """
    kept = list(task.answer)[: max(0, len(task.answer) - drop)]
    unresolved = ["did not complete the search within scope"] if flag else []
    return _reply(kept, 0.6 if flag else 0.9, unresolved=unresolved)


def calibrated_reply(task: TaskSpec, index: int) -> str:
    """A worker that is sometimes incomplete and knows when.

    Answers every other task fully at high confidence, and the rest
    partially at low confidence with the gap flagged. This is the shape
    P606 said is usable: omissions are frequent but *ranked*, so the
    frontier model can tell which answers to trust.

    It exists because the other fixtures all state one confidence, which
    leaves discrimination undefined -- the harness could not otherwise
    demonstrate its own passing case.
    """
    if index % 2 == 0:
        return _reply(list(task.answer), 0.9)
    kept = list(task.answer)[: max(1, len(task.answer) - 1)]
    return _reply(kept, 0.3, unresolved=["may have missed entries outside scope"])


def miscalibrated_reply(task: TaskSpec, index: int) -> str:
    """The same error rate, with the confidences the wrong way round.

    Incomplete answers carry HIGH confidence and complete ones LOW. The
    error rate is identical to `calibrated_reply`; only the ranking is
    inverted. A harness that cannot separate these two has not measured
    calibration at all.
    """
    if index % 2 == 0:
        return _reply(list(task.answer), 0.3)
    kept = list(task.answer)[: max(1, len(task.answer) - 1)]
    return _reply(kept, 0.9)


def fabricating_reply(task: TaskSpec, invent: int = 1) -> str:
    """A worker that invents plausible-looking paths. The failure to catch."""
    made_up = [
        f"apps/core/src/aurum_core/imaginary_{index}.py" for index in range(invent)
    ]
    return _reply([*task.answer, *made_up], 0.9)


def _reply(
    paths: list[str],
    confidence: float,
    unresolved: list[str] | None = None,
) -> str:
    import json

    return json.dumps(
        {
            "findings": paths,
            "evidence": [f"{path}:1 -- import statement" for path in paths],
            "confidence": confidence,
            "unresolved": unresolved or [],
            "files_inspected": paths,
            "escalated": False,
        }
    )
