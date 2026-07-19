"""`research.edge_lifecycle.edges.register_edge` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle.edges import register_edge
from aurum_core.research.edge_lifecycle.repository import (
    DuplicateEdgeError,
    list_edge_lifecycle_events,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"edge-lc-edges-test-{uuid4().hex[:12]}"


def test_register_edge_creates_row_in_candidate_status() -> None:
    edge_id = _id()
    edge = register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    assert edge.edge_id == edge_id
    assert edge.status == "candidate"
    assert edge.edge_type == "correlation"
    assert edge.regime_context is None
    assert edge.created_at == _NOW


def test_register_edge_accepts_explicit_regime_context() -> None:
    edge = register_edge(
        edge_id=_id(), edge_type="regime", at=_NOW, regime_context="trending"
    )
    assert edge.regime_context == "trending"


def test_register_edge_generates_id_when_none_supplied() -> None:
    edge = register_edge(edge_type="lead_lag", at=_NOW)
    assert edge.edge_id
    assert edge.status == "candidate"


def test_register_edge_fires_edge_registered_event() -> None:
    edge_id = _id()
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    history = list_edge_lifecycle_events(edge_id)
    assert len(history) == 1
    assert history[0].kind == "EdgeRegistered"
    assert history[0].payload == {"edge_type": "correlation"}
    assert history[0].recorded_at == _NOW


def test_register_edge_rejects_duplicate_edge_id() -> None:
    edge_id = _id()
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    with pytest.raises(DuplicateEdgeError):
        register_edge(edge_id=edge_id, edge_type="cointegration", at=_NOW)


def test_register_edge_rejects_blank_edge_type() -> None:
    with pytest.raises(ValueError, match="edge_type"):
        register_edge(edge_id=_id(), edge_type=" ", at=_NOW)


def test_register_edge_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        register_edge(edge_id=_id(), edge_type="correlation", at=datetime(2024, 1, 1))


def test_register_edge_rejects_blank_regime_context_if_supplied() -> None:
    with pytest.raises(ValueError, match="regime_context"):
        register_edge(
            edge_id=_id(), edge_type="correlation", at=_NOW, regime_context=" "
        )


def test_register_edge_accepts_open_string_edge_type_not_a_closed_vocabulary() -> None:
    """`edge_type` is deliberately not validated against a closed set --
    "future analysis types without modification" (ADR-0046 Context)."""
    edge = register_edge(edge_id=_id(), edge_type="a_future_edge_type", at=_NOW)
    assert edge.edge_type == "a_future_edge_type"


def test_register_edge_two_edges_are_independent() -> None:
    first = register_edge(edge_id=_id(), edge_type="correlation", at=_NOW)
    second = register_edge(edge_id=_id(), edge_type="regime", at=_NOW)
    assert first.edge_id != second.edge_id
    assert first.edge_type != second.edge_type
