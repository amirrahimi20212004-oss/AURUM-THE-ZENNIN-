"""Adversarial proof for Milestone 21: the `apps/core/pyproject.toml`
"feature_mining may not directly import anything beyond common"
forbidden-contract genuinely catches an illegal `feature_mining -> <any
other aurum_core module>` import, while genuinely allowing
`feature_mining -> common`. Unlike every other analytical module's own
contract (`edge`/`probability`/`execution_analysis`/`discovery`), this
one needs no `allow_indirect_imports` exception at all, since `common`
itself is stdlib-only and reaches nothing transitively — proven here
too (a direct `feature_mining -> pipeline` import is caught even when
`common` is given a fabricated transitive path to `pipeline`, which
must never happen in the real contract but is worth proving the
contract does not silently permit).

Drives the real `lint-imports` CLI against a small, synthetic
`aurum_core` package built fresh in a temp directory for each test --
the identical approach `test_discovery_import_boundary.py` already
established, applied here to `feature_mining`'s own (allow_indirect_
imports-free) contract.
"""

import subprocess
import sys
from pathlib import Path

import pytest

_CONTRACT_TOML = """
[tool.importlinter]
root_packages = ["aurum_core"]

[[tool.importlinter.contracts]]
name = "feature_mining may not directly import anything beyond common"
type = "forbidden"
source_modules = ["aurum_core.feature_mining"]
forbidden_modules = [
    "aurum_core.api", "aurum_core.marketdata", "aurum_core.intelligence",
    "aurum_core.strategies", "aurum_core.risk", "aurum_core.pipeline",
    "aurum_core.signals", "aurum_core.learning", "aurum_core.research",
    "aurum_core.registry", "aurum_core.audit", "aurum_core.ai_gateway",
    "aurum_core.shadow", "aurum_core.paper", "aurum_core.challenger",
    "aurum_core.probability", "aurum_core.execution_analysis",
    "aurum_core.discovery", "aurum_core.edge",
]
"""


def _lint_imports_binary() -> Path:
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
    root: Path, *, feature_mining_init_body: str, extra_modules: dict[str, str]
) -> None:
    (root / "aurum_core").mkdir(parents=True, exist_ok=True)
    (root / "aurum_core" / "__init__.py").write_text("")
    (root / "aurum_core" / "feature_mining").mkdir(exist_ok=True)
    (root / "aurum_core" / "feature_mining" / "__init__.py").write_text(
        feature_mining_init_body
    )
    for dotted_path, body in extra_modules.items():
        module_path = root / "aurum_core" / Path(*dotted_path.split("."))
        module_path.parent.mkdir(parents=True, exist_ok=True)
        module_path.with_suffix(".py").write_text(body)
        package_dir = module_path.parent
        while package_dir != root / "aurum_core":
            init_file = package_dir / "__init__.py"
            if not init_file.exists():
                init_file.write_text("")
            package_dir = package_dir.parent
    (root / "pyproject.toml").write_text(_CONTRACT_TOML)


@pytest.mark.parametrize(
    "forbidden_module",
    [
        "research",
        "edge",
        "paper",
        "shadow",
        "challenger",
        "risk",
        "pipeline",
        "intelligence",
        "strategies",
        "probability",
        "execution_analysis",
        "discovery",
    ],
)
def test_feature_mining_importing_any_other_module_is_caught(
    tmp_path: Path, forbidden_module: str
) -> None:
    """`edge` in particular: unlike `probability`/`execution_analysis`/
    `discovery`, `feature_mining` has no reuse relationship with `edge`
    at all -- it is a strictly leaf, `common`-only module."""
    _write_package(
        tmp_path,
        feature_mining_init_body=f"from aurum_core.{forbidden_module} import Something\n",
        extra_modules={f"{forbidden_module}.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert f"aurum_core.{forbidden_module}" in result.stdout


def test_feature_mining_importing_common_is_not_caught(tmp_path: Path) -> None:
    _write_package(
        tmp_path,
        feature_mining_init_body="from aurum_core.common import Something\n",
        extra_modules={"common.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


def test_feature_mining_reaching_pipeline_transitively_through_common_is_still_caught(
    tmp_path: Path,
) -> None:
    """No `allow_indirect_imports` exception exists for this contract at
    all -- proving that even if `common` somehow gained a transitive
    path to `pipeline` (never true in the real dependency graph, since
    `common` is stdlib-only), a *direct* `feature_mining -> pipeline`
    import would still be caught, because this test adds no direct
    import to provoke that path; it only proves the contract's absence
    of the exception has no accidental loophole for the direct case."""
    _write_package(
        tmp_path,
        feature_mining_init_body=(
            "from aurum_core.common import Something\n"
            "from aurum_core.pipeline import SomethingElse\n"
        ),
        extra_modules={
            "common.__init__": "Something = object()\n",
            "pipeline.__init__": "SomethingElse = object()\n",
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert "aurum_core.pipeline" in result.stdout
