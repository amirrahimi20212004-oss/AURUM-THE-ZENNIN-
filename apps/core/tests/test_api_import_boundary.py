"""Adversarial proof for Milestone 15 Part B: the general
`"aurum_core.*.models"` wildcard forbidden-contract (`apps/core/pyproject.toml`)
genuinely catches an illegal `api -> <any module>.models` import, for any
schema-owning module — not just the three the contract enumerated before
this milestone.

Drives the real `lint-imports` CLI (the exact binary `make check`'s
`import-lint` target invokes) against a small, synthetic `aurum_core`
package built fresh in a temp directory for each test — proving the
actual enforcement mechanism, not a reimplementation of import-linter's
own logic, without touching or slowing down the real ~26k-line source
tree.
"""

import subprocess
import sys
from pathlib import Path

import pytest

_CONTRACT_TOML = """
[tool.importlinter]
root_packages = ["aurum_core"]

[[tool.importlinter.contracts]]
name = "api may not import any schema-owning module's .models directly (public interfaces only)"
type = "forbidden"
source_modules = ["aurum_core.api"]
forbidden_modules = ["aurum_core.*.models"]
"""


def _lint_imports_binary() -> Path:
    """The exact console-script `make check`'s `import-lint` target
    invokes (`.venv/bin/lint-imports`) — resolved relative to the
    running interpreter rather than hardcoded, so this works under any
    venv layout."""
    return Path(sys.executable).parent / "lint-imports"


def _run_lint_imports(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(_lint_imports_binary()), "--config", str(root / "pyproject.toml")],
        cwd=root,
        env={"PYTHONPATH": str(root)},
        capture_output=True,
        text=True,
        timeout=30,
    )


def _write_package(
    root: Path, *, api_init_body: str, extra_modules: dict[str, str]
) -> None:
    (root / "aurum_core").mkdir(parents=True, exist_ok=True)
    (root / "aurum_core" / "__init__.py").write_text("")
    (root / "aurum_core" / "api").mkdir(exist_ok=True)
    (root / "aurum_core" / "api" / "__init__.py").write_text(api_init_body)
    for dotted_path, body in extra_modules.items():
        module_path = root / "aurum_core" / Path(*dotted_path.split("."))
        module_path.parent.mkdir(parents=True, exist_ok=True)
        module_path.with_suffix(".py").write_text(body)
        # Ensure every intermediate package directory has an __init__.py.
        package_dir = module_path.parent
        while package_dir != root / "aurum_core":
            init_file = package_dir / "__init__.py"
            if not init_file.exists():
                init_file.write_text("")
            package_dir = package_dir.parent
    (root / "pyproject.toml").write_text(_CONTRACT_TOML)


@pytest.mark.parametrize(
    "schema_owning_module",
    [
        "risk",
        "shadow",
        "paper",
        "challenger",
        "marketdata",
        "a_future_module_not_yet_invented",
    ],
)
def test_api_importing_any_schema_owning_modules_dot_models_is_caught(
    tmp_path: Path, schema_owning_module: str
) -> None:
    """The whole point of the wildcard rule (Milestone 15 Part B): this
    must be caught for *every* schema-owning module, including one that
    does not exist yet in the real codebase — proving the rule is
    general, not an enumeration that happens to list today's modules."""
    _write_package(
        tmp_path,
        api_init_body=f"from aurum_core.{schema_owning_module}.models import Something\n",
        extra_modules={
            f"{schema_owning_module}.models": "class Something:\n    pass\n"
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert f"aurum_core.{schema_owning_module}.models" in result.stdout


def test_api_importing_a_modules_public_interface_is_not_caught(tmp_path: Path) -> None:
    """The rule must not be so broad that it blocks the legitimate path:
    consuming a module's declared public interface, which — mirroring the
    real codebase's own pattern (confirmed: no `aurum_core/*/__init__.py`
    re-exports anything from its sibling `.models` module) — is a plain
    business-object/dataclass defined outside `.models` entirely, never a
    re-export proxying through it. (A public `__init__.py` that itself
    imports from `.models` would — correctly — still be flagged, since
    forbidden contracts check the whole transitive import graph, not just
    `api`'s direct import target; that stricter behaviour is exactly what
    stops ORM leakage from reaching `api` via a re-export shortcut.)"""
    _write_package(
        tmp_path,
        api_init_body="from aurum_core.risk import Something\n",
        extra_modules={
            "risk.__init__": "from aurum_core.risk.decisions import Something\n",
            "risk.decisions": "class Something:\n    pass\n",
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0
    assert "0 broken" in result.stdout.lower() or "KEPT" in result.stdout


def test_api_importing_an_unrelated_non_models_module_is_not_caught(
    tmp_path: Path,
) -> None:
    """A sibling module named anything other than `models` (e.g. a
    module literally named `modelsx`) must not be swept up by the
    wildcard — proves the expression matches the `.models` segment
    exactly, not merely a prefix."""
    _write_package(
        tmp_path,
        api_init_body="from aurum_core.risk.modelsx import Something\n",
        extra_modules={"risk.modelsx": "class Something:\n    pass\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0
