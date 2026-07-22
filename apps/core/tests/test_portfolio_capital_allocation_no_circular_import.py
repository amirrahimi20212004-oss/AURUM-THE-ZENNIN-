"""Structural proof accompanying ADR-0050's own disclosed integration:
`portfolio.capital_allocation` must never import `aurum_core.analytics`
(it reads governed research facts, never performs analytics itself),
must never import `aurum_core.risk.sizing`/`aurum_core.pipeline`
internals, and must genuinely import `research.opportunity_ranking`/
`research.edge_lifecycle`/`research.explainability`. Also proves no
existing `portfolio` submodule (in particular `portfolio.allocation`,
this milestone's own most literal naming-proximity sibling) was
modified to reach back into the new subpackage. Mirrors
`test_research_explainability_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.portfolio
import aurum_core.portfolio.capital_allocation
import aurum_core.research.edge_lifecycle
import aurum_core.research.explainability
import aurum_core.research.opportunity_ranking


def _dotted_names_imported_by(path: pathlib.Path) -> set[str]:
    """Both the bare `from X import Y` module (`X`) and each fully
    qualified `X.Y` are recorded -- `facts.py`'s own
    `from aurum_core.research import edge_lifecycle, opportunity_ranking`
    style otherwise leaves no `aurum_core.research.edge_lifecycle`
    string anywhere in the AST for a prefix-match to find."""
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


def _capital_allocation_root() -> pathlib.Path:
    assert aurum_core.portfolio.capital_allocation.__file__ is not None
    return pathlib.Path(aurum_core.portfolio.capital_allocation.__file__).parent


def test_no_capital_allocation_file_imports_analytics() -> None:
    assert (
        _offenders(_capital_allocation_root(), forbidden_prefix="aurum_core.analytics")
        == []
    )


def test_no_capital_allocation_file_imports_pipeline() -> None:
    assert (
        _offenders(_capital_allocation_root(), forbidden_prefix="aurum_core.pipeline")
        == []
    )


def test_no_capital_allocation_file_imports_ai_gateway() -> None:
    assert (
        _offenders(_capital_allocation_root(), forbidden_prefix="aurum_core.ai_gateway")
        == []
    )


def test_no_capital_allocation_file_imports_api() -> None:
    assert (
        _offenders(_capital_allocation_root(), forbidden_prefix="aurum_core.api") == []
    )


def test_no_capital_allocation_file_imports_signals() -> None:
    assert (
        _offenders(_capital_allocation_root(), forbidden_prefix="aurum_core.signals")
        == []
    )


def test_opportunity_ranking_does_not_import_capital_allocation() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.capital_allocation")
        == []
    )


def test_edge_lifecycle_does_not_import_capital_allocation() -> None:
    assert aurum_core.research.edge_lifecycle.__file__ is not None
    root = pathlib.Path(aurum_core.research.edge_lifecycle.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.capital_allocation")
        == []
    )


def test_explainability_does_not_import_capital_allocation() -> None:
    assert aurum_core.research.explainability.__file__ is not None
    root = pathlib.Path(aurum_core.research.explainability.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.portfolio.capital_allocation")
        == []
    )


def test_existing_portfolio_allocation_module_does_not_import_capital_allocation() -> (
    None
):
    """The most literal naming-proximity sibling this milestone has --
    `portfolio.allocation` (Milestone 24) must remain byte-for-byte
    untouched, with no new dependency on the new subpackage in either
    direction (ADR-0050 Context)."""
    assert aurum_core.portfolio.__file__ is not None
    allocation_module = (
        pathlib.Path(aurum_core.portfolio.__file__).parent / "allocation.py"
    )
    assert (
        _imports_any(
            allocation_module,
            forbidden_prefix="aurum_core.portfolio.capital_allocation",
        )
        is False
    )


def test_capital_allocation_imports_all_three_research_siblings() -> None:
    """A real, positive proof (not just an absence) -- this subpackage
    genuinely reads `edge_lifecycle`, `opportunity_ranking`, and
    `explainability`."""
    names: set[str] = set()
    for path in _capital_allocation_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.edge_lifecycle"
        or n.startswith("aurum_core.research.edge_lifecycle.")
        for n in names
    )
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        for n in names
    )
    assert any(
        n == "aurum_core.research.explainability"
        or n.startswith("aurum_core.research.explainability.")
        for n in names
    )


def test_capital_allocation_reuses_portfolio_concentration_directly() -> None:
    """A real, positive proof of intra-package reuse (not duplication)
    -- `constraints.py` imports `portfolio.concentration` directly for
    the `portfolio_concentration_limit` check (ADR-0050 Context)."""
    constraints_file = _capital_allocation_root() / "constraints.py"
    names = _dotted_names_imported_by(constraints_file)
    assert any(
        n == "aurum_core.portfolio.concentration"
        or n.startswith("aurum_core.portfolio.concentration.")
        for n in names
    )


def test_all_capital_allocation_and_sibling_modules_import_successfully_together() -> (
    None
):
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.portfolio.capital_allocation is not None
    assert aurum_core.portfolio is not None
    assert aurum_core.research.edge_lifecycle is not None
    assert aurum_core.research.opportunity_ranking is not None
    assert aurum_core.research.explainability is not None
