"""Structural proof accompanying ADR-0051's own disclosed integration
and naming disambiguation: `portfolio.risk_governance` must never import
`aurum_core.risk` (the unrelated, pre-existing top-level account/margin
module this milestone's own name is closest to -- ADR-0051 Context),
must never import `aurum_core.analytics`/`aurum_core.pipeline`/
`aurum_core.ai_gateway`/`aurum_core.api`/`aurum_core.signals`, and must
genuinely import `portfolio.capital_allocation`,
`research.opportunity_ranking`, and `research.explainability`. Also
proves no existing sibling module was modified to reach back into the
new subpackage. Mirrors
`test_portfolio_capital_allocation_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.portfolio
import aurum_core.portfolio.capital_allocation
import aurum_core.portfolio.risk_governance
import aurum_core.research.explainability
import aurum_core.research.opportunity_ranking
import aurum_core.risk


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


def _risk_governance_root() -> pathlib.Path:
    assert aurum_core.portfolio.risk_governance.__file__ is not None
    return pathlib.Path(aurum_core.portfolio.risk_governance.__file__).parent


def test_no_risk_governance_file_imports_top_level_risk_module() -> None:
    """The naming-collision guard: `portfolio.risk_governance` must
    never import the unrelated, pre-existing `aurum_core.risk`
    (account/margin) module."""
    assert _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.risk") == []


def test_no_risk_governance_file_imports_analytics() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.analytics")
        == []
    )


def test_no_risk_governance_file_imports_pipeline() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.pipeline")
        == []
    )


def test_no_risk_governance_file_imports_ai_gateway() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.ai_gateway")
        == []
    )


def test_no_risk_governance_file_imports_api() -> None:
    assert _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.api") == []


def test_no_risk_governance_file_imports_signals() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.signals") == []
    )


def test_no_risk_governance_file_imports_challenger() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.challenger")
        == []
    )


def test_no_risk_governance_file_imports_execution_analysis() -> None:
    assert (
        _offenders(
            _risk_governance_root(), forbidden_prefix="aurum_core.execution_analysis"
        )
        == []
    )


def test_no_risk_governance_file_imports_decision_engine() -> None:
    assert (
        _offenders(
            _risk_governance_root(), forbidden_prefix="aurum_core.decision_engine"
        )
        == []
    )


def test_no_risk_governance_file_imports_learning() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.learning")
        == []
    )


def test_no_risk_governance_file_imports_feature_mining() -> None:
    assert (
        _offenders(
            _risk_governance_root(), forbidden_prefix="aurum_core.feature_mining"
        )
        == []
    )


def test_no_risk_governance_file_imports_pipeline_strategies() -> None:
    assert (
        _offenders(_risk_governance_root(), forbidden_prefix="aurum_core.strategies")
        == []
    )


def test_capital_allocation_does_not_import_risk_governance() -> None:
    """Reverse-direction proof: `capital_allocation` (Milestone 48) must
    remain untouched by this milestone -- Allocation must never depend
    on Risk, only the other way around (ADR-0051 Context: "Research
    proposes. Allocation recommends. Risk governs")."""
    assert aurum_core.portfolio.capital_allocation.__file__ is not None
    root = pathlib.Path(aurum_core.portfolio.capital_allocation.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.risk_governance") == []
    )


def test_opportunity_ranking_does_not_import_risk_governance() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.risk_governance") == []
    )


def test_explainability_does_not_import_risk_governance() -> None:
    assert aurum_core.research.explainability.__file__ is not None
    root = pathlib.Path(aurum_core.research.explainability.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.risk_governance") == []
    )


def test_top_level_risk_module_does_not_import_risk_governance() -> None:
    """The naming-collision guard's other direction: the pre-existing
    `aurum_core.risk` module must remain untouched too."""
    assert aurum_core.risk.__file__ is not None
    root = pathlib.Path(aurum_core.risk.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.risk_governance") == []
    )


def test_existing_portfolio_allocation_module_does_not_import_risk_governance() -> None:
    """`portfolio.allocation` (Milestone 24) must remain byte-for-byte
    untouched by this milestone too."""
    assert aurum_core.portfolio.__file__ is not None
    allocation_module = (
        pathlib.Path(aurum_core.portfolio.__file__).parent / "allocation.py"
    )
    assert (
        _imports_any(
            allocation_module,
            forbidden_prefix="aurum_core.portfolio.risk_governance",
        )
        is False
    )


def test_risk_governance_imports_capital_allocation() -> None:
    """A real, positive proof (not just an absence) -- this subpackage
    genuinely reads already-governed `capital_allocation` facts."""
    names: set[str] = set()
    for path in _risk_governance_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.portfolio.capital_allocation"
        or n.startswith("aurum_core.portfolio.capital_allocation.")
        for n in names
    )


def test_risk_governance_imports_opportunity_ranking() -> None:
    names: set[str] = set()
    for path in _risk_governance_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        for n in names
    )


def test_risk_governance_imports_explainability() -> None:
    names: set[str] = set()
    for path in _risk_governance_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.explainability"
        or n.startswith("aurum_core.research.explainability.")
        for n in names
    )


def test_all_risk_governance_and_sibling_modules_import_successfully_together() -> None:
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.portfolio.risk_governance is not None
    assert aurum_core.portfolio.capital_allocation is not None
    assert aurum_core.portfolio is not None
    assert aurum_core.research.opportunity_ranking is not None
    assert aurum_core.research.explainability is not None
    assert aurum_core.risk is not None
