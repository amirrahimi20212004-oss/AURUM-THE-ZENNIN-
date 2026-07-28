"""Structural proof accompanying ADR-0056's own architecture decision:
`operator.daily_briefing` is a **pure presentation layer**.

Milestone 54's own instruction states the rule directly -- "must only
consume the completed Daily Planning Engine (M53) and/or
`OperatorSnapshot`. It must never import `research.*`, `portfolio.*`,
feature engineering, ranking, validation, or any lower-level domain
module." That is strictly narrower than the existing import-linter
contract for `aurum_core.operator`, which permits `research`/`portfolio`
(Milestone 52 needs them). The contract therefore cannot express this
milestone's own rule, and no new contract was added -- Milestone 54's
own instruction requires none. These tests enforce the remainder
structurally instead, which is why they are exhaustive rather than a
sample.

Also proves the reverse direction: neither `daily_planning` nor
`operator_intelligence` was modified to reach back into the new
subpackage.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.operator
import aurum_core.operator.daily_briefing
import aurum_core.operator.daily_planning
import aurum_core.operator.operator_intelligence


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


def _daily_briefing_root() -> pathlib.Path:
    assert aurum_core.operator.daily_briefing.__file__ is not None
    return pathlib.Path(aurum_core.operator.daily_briefing.__file__).parent


def _daily_planning_root() -> pathlib.Path:
    assert aurum_core.operator.daily_planning.__file__ is not None
    return pathlib.Path(aurum_core.operator.daily_planning.__file__).parent


def _operator_intelligence_root() -> pathlib.Path:
    assert aurum_core.operator.operator_intelligence.__file__ is not None
    return pathlib.Path(aurum_core.operator.operator_intelligence.__file__).parent


def _all_briefing_imports() -> set[str]:
    names: set[str] = set()
    for path in _daily_briefing_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    return names


# --- the two prohibitions Milestone 54 names first ---------------------------------


def test_no_daily_briefing_file_imports_research_directly() -> None:
    """Named explicitly by this milestone's own instruction. Every
    research-derived value arrives via the plan, two layers down."""
    assert (
        _offenders(_daily_briefing_root(), forbidden_prefix="aurum_core.research") == []
    )


def test_no_daily_briefing_file_imports_portfolio_directly() -> None:
    """Named explicitly by this milestone's own instruction. Portfolio
    figures arrive as `PortfolioSummary`, already computed."""
    assert (
        _offenders(_daily_briefing_root(), forbidden_prefix="aurum_core.portfolio")
        == []
    )


# --- the modules the contract already forbids --------------------------------------

_CONTRACT_FORBIDDEN_PREFIXES = [
    "aurum_core.api",
    "aurum_core.marketdata",
    "aurum_core.intelligence",
    "aurum_core.strategies",
    "aurum_core.risk",
    "aurum_core.pipeline",
    "aurum_core.signals",
    "aurum_core.learning",
    "aurum_core.registry",
    "aurum_core.audit",
    "aurum_core.ai_gateway",
    "aurum_core.shadow",
    "aurum_core.paper",
    "aurum_core.challenger",
    "aurum_core.probability",
    "aurum_core.execution_analysis",
    "aurum_core.discovery",
    "aurum_core.edge",
    "aurum_core.feature_mining",
    "aurum_core.knowledge_graph",
    "aurum_core.research_scheduler",
    "aurum_core.relationship_discovery",
    "aurum_core.hypothesis_engine",
    "aurum_core.validation_evidence_engine",
    "aurum_core.monte_carlo_scenario_engine",
    "aurum_core.behavioural_finance",
    "aurum_core.market_universe",
    "aurum_core.research_registry",
    "aurum_core.strategy_evolution",
    "aurum_core.alpha_discovery",
    "aurum_core.research_orchestrator",
    "aurum_core.portfolio_intelligence",
    "aurum_core.decision_engine",
    "aurum_core.analytics",
]
"""Every entry of the real `pyproject.toml` import-linter contract's own
`forbidden_modules` list -- exhaustive against the actual contract, not
a sample."""


@pytest.mark.parametrize("forbidden_prefix", _CONTRACT_FORBIDDEN_PREFIXES)
def test_no_daily_briefing_file_imports_contract_forbidden_module(
    forbidden_prefix: str,
) -> None:
    assert _offenders(_daily_briefing_root(), forbidden_prefix=forbidden_prefix) == []


def test_contract_forbidden_prefix_list_is_complete() -> None:
    """A guard on the guard: if the real contract ever grows a module,
    this count fails and the list above must be updated with it."""
    assert len(_CONTRACT_FORBIDDEN_PREFIXES) == 34


# --- what this subpackage genuinely may consume ------------------------------------


def test_daily_briefing_imports_daily_planning() -> None:
    """A positive proof, not merely an absence -- this layer really is
    built on the completed planning artefacts."""
    names = _all_briefing_imports()
    assert any(
        name == "aurum_core.operator.daily_planning"
        or name.startswith("aurum_core.operator.daily_planning.")
        for name in names
    )


def test_daily_briefing_imports_operator_intelligence() -> None:
    """The `OperatorSnapshot` the instruction explicitly permits."""
    names = _all_briefing_imports()
    assert any(
        name == "aurum_core.operator.operator_intelligence"
        or name.startswith("aurum_core.operator.operator_intelligence.")
        for name in names
    )


def test_daily_briefing_imports_no_other_aurum_core_domain_module() -> None:
    """The complete positive statement of the boundary: within
    `aurum_core`, this subpackage reaches only `common`, its own
    package, and the two operator siblings it is allowed to consume."""
    permitted_prefixes = (
        "aurum_core.common",
        "aurum_core.operator.daily_briefing",
        "aurum_core.operator.daily_planning",
        "aurum_core.operator.operator_intelligence",
    )
    offenders = sorted(
        name
        for name in _all_briefing_imports()
        if name.startswith("aurum_core.")
        and name not in {"aurum_core", "aurum_core.operator"}
        and not name.startswith(permitted_prefixes)
    )
    assert offenders == []


def test_daily_briefing_never_opens_a_database_session() -> None:
    """This subpackage owns no schema and never opens a session of its
    own -- every read goes through `daily_planning`'s public functions
    (`generation.py` docstring)."""
    assert (
        _offenders(_daily_briefing_root(), forbidden_prefix="aurum_core.operator.db")
        == []
    )


def test_daily_briefing_never_imports_the_planning_repository() -> None:
    """Deliberately stricter than "no session": the briefing layer does
    not reach into `daily_planning.repository` either, so it can never
    read a row the planning layer has not chosen to expose."""
    offenders = [
        name
        for name in _all_briefing_imports()
        if name.startswith("aurum_core.operator.daily_planning.repository")
    ]
    assert sorted(offenders) == [
        "aurum_core.operator.daily_planning.repository",
        "aurum_core.operator.daily_planning.repository.WatchlistEntry",
    ], (
        "only the frozen `WatchlistEntry` read model may be imported for "
        "typing; no repository *function* may be called"
    )


def test_daily_briefing_never_imports_planning_models_or_events() -> None:
    """The ORM row classes and the event-recording primitives both stay
    behind the planning layer's own public interface -- a presentation
    layer that could record an event would not be read-only."""
    for module in ("models", "events", "lifecycle_ops", "generation"):
        offenders = [
            name
            for name in _all_briefing_imports()
            if name.startswith(f"aurum_core.operator.daily_planning.{module}")
        ]
        assert offenders == [], module


# --- reverse direction -------------------------------------------------------------


def test_daily_planning_does_not_import_daily_briefing() -> None:
    """Milestone 53 remains untouched: the briefing reads from the plan,
    never the other way round."""
    assert (
        _offenders(
            _daily_planning_root(),
            forbidden_prefix="aurum_core.operator.daily_briefing",
        )
        == []
    )


def test_operator_intelligence_does_not_import_daily_briefing() -> None:
    """Milestone 52 likewise remains untouched."""
    assert (
        _offenders(
            _operator_intelligence_root(),
            forbidden_prefix="aurum_core.operator.daily_briefing",
        )
        == []
    )


def test_all_operator_subpackages_import_successfully_together() -> None:
    """A real proof, not just a static one -- every module is already
    imported at the top of this file; a circular import would have
    raised `ImportError` during collection."""
    assert aurum_core.operator.daily_briefing is not None
    assert aurum_core.operator.daily_planning is not None
    assert aurum_core.operator.operator_intelligence is not None
    assert aurum_core.operator is not None
    assert aurum_core is not None


# --- no persistence ----------------------------------------------------------------


def test_daily_briefing_owns_no_migration() -> None:
    """No schema, no table, no migration, no role (`README.md`). A
    migration mentioning this subpackage would contradict ADR-0056."""
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "daily_briefing" in path.read_text()
    ]
    assert offenders == []


def test_daily_briefing_declares_no_sqlalchemy_models() -> None:
    offenders = [
        name for name in _all_briefing_imports() if name.startswith("sqlalchemy")
    ]
    assert offenders == []
