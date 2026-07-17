"""Closed vocabularies and the validation lifecycle state machine
(`docs/47` §3/§5.1, ADR-0031). No validation-domain vocabulary exists
here at all -- a validation's implicit domain is already carried by
whatever hypothesis its `related_hypothesis_id` points at (ADR-0031
Context). `archived` and `rejected` are each reachable from multiple
source statuses via the *same* single operation (`archive_validation`/
`reject_validation`) -- never two ambiguous ones, mirroring
`research_scheduler.cancel()`/`relationship_discovery.
retire_relationship()`/`hypothesis_engine.archive_hypothesis()`'s
identical precedent.
"""

from typing import Literal, get_args

ValidationType = Literal[
    "statistical",
    "robustness",
    "walk_forward",
    "cross_validation",
    "out_of_sample",
    "stability",
]
ALL_VALIDATION_TYPES: frozenset[str] = frozenset(get_args(ValidationType))

ValidationStatus = Literal[
    "pending", "running", "passed", "failed", "rejected", "archived"
]
ALL_VALIDATION_STATUSES: frozenset[str] = frozenset(get_args(ValidationStatus))

EvidenceGrade = Literal["grade_a", "grade_b", "grade_c", "grade_d", "rejected"]
ALL_EVIDENCE_GRADES: frozenset[str] = frozenset(get_args(EvidenceGrade))

EventKind = Literal[
    "CREATED",
    "STARTED",
    "PASSED",
    "FAILED",
    "REJECTED",
    "EVIDENCE_GRADE_ASSIGNED",
    "ARCHIVED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "archived"}),
    "running": frozenset({"passed", "failed", "archived"}),
    "passed": frozenset({"rejected", "archived"}),
    "failed": frozenset({"rejected", "archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal validation-status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors `challenger.lifecycle`/`discovery.lifecycle`/
    `research_scheduler.vocabulary`/`relationship_discovery.lifecycle`/
    `hypothesis_engine.lifecycle`'s identical discipline)."""


def is_valid_validation_type(value: str) -> bool:
    return value in ALL_VALIDATION_TYPES


def is_valid_evidence_grade(value: str) -> bool:
    return value in ALL_EVIDENCE_GRADES


def assert_legal_transition(
    current: ValidationStatus, target: ValidationStatus
) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal validation-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
