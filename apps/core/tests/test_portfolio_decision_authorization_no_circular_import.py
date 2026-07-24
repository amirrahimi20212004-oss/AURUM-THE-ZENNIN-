"""Structural proof accompanying ADR-0052's own disclosed integration
and naming disambiguation: `portfolio.decision_authorization` must
never import `aurum_core.decision_engine` (the unrelated, pre-existing
top-level bounded context this milestone's own instruction-given name
is closest to -- ADR-0052 Context), must never import
`aurum_core.analytics`/`aurum_core.pipeline`/`aurum_core.ai_gateway`/
`aurum_core.api`/`aurum_core.signals`/`aurum_core.risk`, and must
genuinely import `portfolio.capital_allocation`, `portfolio
.risk_governance`, and `research.opportunity_ranking`. Also proves no
existing sibling module was modified to reach back into the new
subpackage. Mirrors
`test_portfolio_risk_governance_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.decision_engine
import aurum_core.portfolio
import aurum_core.portfolio.capital_allocation
import aurum_core.portfolio.decision_authorization
import aurum_core.portfolio.risk_governance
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


def _decision_authorization_root() -> pathlib.Path:
    assert aurum_core.portfolio.decision_authorization.__file__ is not None
    return pathlib.Path(aurum_core.portfolio.decision_authorization.__file__).parent


def test_no_decision_authorization_file_imports_top_level_decision_engine() -> None:
    """The naming-collision guard: `portfolio.decision_authorization`
    must never import the unrelated, pre-existing `aurum_core
    .decision_engine` module."""
    assert (
        _offenders(
            _decision_authorization_root(),
            forbidden_prefix="aurum_core.decision_engine",
        )
        == []
    )


def test_no_decision_authorization_file_imports_top_level_risk_module() -> None:
    assert (
        _offenders(_decision_authorization_root(), forbidden_prefix="aurum_core.risk")
        == []
    )


def test_no_decision_authorization_file_imports_analytics() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.analytics"
        )
        == []
    )


def test_no_decision_authorization_file_imports_pipeline() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.pipeline"
        )
        == []
    )


def test_no_decision_authorization_file_imports_ai_gateway() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.ai_gateway"
        )
        == []
    )


def test_no_decision_authorization_file_imports_api() -> None:
    assert (
        _offenders(_decision_authorization_root(), forbidden_prefix="aurum_core.api")
        == []
    )


def test_no_decision_authorization_file_imports_signals() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.signals"
        )
        == []
    )


def test_no_decision_authorization_file_imports_learning() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.learning"
        )
        == []
    )


def test_no_decision_authorization_file_imports_feature_mining() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.feature_mining"
        )
        == []
    )


def test_no_decision_authorization_file_imports_discovery() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.discovery"
        )
        == []
    )


def test_no_decision_authorization_file_imports_strategies() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.strategies"
        )
        == []
    )


def test_no_decision_authorization_file_imports_marketdata() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.marketdata"
        )
        == []
    )


def test_no_decision_authorization_file_imports_shadow() -> None:
    assert (
        _offenders(_decision_authorization_root(), forbidden_prefix="aurum_core.shadow")
        == []
    )


def test_no_decision_authorization_file_imports_challenger() -> None:
    assert (
        _offenders(
            _decision_authorization_root(), forbidden_prefix="aurum_core.challenger"
        )
        == []
    )


def test_no_decision_authorization_file_imports_execution_analysis() -> None:
    assert (
        _offenders(
            _decision_authorization_root(),
            forbidden_prefix="aurum_core.execution_analysis",
        )
        == []
    )


def test_capital_allocation_does_not_import_decision_authorization() -> None:
    """Reverse-direction proof: `capital_allocation` (Milestone 48) and
    `risk_governance` (Milestone 49) must remain untouched by this
    milestone -- Allocation and Risk must never depend on Decision, only
    the other way around (ADR-0052 Context: "Research proposes.
    Allocation recommends. Risk governs. Decision authorizes")."""
    assert aurum_core.portfolio.capital_allocation.__file__ is not None
    root = pathlib.Path(aurum_core.portfolio.capital_allocation.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.decision_authorization")
        == []
    )


def test_risk_governance_does_not_import_decision_authorization() -> None:
    assert aurum_core.portfolio.risk_governance.__file__ is not None
    root = pathlib.Path(aurum_core.portfolio.risk_governance.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.decision_authorization")
        == []
    )


def test_opportunity_ranking_does_not_import_decision_authorization() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.decision_authorization")
        == []
    )


def test_top_level_decision_engine_does_not_import_decision_authorization() -> None:
    """The naming-collision guard's other direction: the pre-existing
    `aurum_core.decision_engine` module must remain untouched too."""
    assert aurum_core.decision_engine.__file__ is not None
    root = pathlib.Path(aurum_core.decision_engine.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.decision_authorization")
        == []
    )


def test_top_level_risk_module_does_not_import_decision_authorization() -> None:
    assert aurum_core.risk.__file__ is not None
    root = pathlib.Path(aurum_core.risk.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.decision_authorization")
        == []
    )


def test_existing_portfolio_allocation_module_does_not_import_decision_authorization() -> (
    None
):
    """`portfolio.allocation` (Milestone 24) must remain byte-for-byte
    untouched by this milestone too."""
    assert aurum_core.portfolio.__file__ is not None
    allocation_module = (
        pathlib.Path(aurum_core.portfolio.__file__).parent / "allocation.py"
    )
    assert (
        _imports_any(
            allocation_module,
            forbidden_prefix="aurum_core.portfolio.decision_authorization",
        )
        is False
    )


def test_decision_authorization_imports_capital_allocation() -> None:
    """A real, positive proof (not just an absence) -- this subpackage
    genuinely reads already-governed `capital_allocation` facts."""
    names: set[str] = set()
    for path in _decision_authorization_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.portfolio.capital_allocation"
        or n.startswith("aurum_core.portfolio.capital_allocation.")
        for n in names
    )


def test_decision_authorization_imports_risk_governance() -> None:
    names: set[str] = set()
    for path in _decision_authorization_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.portfolio.risk_governance"
        or n.startswith("aurum_core.portfolio.risk_governance.")
        for n in names
    )


def test_decision_authorization_imports_opportunity_ranking() -> None:
    names: set[str] = set()
    for path in _decision_authorization_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        for n in names
    )


def test_all_decision_authorization_and_sibling_modules_import_successfully_together() -> (
    None
):
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.portfolio.decision_authorization is not None
    assert aurum_core.portfolio.capital_allocation is not None
    assert aurum_core.portfolio.risk_governance is not None
    assert aurum_core.portfolio is not None
    assert aurum_core.research.opportunity_ranking is not None
    assert aurum_core.decision_engine is not None
    assert aurum_core.risk is not None
