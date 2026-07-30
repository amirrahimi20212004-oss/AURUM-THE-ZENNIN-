"""Structural proof of ADR-0059's architectural decisions.

Three things are proved here that no unit test can prove:

1. **The package never executes trades, mutates portfolio state,
   automatically approves a hypothesis, or performs presentation.**
2. **Every reuse claim is real** -- this module genuinely imports
   `research.validation_science`/`research.robustness`/`research
   .walkforward`, `hypothesis_generation`, and `edge_intelligence`,
   never reimplementing what they already provide.
3. **Integration with Edge Intelligence creates no cycle**: nothing in
   `edge_intelligence` imports this package, and nothing in this package
   writes into it.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.edge_intelligence
import aurum_core.hypothesis_generation
import aurum_core.validation_intelligence


def _dotted_names(path: pathlib.Path) -> set[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            for alias in node.names:
                names.add(f"{node.module}.{alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
    return names


def _root() -> pathlib.Path:
    assert aurum_core.validation_intelligence.__file__ is not None
    return pathlib.Path(aurum_core.validation_intelligence.__file__).parent


def _all_imports() -> set[str]:
    names: set[str] = set()
    for path in _root().rglob("*.py"):
        names |= _dotted_names(path)
    return names


def _offenders(*, forbidden_prefix: str) -> list[str]:
    return [
        str(path)
        for path in _root().rglob("*.py")
        if any(
            name == forbidden_prefix or name.startswith(f"{forbidden_prefix}.")
            for name in _dotted_names(path)
        )
    ]


# --- never executes, mutates, approves, or presents ---------------------------


def test_never_imports_portfolio() -> None:
    assert _offenders(forbidden_prefix="aurum_core.portfolio") == []


def test_never_imports_a_presentation_module() -> None:
    assert _offenders(forbidden_prefix="aurum_core.operator") == []


def test_never_imports_edge_directly() -> None:
    """Statistics come from `research.validation_science`, never
    `edge.metrics` a second time -- `edge` is reached only for its
    identifiers, via `edge_intelligence`."""
    assert _offenders(forbidden_prefix="aurum_core.edge") == []


def test_never_imports_hypothesis_engine() -> None:
    """Milestone 28 owns registration/acceptance; this module never
    reaches it, so it cannot participate in accepting a hypothesis."""
    assert _offenders(forbidden_prefix="aurum_core.hypothesis_engine") == []


@pytest.mark.parametrize(
    "mutator",
    [
        "accept_hypothesis",
        "create_hypothesis",
        "register_edge",
        "retire_edge",
        "promote",
        "execute_trade",
        "place_order",
    ],
)
def test_never_calls_a_mutating_function(mutator: str) -> None:
    called: set[str] = set()
    for path in _root().rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called.add(node.func.attr)
    assert mutator not in called, mutator


def test_declares_no_sqlalchemy_models() -> None:
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "validation_intelligence" in path.read_text()
    ]
    assert offenders == []


def test_never_opens_a_database_session() -> None:
    for module in (
        "aurum_core.research.db",
        "aurum_core.research.validation_science.db",
    ):
        assert _offenders(forbidden_prefix=module) == []


# --- forbidden modules -------------------------------------------------------------

_FORBIDDEN_PREFIXES = [
    "aurum_core.api",
    "aurum_core.marketdata",
    "aurum_core.intelligence",
    "aurum_core.strategies",
    "aurum_core.risk",
    "aurum_core.pipeline",
    "aurum_core.signals",
    "aurum_core.learning",
    "aurum_core.registry",
    "aurum_core.audit",
    "aurum_core.ai_gateway",
    "aurum_core.shadow",
    "aurum_core.paper",
    "aurum_core.challenger",
    "aurum_core.probability",
    "aurum_core.execution_analysis",
    "aurum_core.discovery",
    "aurum_core.edge",
    "aurum_core.feature_mining",
    "aurum_core.knowledge_graph",
    "aurum_core.research_scheduler",
    "aurum_core.relationship_discovery",
    "aurum_core.hypothesis_engine",
    "aurum_core.monte_carlo_scenario_engine",
    "aurum_core.behavioural_finance",
    "aurum_core.market_universe",
    "aurum_core.research_registry",
    "aurum_core.strategy_evolution",
    "aurum_core.alpha_discovery",
    "aurum_core.research_orchestrator",
    "aurum_core.portfolio_intelligence",
    "aurum_core.decision_engine",
    "aurum_core.analytics",
    "aurum_core.portfolio",
    "aurum_core.operator",
]


@pytest.mark.parametrize("forbidden_prefix", _FORBIDDEN_PREFIXES)
def test_no_file_imports_forbidden_module(forbidden_prefix: str) -> None:
    assert _offenders(forbidden_prefix=forbidden_prefix) == []


def test_forbidden_prefix_list_matches_the_contract() -> None:
    assert len(_FORBIDDEN_PREFIXES) == 35


# --- reuse proofs: what this module genuinely consumes ------------------------------


def test_imports_research_validation_science() -> None:
    assert any(
        name.startswith("aurum_core.research.validation_science")
        for name in _all_imports()
    )


def test_imports_research_robustness() -> None:
    assert any(
        name == "aurum_core.research.robustness"
        or name.startswith("aurum_core.research.robustness.")
        for name in _all_imports()
    )


def test_imports_research_walkforward() -> None:
    """Reused indirectly through `validation_science.scientific_tests`
    and directly for window generation."""
    reaches_walkforward = any("walkforward" in name for name in _all_imports()) or any(
        "run_walk_forward_optimisation" in name for name in _all_imports()
    )
    assert reaches_walkforward


def test_imports_hypothesis_generation_scoring() -> None:
    """The explainability primitive, reused rather than duplicated."""
    assert any(
        name.startswith("aurum_core.hypothesis_generation.scoring")
        for name in _all_imports()
    )


def test_imports_edge_intelligence_identifiers() -> None:
    assert any(
        name.startswith("aurum_core.edge_intelligence.identifiers")
        for name in _all_imports()
    )


def test_imports_validation_evidence_engine_interfaces() -> None:
    """The six deferred Protocols this module fulfils."""
    assert any(
        name.startswith("aurum_core.validation_evidence_engine.interfaces")
        for name in _all_imports()
    )


def test_imports_no_other_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.research",
        "aurum_core.edge_intelligence",
        "aurum_core.hypothesis_generation",
        "aurum_core.validation_evidence_engine",
        "aurum_core.validation_intelligence",
    )
    offenders = sorted(
        name
        for name in _all_imports()
        if name.startswith("aurum_core.")
        and name != "aurum_core"
        and not name.startswith(permitted)
    )
    assert offenders == []


# --- no cycle with Edge Intelligence ------------------------------------------------


def test_edge_intelligence_does_not_import_this_package() -> None:
    assert aurum_core.edge_intelligence.__file__ is not None
    root = pathlib.Path(aurum_core.edge_intelligence.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("validation_intelligence" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_hypothesis_generation_does_not_import_this_package() -> None:
    assert aurum_core.hypothesis_generation.__file__ is not None
    root = pathlib.Path(aurum_core.hypothesis_generation.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("validation_intelligence" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_all_packages_import_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.validation_intelligence is not None
    assert aurum_core.hypothesis_generation is not None
    assert aurum_core.edge_intelligence is not None
    assert aurum_core is not None
