"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `behavioural_finance` -- it is a pure
leaf with zero named integration points this milestone (ADR-0033).
Mirrors `test_monte_carlo_scenario_engine_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_behavioural_finance(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "behavioural_finance" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "behavioural_finance" in alias.name:
                    return True
    return False


def test_no_module_imports_behavioural_finance() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "behavioural_finance" not in path.parts
        and _imports_behavioural_finance(path)
    ]
    assert offenders == []
