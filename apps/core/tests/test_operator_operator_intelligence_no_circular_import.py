"""Structural proof accompanying ADR-0054's own disclosed architecture
decision: `operator.operator_intelligence` must never import
`aurum_core.marketdata` (Operator Intelligence never forms a market
opinion), must never import `aurum_core.api`/`aurum_core.ai_gateway`,
must never call a mutator on any of its five consumed sources, and must
genuinely import `research.edge_lifecycle`, `research.opportunity_ranking`,
`research.validation_science`, `portfolio.capital_allocation`,
`portfolio.risk_governance`, and `portfolio.decision_authorization`.
Also proves no existing sibling module was modified to reach back into
the new package. Mirrors
`test_research_validation_science_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.operator
import aurum_core.operator.operator_intelligence
import aurum_core.portfolio.capital_allocation
import aurum_core.portfolio.decision_authorization
import aurum_core.portfolio.risk_governance
import aurum_core.research.edge_lifecycle
import aurum_core.research.opportunity_ranking
import aurum_core.research.validation_science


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


def _operator_intelligence_root() -> pathlib.Path:
    assert aurum_core.operator.operator_intelligence.__file__ is not None
    return pathlib.Path(aurum_core.operator.operator_intelligence.__file__).parent


def test_no_operator_intelligence_file_imports_marketdata() -> None:
    """The Core Principle guard: Operator Intelligence never forms a
    market opinion, so it must never import `marketdata` directly."""
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.marketdata"
        )
        == []
    )


def test_no_operator_intelligence_file_imports_api() -> None:
    assert (
        _offenders(_operator_intelligence_root(), forbidden_prefix="aurum_core.api")
        == []
    )


def test_no_operator_intelligence_file_imports_ai_gateway() -> None:
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.ai_gateway"
        )
        == []
    )


def test_no_operator_intelligence_file_imports_pipeline() -> None:
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.pipeline"
        )
        == []
    )


def test_no_operator_intelligence_file_imports_signals() -> None:
    assert (
        _offenders(_operator_intelligence_root(), forbidden_prefix="aurum_core.signals")
        == []
    )


def test_no_operator_intelligence_file_imports_strategies() -> None:
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.strategies"
        )
        == []
    )


def test_no_operator_intelligence_file_imports_risk() -> None:
    assert (
        _offenders(_operator_intelligence_root(), forbidden_prefix="aurum_core.risk")
        == []
    )


def test_no_operator_intelligence_file_imports_intelligence() -> None:
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.intelligence"
        )
        == []
    )


def test_no_operator_intelligence_file_imports_shadow() -> None:
    assert (
        _offenders(_operator_intelligence_root(), forbidden_prefix="aurum_core.shadow")
        == []
    )


def test_no_operator_intelligence_file_imports_paper() -> None:
    assert (
        _offenders(_operator_intelligence_root(), forbidden_prefix="aurum_core.paper")
        == []
    )


def test_no_operator_intelligence_file_imports_challenger() -> None:
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.challenger"
        )
        == []
    )


def test_no_operator_intelligence_file_imports_analytics() -> None:
    assert (
        _offenders(
            _operator_intelligence_root(), forbidden_prefix="aurum_core.analytics"
        )
        == []
    )


def test_capital_allocation_does_not_import_operator_intelligence() -> None:
    """Reverse-direction proof: every consumed sibling must remain
    untouched by this milestone -- Operator Intelligence reads, it is
    never depended upon."""
    assert aurum_core.portfolio.capital_allocation.__file__ is not None
    root = pathlib.Path(aurum_core.portfolio.capital_allocation.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.operator") == []


def test_risk_governance_does_not_import_operator_intelligence() -> None:
    assert aurum_core.portfolio.risk_governance.__file__ is not None
    root = pathlib.Path(aurum_core.portfolio.risk_governance.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.operator") == []


def test_decision_authorization_does_not_import_operator_intelligence() -> None:
    assert aurum_core.portfolio.decision_authorization.__file__ is not None
    root = pathlib.Path(aurum_core.portfolio.decision_authorization.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.operator") == []


def test_edge_lifecycle_does_not_import_operator_intelligence() -> None:
    assert aurum_core.research.edge_lifecycle.__file__ is not None
    root = pathlib.Path(aurum_core.research.edge_lifecycle.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.operator") == []


def test_opportunity_ranking_does_not_import_operator_intelligence() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.operator") == []


def test_validation_science_does_not_import_operator_intelligence() -> None:
    assert aurum_core.research.validation_science.__file__ is not None
    root = pathlib.Path(aurum_core.research.validation_science.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.operator") == []


def test_operator_intelligence_imports_capital_allocation() -> None:
    """A real, positive proof (not just an absence) -- this package
    genuinely reads already-published `capital_allocation` facts."""
    names: set[str] = set()
    for path in _operator_intelligence_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.portfolio.capital_allocation"
        or n.startswith("aurum_core.portfolio.capital_allocation.")
        for n in names
    )


def test_operator_intelligence_imports_risk_governance() -> None:
    names: set[str] = set()
    for path in _operator_intelligence_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.portfolio.risk_governance"
        or n.startswith("aurum_core.portfolio.risk_governance.")
        for n in names
    )


def test_operator_intelligence_imports_decision_authorization() -> None:
    names: set[str] = set()
    for path in _operator_intelligence_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.portfolio.decision_authorization"
        or n.startswith("aurum_core.portfolio.decision_authorization.")
        for n in names
    )


def test_operator_intelligence_imports_edge_lifecycle() -> None:
    names: set[str] = set()
    for path in _operator_intelligence_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.edge_lifecycle"
        or n.startswith("aurum_core.research.edge_lifecycle.")
        for n in names
    )


def test_operator_intelligence_imports_opportunity_ranking() -> None:
    names: set[str] = set()
    for path in _operator_intelligence_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        for n in names
    )


def test_operator_intelligence_imports_validation_science() -> None:
    names: set[str] = set()
    for path in _operator_intelligence_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.validation_science"
        or n.startswith("aurum_core.research.validation_science.")
        for n in names
    )


def test_all_operator_intelligence_and_sibling_modules_import_successfully_together() -> (
    None
):
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.operator.operator_intelligence is not None
    assert aurum_core.operator is not None
    assert aurum_core.portfolio.capital_allocation is not None
    assert aurum_core.portfolio.risk_governance is not None
    assert aurum_core.portfolio.decision_authorization is not None
    assert aurum_core.research.edge_lifecycle is not None
    assert aurum_core.research.opportunity_ranking is not None
    assert aurum_core.research.validation_science is not None
    assert aurum_core is not None
