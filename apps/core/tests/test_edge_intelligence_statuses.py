"""The five-status vocabulary and its mapping onto Milestone 44's
shipped seven (`docs/73` §4, ADR-0057).

The load-bearing test here is `test_every_upstream_status_is_mapped`:
the mapping is checked against `edge_lifecycle.ALL_EDGE_STATUSES`
directly, so a status added upstream fails here rather than silently
falling through."""

import pytest

from aurum_core.edge_intelligence.statuses import (
    ALL_EDGE_INTELLIGENCE_STATUSES,
    UnknownEdgeStatusError,
    is_valid_edge_intelligence_status,
    map_lifecycle_status,
    mapped_lifecycle_statuses,
)
from aurum_core.research.edge_lifecycle.lifecycle import ALL_EDGE_STATUSES

_EXPECTED_MAPPING = [
    ("candidate", "candidate"),
    ("validated", "candidate"),
    ("active", "active"),
    ("monitoring", "watch"),
    ("weakening", "watch"),
    ("under_review", "quarantined"),
    ("retired", "retired"),
]


@pytest.mark.parametrize(("lifecycle_status", "expected"), _EXPECTED_MAPPING)
def test_map_lifecycle_status(lifecycle_status: str, expected: str) -> None:
    assert map_lifecycle_status(lifecycle_status) == expected


def test_every_upstream_status_is_mapped() -> None:
    """Checked against the shipped vocabulary itself, not a copy -- a
    status added to Milestone 44 fails here."""
    assert set(mapped_lifecycle_statuses()) == set(ALL_EDGE_STATUSES)


@pytest.mark.parametrize("lifecycle_status", sorted(ALL_EDGE_STATUSES))
def test_every_upstream_status_maps_without_raising(lifecycle_status: str) -> None:
    assert map_lifecycle_status(lifecycle_status) in ALL_EDGE_INTELLIGENCE_STATUSES


@pytest.mark.parametrize(
    "unknown", ["", "Candidate", "ACTIVE", "unknown", "promoted", "dead", "watch"]
)
def test_map_rejects_an_unknown_status(unknown: str) -> None:
    """Never silently defaulted -- an unrecognised upstream state must
    not look safe. Note `watch` is rejected too: it is *this* module's
    vocabulary, not an upstream one."""
    with pytest.raises(UnknownEdgeStatusError):
        map_lifecycle_status(unknown)


def test_unknown_status_error_is_a_value_error() -> None:
    assert issubclass(UnknownEdgeStatusError, ValueError)


def test_unknown_status_error_lists_the_known_statuses() -> None:
    with pytest.raises(UnknownEdgeStatusError, match="candidate"):
        map_lifecycle_status("nope")


@pytest.mark.parametrize(
    "status", ["candidate", "active", "watch", "quarantined", "retired"]
)
def test_is_valid_edge_intelligence_status_accepts(status: str) -> None:
    assert is_valid_edge_intelligence_status(status)


@pytest.mark.parametrize(
    "status", ["validated", "monitoring", "weakening", "under_review", "", "Active"]
)
def test_is_valid_edge_intelligence_status_rejects(status: str) -> None:
    assert not is_valid_edge_intelligence_status(status)


def test_there_are_exactly_five_statuses() -> None:
    assert len(ALL_EDGE_INTELLIGENCE_STATUSES) == 5


def test_statuses_are_frozen() -> None:
    assert isinstance(ALL_EDGE_INTELLIGENCE_STATUSES, frozenset)


def test_mapped_lifecycle_statuses_is_sorted() -> None:
    """Stable ordering is mandatory throughout (milestone Determinism)."""
    statuses = mapped_lifecycle_statuses()
    assert list(statuses) == sorted(statuses)


def test_mapping_is_deterministic() -> None:
    assert [map_lifecycle_status(s) for s in mapped_lifecycle_statuses()] == [
        map_lifecycle_status(s) for s in mapped_lifecycle_statuses()
    ]


def test_retired_is_the_only_status_mapping_to_retired() -> None:
    """A retired edge must never project as anything else."""
    retired_sources = [
        s for s in mapped_lifecycle_statuses() if map_lifecycle_status(s) == "retired"
    ]
    assert retired_sources == ["retired"]


def test_mapping_is_surjective_onto_the_five() -> None:
    """Every one of this module's five statuses is genuinely reachable
    -- a status nothing maps to would be dead vocabulary."""
    produced = {map_lifecycle_status(s) for s in mapped_lifecycle_statuses()}
    assert produced == ALL_EDGE_INTELLIGENCE_STATUSES
