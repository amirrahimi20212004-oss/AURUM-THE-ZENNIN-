"""Adversarial proof for Milestone 19: the `apps/core/pyproject.toml`
"execution_analysis may not directly import anything beyond common/edge"
forbidden-contract genuinely catches an illegal `execution_analysis ->
<any other aurum_core module>` import (including `probability`, its
sibling analytical module), genuinely allows `execution_analysis ->
common`/`execution_analysis -> edge`, and genuinely allows the
transitive path `execution_analysis -> edge -> research -> pipeline`
(via `allow_indirect_imports`) while still catching a *direct*
`execution_analysis -> pipeline` import.

Drives the real `lint-imports` CLI (the exact binary `make check`'s
`import-lint` target invokes) against a small, synthetic `aurum_core`
package built fresh in a temp directory for each test — the identical
approach `test_probability_import_boundary.py` already established,
applied here to `execution_analysis`'s own contract.
"""

import subprocess
import sys
from pathlib import Path

import pytest

_CONTRACT_TOML = """
[tool.importlinter]
root_packages = ["aurum_core"]

[[tool.importlinter.contracts]]
name = "execution_analysis may not directly import anything beyond common/edge"
type = "forbidden"
source_modules = ["aurum_core.execution_analysis"]
forbidden_modules = [
    "aurum_core.api", "aurum_core.marketdata", "aurum_core.intelligence",
    "aurum_core.strategies", "aurum_core.risk", "aurum_core.pipeline",
    "aurum_core.signals", "aurum_core.learning", "aurum_core.research",
    "aurum_core.registry", "aurum_core.audit", "aurum_core.ai_gateway",
    "aurum_core.shadow", "aurum_core.paper", "aurum_core.challenger",
    "aurum_core.probability",
]
allow_indirect_imports = "True"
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
    root: Path, *, execution_analysis_init_body: str, extra_modules: dict[str, str]
) -> None:
    (root / "aurum_core").mkdir(parents=True, exist_ok=True)
    (root / "aurum_core" / "__init__.py").write_text("")
    (root / "aurum_core" / "execution_analysis").mkdir(exist_ok=True)
    (root / "aurum_core" / "execution_analysis" / "__init__.py").write_text(
        execution_analysis_init_body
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
        "paper",
        "shadow",
        "challenger",
        "risk",
        "pipeline",
        "intelligence",
        "strategies",
        "probability",
    ],
)
def test_execution_analysis_importing_any_other_module_is_caught(
    tmp_path: Path, forbidden_module: str
) -> None:
    """`probability` in particular: the two analytical modules over
    `edge` are deliberately independent siblings, neither depending on
    the other."""
    _write_package(
        tmp_path,
        execution_analysis_init_body=(
            f"from aurum_core.{forbidden_module} import Something\n"
        ),
        extra_modules={f"{forbidden_module}.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert f"aurum_core.{forbidden_module}" in result.stdout


def test_execution_analysis_importing_common_is_not_caught(tmp_path: Path) -> None:
    _write_package(
        tmp_path,
        execution_analysis_init_body="from aurum_core.common import Something\n",
        extra_modules={"common.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


def test_execution_analysis_importing_edge_directly_is_allowed(tmp_path: Path) -> None:
    _write_package(
        tmp_path,
        execution_analysis_init_body="from aurum_core.edge import Something\n",
        extra_modules={"edge.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


def test_execution_analysis_reaching_pipeline_transitively_through_edge_is_allowed(
    tmp_path: Path,
) -> None:
    """The precise scenario `allow_indirect_imports = "True"` exists
    for: `edge` (which `execution_analysis` may import) itself
    legitimately, transitively reaches `pipeline` (via `research`) —
    that path must not be flagged, mirroring `probability`'s own
    contract's identical use of this flag one hop further in."""
    _write_package(
        tmp_path,
        execution_analysis_init_body="from aurum_core.edge import Something\n",
        extra_modules={
            "edge.__init__": "from aurum_core.research import Something\n",
            "research.__init__": "from aurum_core.pipeline import Something\n",
            "pipeline.__init__": "Something = object()\n",
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


def test_execution_analysis_reaching_pipeline_directly_is_still_caught(
    tmp_path: Path,
) -> None:
    """`allow_indirect_imports` only excuses a *transitive* path — a
    direct `execution_analysis -> pipeline` import must remain
    forbidden even though the same target is reachable transitively
    via `edge`."""
    _write_package(
        tmp_path,
        execution_analysis_init_body=(
            "from aurum_core.edge import Something\n"
            "from aurum_core.pipeline import SomethingElse\n"
        ),
        extra_modules={
            "edge.__init__": "from aurum_core.research import Something\n",
            "research.__init__": "from aurum_core.pipeline import Something\n",
            "pipeline.__init__": ("Something = object()\nSomethingElse = object()\n"),
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert "aurum_core.pipeline" in result.stdout
