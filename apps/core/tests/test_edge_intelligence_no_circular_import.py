"""Structural proof of ADR-0057's architectural decisions.

Two things are proved here that no other test can prove:

1. **This module is not `aurum_core.intelligence.edge`**, the location
   Milestone 55's instruction named, because `research.snapshots`
   already imports `aurum_core.intelligence.snapshots` -- so a
   subpackage of `intelligence` consuming research outputs would close
   an `intelligence -> research -> intelligence` cycle. The first test
   below asserts that upstream import still exists, so if it is ever
   removed the reasoning in ADR-0057 can be revisited rather than
   silently outliving its justification.

2. **This module never executes trades, mutates portfolio state, or
   performs presentation** (the milestone's Architecture section), and
   never writes to the edge registry it reads.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.edge
import aurum_core.edge_intelligence
import aurum_core.research


def _dotted_names_imported_by(path: pathlib.Path) -> set[str]:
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
    assert aurum_core.edge_intelligence.__file__ is not None
    return pathlib.Path(aurum_core.edge_intelligence.__file__).parent


def _all_imports() -> set[str]:
    names: set[str] = set()
    for path in _root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    return names


def _offenders(*, forbidden_prefix: str) -> list[str]:
    return [
        str(path)
        for path in _root().rglob("*.py")
        if any(
            name == forbidden_prefix or name.startswith(f"{forbidden_prefix}.")
            for name in _dotted_names_imported_by(path)
        )
    ]


# --- why this module is not aurum_core.intelligence.edge ---------------------------


def test_research_still_imports_intelligence() -> None:
    """The premise of ADR-0057's placement decision. If this ever stops
    being true, the cycle argument no longer holds and the decision
    should be revisited -- deliberately asserted so it cannot silently
    outlive its justification."""
    assert aurum_core.research.__file__ is not None
    research_root = pathlib.Path(aurum_core.research.__file__).parent
    importers = [
        path.name
        for path in research_root.rglob("*.py")
        if any(
            name.startswith("aurum_core.intelligence")
            for name in _dotted_names_imported_by(path)
        )
    ]
    assert importers, "research no longer imports intelligence; revisit ADR-0057"


def test_edge_intelligence_is_a_top_level_module() -> None:
    assert aurum_core.edge_intelligence.__name__ == "aurum_core.edge_intelligence"


def test_edge_intelligence_does_not_import_intelligence() -> None:
    """The cycle this placement exists to avoid."""
    assert _offenders(forbidden_prefix="aurum_core.intelligence") == []


# --- the contract's forbidden modules ----------------------------------------------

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
    "aurum_core.feature_mining",
    "aurum_core.knowledge_graph",
    "aurum_core.research_scheduler",
    "aurum_core.relationship_discovery",
    "aurum_core.hypothesis_engine",
    "aurum_core.validation_evidence_engine",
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
    "aurum_core.operator",
]


@pytest.mark.parametrize("forbidden_prefix", _FORBIDDEN_PREFIXES)
def test_no_file_imports_forbidden_module(forbidden_prefix: str) -> None:
    assert _offenders(forbidden_prefix=forbidden_prefix) == []


def test_forbidden_prefix_list_matches_the_contract() -> None:
    """A guard on the guard."""
    assert len(_FORBIDDEN_PREFIXES) == 34


# --- what it genuinely consumes ----------------------------------------------------


def test_imports_the_shipped_edge_module() -> None:
    """Positive proof of reuse: measurement really is the Milestone 16
    computation."""
    assert any(name.startswith("aurum_core.edge.") for name in _all_imports())


def test_imports_the_shipped_edge_lifecycle_registry() -> None:
    assert any(
        name.startswith("aurum_core.research.edge_lifecycle") for name in _all_imports()
    )


def test_imports_no_other_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.edge.",
        "aurum_core.edge_intelligence",
        "aurum_core.research.edge_lifecycle",
        "aurum_core.portfolio",
    )
    offenders = sorted(
        name
        for name in _all_imports()
        if name.startswith("aurum_core.")
        and name not in {"aurum_core", "aurum_core.edge", "aurum_core.research"}
        and not name.startswith(permitted)
    )
    assert offenders == []


# --- never writes, never executes, never presents ----------------------------------

_MUTATORS = [
    "register_edge",
    "retire_edge",
    "add_edge_evidence",
    "record_health_evaluation",
    "record_event",
    "insert_edge",
]


def _called_names() -> set[str]:
    names: set[str] = set()
    for path in _root().rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    names.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    names.add(node.func.attr)
    return names


@pytest.mark.parametrize("mutator", _MUTATORS)
def test_never_calls_an_upstream_mutator(mutator: str) -> None:
    """Decay detection "must never automatically retire or modify an
    edge" -- proved structurally, not by convention."""
    assert mutator not in _called_names(), mutator


@pytest.mark.parametrize("mutator", _MUTATORS)
def test_never_imports_an_upstream_mutator(mutator: str) -> None:
    assert not any(name.endswith(f".{mutator}") for name in _all_imports()), mutator


def test_never_opens_a_database_session() -> None:
    """Read-only: this module owns no schema and opens no session."""
    for module in ("aurum_core.edge.db", "aurum_core.research.db"):
        assert _offenders(forbidden_prefix=module) == []


def test_declares_no_sqlalchemy_models() -> None:
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    """No persistence beyond milestone requirements (`docs/73` §10)."""
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "edge_intelligence" in path.read_text()
    ]
    assert offenders == []


def test_imports_no_presentation_module() -> None:
    """It must never perform presentation (milestone Architecture)."""
    assert _offenders(forbidden_prefix="aurum_core.operator") == []


def test_all_modules_import_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.edge_intelligence is not None
    assert aurum_core.edge is not None
    assert aurum_core.research is not None
    assert aurum_core is not None
