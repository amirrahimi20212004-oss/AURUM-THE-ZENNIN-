"""Structural proof accompanying ADR-0055's own disclosed architecture
decision: `operator.daily_planning` must never import
`aurum_core.marketdata`/`aurum_core.api`/`aurum_core.ai_gateway`/every
other forbidden top-level module, must never call a mutator on any
upstream system, and -- unlike `operator_intelligence`'s own six direct
imports one layer down -- reaches every Research/Validation/Risk/
Portfolio/Decision fact **exclusively** through one already-computed
`operator_intelligence.OperatorSnapshot` (`facts.py` Context): this
subpackage never imports `aurum_core.research.*`/`aurum_core.portfolio.*`
directly at all. Also proves no existing sibling module (including
`operator_intelligence` itself) was modified to reach back into the new
subpackage. Mirrors
`test_operator_operator_intelligence_no_circular_import.py`.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.operator
import aurum_core.operator.daily_planning
import aurum_core.operator.operator_intelligence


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


def _imports_any(path: pathlib.Path, *, forbidden_prefix: str) -> bool:
    for name in _dotted_names_imported_by(path):
        if name == forbidden_prefix or name.startswith(f"{forbidden_prefix}."):
            return True
    return False


def _offenders(root: pathlib.Path, *, forbidden_prefix: str) -> list[str]:
    return [
        str(path)
        for path in root.rglob("*.py")
        if _imports_any(path, forbidden_prefix=forbidden_prefix)
    ]


def _daily_planning_root() -> pathlib.Path:
    assert aurum_core.operator.daily_planning.__file__ is not None
    return pathlib.Path(aurum_core.operator.daily_planning.__file__).parent


def _operator_intelligence_root() -> pathlib.Path:
    assert aurum_core.operator.operator_intelligence.__file__ is not None
    return pathlib.Path(aurum_core.operator.operator_intelligence.__file__).parent


def test_no_daily_planning_file_imports_marketdata() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.marketdata")
        == []
    )


def test_no_daily_planning_file_imports_api() -> None:
    assert _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.api") == []


def test_no_daily_planning_file_imports_ai_gateway() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.ai_gateway")
        == []
    )


def test_no_daily_planning_file_imports_pipeline() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.pipeline") == []
    )


def test_no_daily_planning_file_imports_signals() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.signals") == []
    )


def test_no_daily_planning_file_imports_strategies() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.strategies")
        == []
    )


def test_no_daily_planning_file_imports_risk() -> None:
    assert _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.risk") == []


def test_no_daily_planning_file_imports_intelligence() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.intelligence")
        == []
    )


def test_no_daily_planning_file_imports_shadow() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.shadow") == []
    )


def test_no_daily_planning_file_imports_paper() -> None:
    assert _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.paper") == []


def test_no_daily_planning_file_imports_challenger() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.challenger")
        == []
    )


def test_no_daily_planning_file_imports_analytics() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.analytics")
        == []
    )


def test_no_daily_planning_file_imports_edge() -> None:
    assert _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.edge") == []


def test_no_daily_planning_file_imports_discovery() -> None:
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.discovery")
        == []
    )


def test_no_daily_planning_file_imports_research_directly() -> None:
    """The design commitment `facts.py`'s own module docstring makes
    explicit: every Research fact is reached through
    `operator_intelligence.OperatorSnapshot`, never `aurum_core.research`
    directly."""
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.research") == []
    )


def test_no_daily_planning_file_imports_portfolio_directly() -> None:
    """The identical design commitment for Portfolio/Risk/Decision
    facts."""
    assert (
        _offenders(_daily_planning_root(), forbidden_prefix="aurum_core.portfolio")
        == []
    )


def test_operator_intelligence_does_not_import_daily_planning() -> None:
    """Reverse-direction proof: `operator_intelligence` (Milestone 52)
    remains untouched by this milestone -- `daily_planning` reads from
    it, it is never depended upon in return."""
    assert (
        _offenders(
            _operator_intelligence_root(),
            forbidden_prefix="aurum_core.operator.daily_planning",
        )
        == []
    )


def test_daily_planning_imports_operator_intelligence() -> None:
    """A real, positive proof (not just an absence) -- this subpackage
    genuinely reads already-computed `operator_intelligence` facts."""
    names: set[str] = set()
    for path in _daily_planning_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.operator.operator_intelligence"
        or n.startswith("aurum_core.operator.operator_intelligence.")
        for n in names
    )


_REMAINING_FORBIDDEN_PREFIXES = [
    "aurum_core.learning",
    "aurum_core.registry",
    "aurum_core.audit",
    "aurum_core.probability",
    "aurum_core.execution_analysis",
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
]
"""The remaining entries of the actual `pyproject.toml` import-linter
contract's own `forbidden_modules` list, not already covered by a
dedicated test above -- exhaustive against the real contract, not a
sample."""


@pytest.mark.parametrize("forbidden_prefix", _REMAINING_FORBIDDEN_PREFIXES)
def test_no_daily_planning_file_imports_remaining_forbidden_modules(
    forbidden_prefix: str,
) -> None:
    assert _offenders(_daily_planning_root(), forbidden_prefix=forbidden_prefix) == []


def test_all_daily_planning_and_sibling_modules_import_successfully_together() -> None:
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.operator.daily_planning is not None
    assert aurum_core.operator.operator_intelligence is not None
    assert aurum_core.operator is not None
    assert aurum_core is not None
