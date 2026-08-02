"""`GraphQuery` (`docs/79` §12, ADR-0063) -- a declarative, structural
node filter."""

import pickle
from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.queries import (
    GraphQuery,
    PropertyFilter,
    build_query,
    matches_query,
    run_query,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _node(node_id: str, label: str, **props: str) -> Node:
    properties = tuple(Property(name=k, value=v) for k, v in props.items())
    return build_node(
        id=node_id, label=label, provenance=_prov(), properties=properties
    )


ALICE = _node("alice", "person", age="30", city="paris")
BOB = _node("bob", "person", age="25", city="london")
ACME = _node("acme", "company", city="paris")
GRAPH = build_graph(nodes=[ALICE, BOB, ACME])


# --- PropertyFilter ----------------------------------------------------------------------


def test_property_filter_holds_name_and_value() -> None:
    pf = PropertyFilter(name="age", value="30")
    assert pf.name == "age"
    assert pf.value == "30"


def test_property_filter_equality() -> None:
    assert PropertyFilter(name="age", value="30") == PropertyFilter(
        name="age", value="30"
    )


def test_property_filter_is_hashable() -> None:
    assert hash(PropertyFilter(name="age", value="30")) == hash(
        PropertyFilter(name="age", value="30")
    )


def test_property_filter_is_frozen() -> None:
    pf = PropertyFilter(name="age", value="30")
    with pytest.raises(AttributeError):
        pf.value = "31"  # type: ignore[misc]


def test_property_filter_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        PropertyFilter("age", "30")  # type: ignore[misc]


# --- GraphQuery / build_query --------------------------------------------------------------


def test_build_query_defaults_to_no_filters() -> None:
    query = build_query()
    assert query.label is None
    assert query.property_filters == ()


def test_build_query_with_label() -> None:
    assert build_query(label="person").label == "person"


def test_build_query_with_property_filters() -> None:
    pf = PropertyFilter(name="age", value="30")
    query = build_query(property_filters=(pf,))
    assert query.property_filters == (pf,)


def test_graph_query_equality() -> None:
    assert build_query(label="person") == build_query(label="person")


def test_graph_query_is_frozen() -> None:
    query = build_query(label="person")
    with pytest.raises(AttributeError):
        query.label = "company"  # type: ignore[misc]


def test_graph_query_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        GraphQuery("person", ())  # type: ignore[misc]


def test_graph_query_pickle_round_trip() -> None:
    query = build_query(
        label="person", property_filters=(PropertyFilter(name="age", value="30"),)
    )
    assert pickle.loads(pickle.dumps(query)) == query


# --- matches_query -----------------------------------------------------------------------


def test_matches_query_no_filters_matches_everything() -> None:
    assert matches_query(ALICE, build_query()) is True


def test_matches_query_label_match() -> None:
    assert matches_query(ALICE, build_query(label="person")) is True


def test_matches_query_label_mismatch() -> None:
    assert matches_query(ALICE, build_query(label="company")) is False


def test_matches_query_property_filter_match() -> None:
    query = build_query(property_filters=(PropertyFilter(name="age", value="30"),))
    assert matches_query(ALICE, query) is True


def test_matches_query_property_filter_mismatch() -> None:
    query = build_query(property_filters=(PropertyFilter(name="age", value="99"),))
    assert matches_query(ALICE, query) is False


def test_matches_query_property_filter_absent_property() -> None:
    query = build_query(
        property_filters=(PropertyFilter(name="nonexistent", value="x"),)
    )
    assert matches_query(ALICE, query) is False


def test_matches_query_multiple_filters_are_conjunctive() -> None:
    query = build_query(
        property_filters=(
            PropertyFilter(name="age", value="30"),
            PropertyFilter(name="city", value="paris"),
        )
    )
    assert matches_query(ALICE, query) is True


def test_matches_query_one_of_multiple_filters_failing_excludes() -> None:
    query = build_query(
        property_filters=(
            PropertyFilter(name="age", value="30"),
            PropertyFilter(name="city", value="london"),
        )
    )
    assert matches_query(ALICE, query) is False


def test_matches_query_label_and_property_combined() -> None:
    query = build_query(
        label="company", property_filters=(PropertyFilter(name="city", value="paris"),)
    )
    assert matches_query(ACME, query) is True
    assert matches_query(ALICE, query) is False


# --- run_query ---------------------------------------------------------------------------


def test_run_query_no_filters_returns_every_node() -> None:
    assert set(run_query(GRAPH, build_query())) == {ALICE, BOB, ACME}


def test_run_query_by_label() -> None:
    result = run_query(GRAPH, build_query(label="person"))
    assert set(result) == {ALICE, BOB}


def test_run_query_by_property() -> None:
    result = run_query(
        GRAPH,
        build_query(property_filters=(PropertyFilter(name="city", value="paris"),)),
    )
    assert set(result) == {ALICE, ACME}


def test_run_query_by_label_and_property() -> None:
    result = run_query(
        GRAPH,
        build_query(
            label="person",
            property_filters=(PropertyFilter(name="city", value="paris"),),
        ),
    )
    assert result == (ALICE,)


def test_run_query_no_matches_returns_empty() -> None:
    assert run_query(GRAPH, build_query(label="nonexistent")) == ()


def test_run_query_result_is_canonically_ordered() -> None:
    result = run_query(GRAPH, build_query(label="person"))
    assert [n.id for n in result] == sorted(n.id for n in result)


def test_run_query_on_empty_graph() -> None:
    empty = build_graph()
    assert run_query(empty, build_query()) == ()


def test_run_query_is_deterministic() -> None:
    assert run_query(GRAPH, build_query(label="person")) == run_query(
        GRAPH, build_query(label="person")
    )
