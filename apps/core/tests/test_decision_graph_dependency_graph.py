"""`DependencyGraph` (`docs/81` §12, "Performance", ADR-0065)."""

import pytest

from aurum_core.decision_graph.dependency_graph import (
    DependencyEdge,
    DependencyGraph,
    InvalidDependencyGraphError,
    build_dependency_graph,
    dependency_edge_sort_key,
)


def test_build_dependency_graph_with_no_edges() -> None:
    graph = build_dependency_graph(states=("a", "b"))
    assert graph.states == ("a", "b")
    assert graph.edges == ()


def test_build_dependency_graph_sorts_states() -> None:
    graph = build_dependency_graph(states=("c", "a", "b"))
    assert graph.states == ("a", "b", "c")


def test_build_dependency_graph_sorts_edges() -> None:
    graph = build_dependency_graph(
        states=("a", "b", "c"),
        edges=(
            DependencyEdge(state="c", depends_on="b"),
            DependencyEdge(state="b", depends_on="a"),
        ),
    )
    assert [(e.state, e.depends_on) for e in graph.edges] == [("b", "a"), ("c", "b")]


def test_build_dependency_graph_rejects_unknown_state_in_edge() -> None:
    with pytest.raises(InvalidDependencyGraphError):
        build_dependency_graph(
            states=("a",), edges=(DependencyEdge(state="a", depends_on="ghost"),)
        )


def test_build_dependency_graph_rejects_unknown_depends_on_state() -> None:
    with pytest.raises(InvalidDependencyGraphError):
        build_dependency_graph(
            states=("a",), edges=(DependencyEdge(state="ghost", depends_on="a"),)
        )


def test_build_dependency_graph_rejects_a_self_loop() -> None:
    with pytest.raises(InvalidDependencyGraphError):
        build_dependency_graph(
            states=("a",), edges=(DependencyEdge(state="a", depends_on="a"),)
        )


def test_build_dependency_graph_rejects_a_two_state_cycle() -> None:
    with pytest.raises(InvalidDependencyGraphError):
        build_dependency_graph(
            states=("a", "b"),
            edges=(
                DependencyEdge(state="a", depends_on="b"),
                DependencyEdge(state="b", depends_on="a"),
            ),
        )


def test_build_dependency_graph_rejects_a_three_state_cycle() -> None:
    with pytest.raises(InvalidDependencyGraphError):
        build_dependency_graph(
            states=("a", "b", "c"),
            edges=(
                DependencyEdge(state="a", depends_on="b"),
                DependencyEdge(state="b", depends_on="c"),
                DependencyEdge(state="c", depends_on="a"),
            ),
        )


# --- dependencies_of / dependents_of ---------------------------------------------------------


def test_dependencies_of_returns_direct_dependencies() -> None:
    graph = build_dependency_graph(
        states=("a", "b", "c"),
        edges=(
            DependencyEdge(state="c", depends_on="a"),
            DependencyEdge(state="c", depends_on="b"),
        ),
    )
    assert graph.dependencies_of("c") == ("a", "b")


def test_dependencies_of_is_empty_for_a_root() -> None:
    graph = build_dependency_graph(
        states=("a", "b"), edges=(DependencyEdge(state="b", depends_on="a"),)
    )
    assert graph.dependencies_of("a") == ()


def test_dependents_of_returns_direct_dependents() -> None:
    graph = build_dependency_graph(
        states=("a", "b", "c"),
        edges=(
            DependencyEdge(state="b", depends_on="a"),
            DependencyEdge(state="c", depends_on="a"),
        ),
    )
    assert graph.dependents_of("a") == ("b", "c")


def test_dependents_of_is_empty_for_a_leaf() -> None:
    graph = build_dependency_graph(
        states=("a", "b"), edges=(DependencyEdge(state="b", depends_on="a"),)
    )
    assert graph.dependents_of("b") == ()


# --- parallelizable_layers ("Performance" section) --------------------------------------------


def test_parallelizable_layers_of_independent_states_is_one_layer() -> None:
    """`docs/81` §12's own named example: Market Data / News / Macro
    Data / Options Data / Portfolio Data with no dependency between
    them -- all in one layer, all *could* run in parallel."""
    graph = build_dependency_graph(
        states=("market_data", "news", "macro_data", "options_data", "portfolio_data")
    )
    layers = graph.parallelizable_layers()
    assert len(layers) == 1
    assert set(layers[0]) == {
        "market_data",
        "news",
        "macro_data",
        "options_data",
        "portfolio_data",
    }


def test_parallelizable_layers_of_a_linear_chain_is_one_state_per_layer() -> None:
    graph = build_dependency_graph(
        states=("a", "b", "c"),
        edges=(
            DependencyEdge(state="b", depends_on="a"),
            DependencyEdge(state="c", depends_on="b"),
        ),
    )
    assert graph.parallelizable_layers() == (("a",), ("b",), ("c",))


def test_parallelizable_layers_of_a_diamond() -> None:
    graph = build_dependency_graph(
        states=("a", "b", "c", "d"),
        edges=(
            DependencyEdge(state="b", depends_on="a"),
            DependencyEdge(state="c", depends_on="a"),
            DependencyEdge(state="d", depends_on="b"),
            DependencyEdge(state="d", depends_on="c"),
        ),
    )
    layers = graph.parallelizable_layers()
    assert layers[0] == ("a",)
    assert set(layers[1]) == {"b", "c"}
    assert layers[2] == ("d",)


def test_parallelizable_layers_never_executes_anything() -> None:
    """A purely structural report -- no side effect, no actual
    concurrency, per "do not implement parallel execution yet.\" """
    graph = build_dependency_graph(states=("a", "b"))
    first = graph.parallelizable_layers()
    second = graph.parallelizable_layers()
    assert first == second


def test_parallelizable_layers_of_empty_graph_is_empty() -> None:
    graph = build_dependency_graph(states=())
    assert graph.parallelizable_layers() == ()


# --- dependency_edge_sort_key -----------------------------------------------------------------


def test_dependency_edge_sort_key_is_state_then_depends_on() -> None:
    edge = DependencyEdge(state="b", depends_on="a")
    assert dependency_edge_sort_key(edge) == ("b", "a")


# --- immutability, equality --------------------------------------------------------------------


def test_dependency_graph_is_frozen() -> None:
    graph = build_dependency_graph(states=("a",))
    with pytest.raises(AttributeError):
        graph.states = ()  # type: ignore[misc]


def test_dependency_graph_equality_is_structural() -> None:
    assert build_dependency_graph(states=("a", "b")) == build_dependency_graph(
        states=("b", "a")
    )


def test_dependency_graph_is_a_dependency_graph_instance() -> None:
    assert isinstance(build_dependency_graph(states=("a",)), DependencyGraph)
