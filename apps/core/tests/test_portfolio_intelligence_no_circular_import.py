"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `portfolio_intelligence` -- it is a
pure leaf with zero named integration points this milestone (ADR-0039).
Mirrors `test_research_orchestrator_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_portfolio_intelligence(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "portfolio_intelligence" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "portfolio_intelligence" in alias.name:
                    return True
    return False


def test_no_module_imports_portfolio_intelligence() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "portfolio_intelligence" not in path.parts
        and _imports_portfolio_intelligence(path)
    ]
    assert offenders == []
