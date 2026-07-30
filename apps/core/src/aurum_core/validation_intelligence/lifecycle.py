"""Validation lifecycle tracking (`docs/75` §4, ADR-0059).

**"Schedule validation tasks"/"Track validation lifecycle" are
satisfied by a fixed, deterministic pipeline order, not a real task
queue.** This module is schema-less and persists nothing (ADR-0059
Context), so there is no event log to append to; instead, the seven
named stages below are the total, always-identical order every
validation run passes through, and `engine.py`'s own result retains
every stage's output. "Scheduling" a validation task means nothing more
than this fixed order -- there is no nondeterministic queue to jump, so
there is nothing to schedule around.

This is the same resolution `hypothesis_generation`/`edge_intelligence`
already reached for "track"/"schedule"-shaped wording in a schema-less
module: a pure pipeline's own fixed stage order stands in for a
persisted lifecycle.
"""

from typing import Literal, get_args

ValidationStage = Literal[
    "received",
    "statistically_evaluated",
    "walk_forward_evaluated",
    "robustness_evaluated",
    "sensitivity_evaluated",
    "decided",
    "explained",
    "published",
]
ALL_VALIDATION_STAGES: frozenset[str] = frozenset(get_args(ValidationStage))

VALIDATION_STAGE_ORDER: tuple[ValidationStage, ...] = (
    "received",
    "statistically_evaluated",
    "walk_forward_evaluated",
    "robustness_evaluated",
    "sensitivity_evaluated",
    "decided",
    "explained",
    "published",
)
"""The fixed, total order every validation run passes through."""


def is_valid_validation_stage(candidate: str) -> bool:
    return candidate in ALL_VALIDATION_STAGES


def stage_index(stage: ValidationStage) -> int:
    """`docs/75` §4. Position within the fixed order -- useful for a
    caller checking "has this run progressed past stage X" without
    hardcoding the tuple itself."""
    return VALIDATION_STAGE_ORDER.index(stage)
