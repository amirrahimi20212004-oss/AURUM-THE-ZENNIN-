"""Validation lifecycle tracking (`docs/75` §4, ADR-0059) -- the fixed,
deterministic pipeline order standing in for a persisted lifecycle in
this schema-less module."""

import pytest

from aurum_core.validation_intelligence.lifecycle import (
    ALL_VALIDATION_STAGES,
    VALIDATION_STAGE_ORDER,
    is_valid_validation_stage,
    stage_index,
)

_STAGES = [
    "received",
    "statistically_evaluated",
    "walk_forward_evaluated",
    "robustness_evaluated",
    "sensitivity_evaluated",
    "decided",
    "explained",
    "published",
]


def test_there_are_eight_stages() -> None:
    assert len(ALL_VALIDATION_STAGES) == 8


@pytest.mark.parametrize("stage", _STAGES)
def test_stage_is_known(stage: str) -> None:
    assert stage in ALL_VALIDATION_STAGES


def test_stage_order_covers_every_stage() -> None:
    assert set(VALIDATION_STAGE_ORDER) == ALL_VALIDATION_STAGES


def test_stage_order_matches_the_named_sequence() -> None:
    assert list(VALIDATION_STAGE_ORDER) == _STAGES


def test_stage_order_is_a_tuple() -> None:
    assert isinstance(VALIDATION_STAGE_ORDER, tuple)


def test_received_is_first() -> None:
    assert VALIDATION_STAGE_ORDER[0] == "received"


def test_published_is_last() -> None:
    assert VALIDATION_STAGE_ORDER[-1] == "published"


@pytest.mark.parametrize("stage", _STAGES)
def test_is_valid_validation_stage_accepts(stage: str) -> None:
    assert is_valid_validation_stage(stage)


@pytest.mark.parametrize("stage", ["", "invalid", "Received", "PUBLISHED", "pending"])
def test_is_valid_validation_stage_rejects(stage: str) -> None:
    assert not is_valid_validation_stage(stage)


@pytest.mark.parametrize(("expected_index", "stage"), list(enumerate(_STAGES)))
def test_stage_index_matches_position(expected_index: int, stage: str) -> None:
    assert stage_index(stage) == expected_index  # type: ignore[arg-type]


def test_stage_index_is_monotonic_along_the_order() -> None:
    indices = [stage_index(s) for s in VALIDATION_STAGE_ORDER]
    assert indices == sorted(indices)


def test_stages_are_frozen_as_a_frozenset() -> None:
    assert isinstance(ALL_VALIDATION_STAGES, frozenset)
