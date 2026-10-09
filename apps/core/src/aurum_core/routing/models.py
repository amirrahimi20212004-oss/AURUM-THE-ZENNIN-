"""The records a routing pilot produces, and the errors it refuses to guess at.

Everything here is a frozen dataclass or a literal type. A pilot that
cannot be replayed from its own records is not a measurement, and the
whole point of P606's design is that grading never depends on judgement.

**Why `confidence` is a float and not a label.** P606 specified
high/medium/low. The implementation brief specified a float, and the float
is better: calibration is measured by comparing stated confidence against
observed accuracy, and three buckets cannot show a miscalibration curve.
Labels map onto the float at the edges of the system, not inside it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

TaskKind = Literal["discovery", "code_inspection"]
"""The two categories P605 classified as worker-delegatable and P606
scoped the pilot to. Nothing else is routed, by design."""

Arm = Literal["direct", "routed"]
"""`direct` is the frontier model answering with full tool access -- P606's
CEILING, not a control. `routed` is the worker."""


class RoutingError(Exception):
    """A pilot record is malformed or a worker broke its contract.

    Raised rather than defaulted. A benchmark that silently repairs a bad
    worker response measures the repair, not the worker.
    """


@dataclass(frozen=True, slots=True)
class TaskSpec:
    """One benchmark task and the answer computed from the repository.

    `answer` is ground truth, derived by parsing the tree -- see P606's
    `tasks.py`. It is carried with the task so a graded result is
    self-contained and a stored run can be re-graded without the tree.
    """

    task_id: str
    kind: TaskKind
    question: str
    answer: tuple[str, ...]
    scope_hint: str

    def __post_init__(self) -> None:
        if not self.task_id:
            raise RoutingError("task_id must not be empty")
        if not self.answer:
            raise RoutingError(
                f"{self.task_id}: a task with no correct answer cannot be "
                "graded -- recall would be undefined"
            )


@dataclass(frozen=True, slots=True)
class Finding:
    """One claim a worker makes, with the evidence that makes it checkable.

    **`evidence` is required and may not be empty.** P606's design made it
    the cheapest available hallucination brake: a claim carrying a quoted
    line is checkable, a claim without one is an assertion. Allowing an
    empty string here would remove the brake while keeping the field.
    """

    path: str
    claim: str
    evidence: str

    def __post_init__(self) -> None:
        if not self.path.strip():
            raise RoutingError("a finding must name a path")
        if not self.evidence.strip():
            raise RoutingError(
                f"{self.path}: evidence is required -- a claim without a "
                "quoted line is an assertion, not a finding"
            )


@dataclass(frozen=True, slots=True)
class WorkerReport:
    """What a worker returns. The pilot's entire wire format.

    Matches the implementation brief's shape -- findings, evidence,
    confidence, unresolved -- with evidence paired to findings rather than
    carried as a parallel array. **The parallel form is accepted at the
    boundary** (`schema.parse_report`) and paired there, because index
    alignment between two lists is a correctness hazard that should not
    survive into the record.
    """

    task_id: str
    findings: tuple[Finding, ...]
    confidence: float
    unresolved: tuple[str, ...] = ()
    files_inspected: tuple[str, ...] = ()
    escalated: bool = False
    note: str = ""

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise RoutingError(
                f"{self.task_id}: confidence {self.confidence} is outside [0, 1]"
            )
        if self.escalated and self.findings:
            raise RoutingError(
                f"{self.task_id}: an escalating worker returns its reason, "
                "not findings -- a partial answer presented as an escalation "
                "is the failure mode escalation exists to prevent"
            )

    @property
    def paths(self) -> frozenset[str]:
        return frozenset(f.path for f in self.findings)


@dataclass(frozen=True, slots=True)
class Grade:
    """One report scored against ground truth.

    Omissions and hallucinations are counted separately and NEVER netted.
    P606 measured why: an omission costs a re-read and is tolerable up to
    38-74%; a hallucination costs wrong work and has no tolerable rate,
    because it is not detected downstream.
    """

    task_id: str
    arm: Arm
    truth: int
    reported: int
    correct: int
    omissions: tuple[str, ...]
    hallucinations: tuple[str, ...]
    confidence: float
    escalated: bool

    @property
    def recall(self) -> float:
        return self.correct / self.truth if self.truth else 1.0

    @property
    def precision(self) -> float:
        return self.correct / self.reported if self.reported else 1.0

    @property
    def exact(self) -> bool:
        return not self.omissions and not self.hallucinations

    @property
    def hallucinated(self) -> bool:
        """Whether this task produced any fabrication at all.

        The go/no-go criterion is per-task and binary, not a rate: P606
        set NO-GO at *any* hallucinated path in the benchmark.
        """
        return bool(self.hallucinations)


@dataclass(frozen=True, slots=True)
class CalibrationBin:
    """Stated confidence against observed accuracy, for one bucket."""

    lower: float
    upper: float
    count: int
    mean_confidence: float
    mean_accuracy: float

    @property
    def gap(self) -> float:
        """Signed miscalibration. Positive means overconfident."""
        return self.mean_confidence - self.mean_accuracy


@dataclass(frozen=True, slots=True)
class RunMetrics:
    """Everything the pilot reports for one arm."""

    arm: Arm
    tasks: int
    mean_recall: float
    mean_precision: float
    exact_matches: int
    tasks_with_hallucination: int
    total_hallucinations: int
    total_omissions: int
    flagged_omission_share: float
    escalations: int
    calibration_bins: tuple[CalibrationBin, ...] = field(default=())
    expected_calibration_error: float = 0.0
    discrimination: float | None = None
    """Accuracy of high-confidence answers minus low-confidence ones.

    `None` means every answer carried the same confidence, so the question
    is undefined rather than answered negatively."""

    @property
    def hallucination_free(self) -> bool:
        return self.tasks_with_hallucination == 0
