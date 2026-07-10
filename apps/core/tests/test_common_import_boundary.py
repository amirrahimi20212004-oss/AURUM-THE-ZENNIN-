"""Verifies `common` stays stdlib-only, per docs/03 §4 (T-IMPORT spirit).

import-linter itself isn't wired into CI yet (a later ticket); this test
approximates that enforcement now via direct AST inspection so the rule
has some executable teeth from the moment `common` gains its first
non-stdlib-risking modules, rather than relying purely on code review.
"""

import ast
import sys
from pathlib import Path

import aurum_core.common as common_pkg

_ALLOWED_TOP_LEVEL = frozenset(sys.stdlib_module_names) | {"aurum_core", "__future__"}


def _imported_top_level_names(source_path: Path) -> set[str]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.add(node.module.split(".")[0])
    return names


def test_common_module_is_stdlib_only() -> None:
    common_dir = Path(common_pkg.__file__ or "").parent
    violations: dict[str, set[str]] = {}
    for py_file in common_dir.glob("*.py"):
        disallowed = _imported_top_level_names(py_file) - _ALLOWED_TOP_LEVEL
        if disallowed:
            violations[py_file.name] = disallowed
    assert not violations, f"common/ must be stdlib-only (docs/03 §4): {violations}"
