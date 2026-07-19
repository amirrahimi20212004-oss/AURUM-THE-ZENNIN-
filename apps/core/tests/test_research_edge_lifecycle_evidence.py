"""`research.edge_lifecycle.evidence.add_edge_evidence` tests. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle.edges import register_edge
from aurum_core.research.edge_lifecycle.evidence import (
    KNOWN_ANALYSIS_TYPES,
    add_edge_evidence,
)
from aurum_core.research.edge_lifecycle.health import EdgeLifecycleParameters
from aurum_core.research.edge_lifecycle.lifecycle import EdgeLifecycleError
from aurum_core.research.edge_lifecycle.monitoring import retire_edge
from aurum_core.research.edge_lifecycle.repository import (
    assemble_edge,
    list_edge_evidence,
    list_edge_lifecycle_events,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"edge-lc-evidence-test-{uuid4().hex[:12]}"


def _new_edge() -> str:
    edge_id = _id()
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    return edge_id


def test_known_analysis_types_contains_the_four_named_types() -> None:
    assert frozenset({"correlation", "cointegration", "lead_lag", "regime"}) == (
        KNOWN_ANALYSIS_TYPES
    )


def test_add_edge_evidence_creates_row() -> None:
    edge_id = _new_edge()
    evidence = add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="corr-result-1",
        at=_NOW,
    )
    assert evidence.edge_id == edge_id
    assert evidence.analysis_type == "correlation"
    assert evidence.analysis_reference == "corr-result-1"
    assert evidence.recorded_at == _NOW


def test_add_edge_evidence_accepts_unknown_future_analysis_type() -> None:
    """`analysis_type` is documentation-only, never validated against
    `KNOWN_ANALYSIS_TYPES` -- required for "future analysis types
    without modification" (ADR-0046 Context)."""
    edge_id = _new_edge()
    evidence = add_edge_evidence(
        edge_id=edge_id,
        analysis_type="a_future_analysis_type",
        analysis_reference="ref-1",
        at=_NOW,
    )
    assert evidence.analysis_type == "a_future_analysis_type"


def test_add_edge_evidence_fires_edge_evidence_added_event() -> None:
    edge_id = _new_edge()
    evidence = add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
    )
    history = list_edge_lifecycle_events(edge_id)
    kinds = [event.kind for event in history]
    assert "EdgeEvidenceAdded" in kinds
    added_event = next(e for e in history if e.kind == "EdgeEvidenceAdded")
    assert added_event.payload["edge_evidence_id"] == evidence.edge_evidence_id
    assert added_event.payload["analysis_type"] == "correlation"


def test_add_edge_evidence_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        add_edge_evidence(
            edge_id=_id(),
            analysis_type="correlation",
            analysis_reference="ref-1",
            at=_NOW,
        )


def test_add_edge_evidence_rejects_retired_edge() -> None:
    edge_id = _new_edge()
    retire_edge(edge_id=edge_id, at=_NOW, reason="no longer holds")
    with pytest.raises(EdgeLifecycleError):
        add_edge_evidence(
            edge_id=edge_id,
            analysis_type="correlation",
            analysis_reference="ref-1",
            at=_NOW,
        )


def test_add_edge_evidence_below_min_evidence_count_does_not_validate() -> None:
    edge_id = _new_edge()
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
    )
    assert assemble_edge(edge_id).status == "candidate"


def test_add_edge_evidence_reaching_min_evidence_count_validates() -> None:
    edge_id = _new_edge()
    params = EdgeLifecycleParameters(min_evidence_count=2)
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
        params=params,
    )
    assert assemble_edge(edge_id).status == "candidate"
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="cointegration",
        analysis_reference="ref-2",
        at=_NOW,
        params=params,
    )
    assert assemble_edge(edge_id).status == "validated"


def test_add_edge_evidence_fires_edge_validated_event_exactly_once() -> None:
    edge_id = _new_edge()
    params = EdgeLifecycleParameters(min_evidence_count=1)
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
        params=params,
    )
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="cointegration",
        analysis_reference="ref-2",
        at=_NOW,
        params=params,
    )
    history = list_edge_lifecycle_events(edge_id)
    validated_events = [e for e in history if e.kind == "EdgeValidated"]
    # Only fires the first time the candidate crosses the threshold --
    # after that, the edge is already "validated", so the `current.status
    # == "candidate"` guard in `add_edge_evidence` never re-fires it.
    assert len(validated_events) == 1


def test_add_edge_evidence_with_min_evidence_count_one_validates_immediately() -> None:
    edge_id = _new_edge()
    params = EdgeLifecycleParameters(min_evidence_count=1)
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="regime",
        analysis_reference="ref-1",
        at=_NOW,
        params=params,
    )
    assert assemble_edge(edge_id).status == "validated"


def test_add_edge_evidence_custom_params_respected() -> None:
    edge_id = _new_edge()
    params = EdgeLifecycleParameters(min_evidence_count=5)
    for i in range(4):
        add_edge_evidence(
            edge_id=edge_id,
            analysis_type="correlation",
            analysis_reference=f"ref-{i}",
            at=_NOW,
            params=params,
        )
    assert assemble_edge(edge_id).status == "candidate"
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-final",
        at=_NOW,
        params=params,
    )
    assert assemble_edge(edge_id).status == "validated"


def test_add_edge_evidence_accumulates_in_list_edge_evidence() -> None:
    edge_id = _new_edge()
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
    )
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="lead_lag",
        analysis_reference="ref-2",
        at=_NOW,
    )
    evidence = list_edge_evidence(edge_id)
    assert len(evidence) == 2
    assert {e.analysis_type for e in evidence} == {"correlation", "lead_lag"}


def test_add_edge_evidence_generates_id_when_none_supplied() -> None:
    edge_id = _new_edge()
    evidence = add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
    )
    assert evidence.edge_evidence_id


def test_add_edge_evidence_analysis_reference_is_never_validated_to_exist() -> None:
    """The opaque-reference design (ADR-0046 Context): a nonsense
    `analysis_reference` is accepted without error, since it is never
    dereferenced against `analytics.*`."""
    edge_id = _new_edge()
    evidence = add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="this-reference-does-not-exist-anywhere",
        at=_NOW,
    )
    assert evidence.analysis_reference == "this-reference-does-not-exist-anywhere"
