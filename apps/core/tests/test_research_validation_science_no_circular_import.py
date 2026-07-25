"""Structural proof accompanying ADR-0053's own disclosed naming
disambiguation: `research.validation_science` must never import the
unrelated, pre-existing top-level `aurum_core.validation_evidence_engine`
bounded context, must never import `aurum_core.api`/`aurum_core
.ai_gateway`/`aurum_core.marketdata` (directly), and must genuinely
import `research.edge_lifecycle`, `research.opportunity_ranking`,
`research.metrics`, `research.walkforward`, `research.robustness`, and
`research.validation` (the reused `bonferroni_adjusted_confidence_level`
function). Also proves no existing sibling module was modified to reach
back into the new subpackage. Mirrors
`test_portfolio_decision_authorization_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.research
import aurum_core.research.edge_lifecycle
import aurum_core.research.opportunity_ranking
import aurum_core.research.validation
import aurum_core.research.validation_science
import aurum_core.validation_evidence_engine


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


def _validation_science_root() -> pathlib.Path:
    assert aurum_core.research.validation_science.__file__ is not None
    return pathlib.Path(aurum_core.research.validation_science.__file__).parent


def test_no_validation_science_file_imports_validation_evidence_engine() -> None:
    """The naming-collision guard: `research.validation_science` must
    never import the unrelated, pre-existing `aurum_core
    .validation_evidence_engine` module."""
    assert (
        _offenders(
            _validation_science_root(),
            forbidden_prefix="aurum_core.validation_evidence_engine",
        )
        == []
    )


def test_no_validation_science_file_imports_api() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.api") == []
    )


def test_no_validation_science_file_imports_ai_gateway() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.ai_gateway")
        == []
    )


def test_no_validation_science_file_imports_marketdata() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.marketdata")
        == []
    )


def test_no_validation_science_file_imports_pipeline() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.pipeline")
        == []
    )


def test_no_validation_science_file_imports_signals() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.signals")
        == []
    )


def test_no_validation_science_file_imports_strategies() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.strategies")
        == []
    )


def test_no_validation_science_file_imports_risk() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.risk") == []
    )


def test_no_validation_science_file_imports_portfolio() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.portfolio")
        == []
    )


def test_no_validation_science_file_imports_shadow() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.shadow")
        == []
    )


def test_no_validation_science_file_imports_paper() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.paper")
        == []
    )


def test_no_validation_science_file_imports_challenger() -> None:
    assert (
        _offenders(_validation_science_root(), forbidden_prefix="aurum_core.challenger")
        == []
    )


def test_edge_lifecycle_does_not_import_validation_science() -> None:
    """Reverse-direction proof: `edge_lifecycle` (Milestone 44) must
    remain untouched by this milestone -- validation reads governed
    facts, it is never depended upon by them."""
    assert aurum_core.research.edge_lifecycle.__file__ is not None
    root = pathlib.Path(aurum_core.research.edge_lifecycle.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.research.validation_science")
        == []
    )


def test_opportunity_ranking_does_not_import_validation_science() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.research.validation_science")
        == []
    )


def test_flat_research_validation_module_does_not_import_validation_science() -> None:
    """The naming-collision guard's other direction: the pre-existing
    flat `research.validation` module must remain untouched too."""
    assert aurum_core.research.validation.__file__ is not None
    module_path = pathlib.Path(aurum_core.research.validation.__file__)
    assert (
        _imports_any(
            module_path, forbidden_prefix="aurum_core.research.validation_science"
        )
        is False
    )


def test_top_level_validation_evidence_engine_does_not_import_validation_science() -> (
    None
):
    assert aurum_core.validation_evidence_engine.__file__ is not None
    root = pathlib.Path(aurum_core.validation_evidence_engine.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.research.validation_science")
        == []
    )


def test_research_init_module_does_not_import_validation_science() -> None:
    """`research/__init__.py` re-exports flat modules directly but does
    not re-export subpackage symbols (module docstring precedent already
    established by `edge_lifecycle`/`opportunity_ranking`/
    `autonomous_orchestrator`/`explainability`) -- confirmed untouched."""
    assert aurum_core.research.__file__ is not None
    init_path = pathlib.Path(aurum_core.research.__file__)
    assert (
        _imports_any(
            init_path, forbidden_prefix="aurum_core.research.validation_science"
        )
        is False
    )


def test_validation_science_imports_edge_lifecycle() -> None:
    """A real, positive proof (not just an absence) -- this subpackage
    genuinely reads `edge_lifecycle` facts for `target_type == "edge"`."""
    names: set[str] = set()
    for path in _validation_science_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.edge_lifecycle"
        or n.startswith("aurum_core.research.edge_lifecycle.")
        for n in names
    )


def test_validation_science_imports_opportunity_ranking() -> None:
    names: set[str] = set()
    for path in _validation_science_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        for n in names
    )


def test_validation_science_imports_flat_metrics_module() -> None:
    names: set[str] = set()
    for path in _validation_science_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.metrics"
        or n.startswith("aurum_core.research.metrics.")
        for n in names
    )


def test_validation_science_imports_flat_walkforward_module() -> None:
    names: set[str] = set()
    for path in _validation_science_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.walkforward"
        or n.startswith("aurum_core.research.walkforward.")
        for n in names
    )


def test_validation_science_imports_flat_robustness_module() -> None:
    names: set[str] = set()
    for path in _validation_science_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.robustness"
        or n.startswith("aurum_core.research.robustness.")
        for n in names
    )


def test_validation_science_imports_flat_validation_module() -> None:
    """The reused `bonferroni_adjusted_confidence_level` function
    (`bias.py`)."""
    names: set[str] = set()
    for path in _validation_science_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.validation"
        or n.startswith("aurum_core.research.validation.")
        for n in names
    )


def test_all_validation_science_and_sibling_modules_import_successfully_together() -> (
    None
):
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.research.validation_science is not None
    assert aurum_core.research.edge_lifecycle is not None
    assert aurum_core.research.opportunity_ranking is not None
    assert aurum_core.research.validation is not None
    assert aurum_core.research is not None
    assert aurum_core.validation_evidence_engine is not None
    assert aurum_core is not None
