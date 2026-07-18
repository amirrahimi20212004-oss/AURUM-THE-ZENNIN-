"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `strategy_evolution` -- it is a pure
leaf with zero named integration points this milestone (ADR-0036).
Mirrors `test_research_registry_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_strategy_evolution(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "strategy_evolution" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "strategy_evolution" in alias.name:
                    return True
    return False


def test_no_module_imports_strategy_evolution() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "strategy_evolution" not in path.parts and _imports_strategy_evolution(path)
    ]
    assert offenders == []
