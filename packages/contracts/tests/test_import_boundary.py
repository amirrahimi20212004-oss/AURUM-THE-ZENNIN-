"""Verifies `aurum_contracts` has no application dependency.

This ticket's binding requirement: the canonical contracts package must
not depend on FastAPI, must not import application modules (`aurum_core`
or any of its submodules), and its runtime code must be stdlib-only
(the `jsonschema` dependency is dev/test-only, for the parity test — not
imported by `aurum_contracts` itself). Approximated here with direct AST
inspection, the same technique used for `aurum_core.common` in Sprint 1
Ticket 2, since import-linter isn't wired into CI yet.
"""

import ast
import sys
from pathlib import Path

import aurum_contracts

_ALLOWED_TOP_LEVEL = frozenset(sys.stdlib_module_names) | {
    "aurum_contracts",
    "__future__",
}
_FORBIDDEN_TOP_LEVEL = frozenset({"aurum_core", "fastapi", "starlette", "pydantic"})


def _imported_top_level_names(source_path: Path) -> set[str]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.add(node.module.split(".")[0])
    return names


def test_aurum_contracts_runtime_code_is_stdlib_only() -> None:
    package_dir = Path(aurum_contracts.__file__ or "").parent
    violations: dict[str, set[str]] = {}
    for py_file in package_dir.glob("*.py"):
        disallowed = _imported_top_level_names(py_file) - _ALLOWED_TOP_LEVEL
        if disallowed:
            violations[py_file.name] = disallowed
    assert not violations, f"aurum_contracts must be stdlib-only: {violations}"


def test_aurum_contracts_never_imports_application_or_web_modules() -> None:
    package_dir = Path(aurum_contracts.__file__ or "").parent
    violations: dict[str, set[str]] = {}
    for py_file in package_dir.glob("*.py"):
        found = _imported_top_level_names(py_file) & _FORBIDDEN_TOP_LEVEL
        if found:
            violations[py_file.name] = found
    assert not violations, f"aurum_contracts must not import: {violations}"
