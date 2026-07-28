"""Regression guards for ADR-0056's own architectural claims.

Each test here pins a property the briefing layer asserts about itself
in prose -- "no business logic", "no duplicated constants", "everything
is copied" -- so that a future change which quietly breaks one fails
here rather than only in a reviewer's memory.
"""

import ast
import inspect
import pathlib
from dataclasses import replace
from decimal import Decimal

import pytest

import aurum_core.operator.daily_briefing as daily_briefing
from aurum_core.operator.daily_briefing import sections as briefing_sections
from aurum_core.operator.daily_briefing.document import build_briefing_document
from aurum_core.operator.daily_briefing.model import (
    BRIEFING_SECTION_KEYS,
    DailyBriefing,
)
from aurum_core.operator.daily_briefing.render_json import render_json
from aurum_core.operator.daily_briefing.render_markdown import render_markdown
from aurum_core.operator.daily_briefing.render_text import render_text
from aurum_core.operator.daily_planning import summary as planning_summary
from support.daily_briefing_fixtures import (
    NOW,
    make_briefing,
    make_briefing_inputs,
    make_daily_plan,
    make_daily_planning_facts,
)

D = Decimal


def _briefing_root() -> pathlib.Path:
    assert daily_briefing.__file__ is not None
    return pathlib.Path(daily_briefing.__file__).parent


def _source_files() -> list[pathlib.Path]:
    return sorted(_briefing_root().rglob("*.py"))


# --- "no duplicated business logic" ------------------------------------------------


def test_highest_priority_levels_agrees_with_the_planning_layer() -> None:
    """`sections._HIGHEST_PRIORITY_LEVELS` deliberately mirrors the
    planning layer's own private constant rather than importing it
    (`sections.py` docstring). This is the test that keeps the two in
    agreement."""
    assert (
        briefing_sections._HIGHEST_PRIORITY_LEVELS
        == planning_summary._HIGHEST_PRIORITY_LEVELS
    )


def test_briefing_defines_no_readiness_vocabulary_of_its_own() -> None:
    """A readiness/priority *vocabulary* defined here would be a second
    source of truth. Every such label is copied from the plan."""
    source = "\n".join(path.read_text() for path in _source_files())
    for invented in ("not_ready", "ready_with_warnings", "conditionally_validated"):
        assert invented not in source, invented


_RENDERER_FILENAMES = frozenset(
    {"render_markdown.py", "render_text.py", "render_json.py"}
)
"""The three files that legitimately do *string* arithmetic (`"-" *
len(heading)`, `+ "\\n"`). Every other file carries domain values and is
held to the stricter no-arithmetic rule below."""

_ARITHMETIC_OPS = (
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
)


def _value_carrying_files() -> list[pathlib.Path]:
    return [p for p in _source_files() if p.name not in _RENDERER_FILENAMES]


@pytest.mark.parametrize("path", _value_carrying_files(), ids=lambda p: p.name)
def test_value_carrying_module_contains_no_arithmetic(path: pathlib.Path) -> None:
    """The strongest available proof of "no scoring, no market
    calculations": an AST walk finds no arithmetic operator at all in
    any module that touches a domain value -- counting is `len()` and
    nothing else. Checked structurally rather than by substring, so
    prose in a docstring can never satisfy or break it."""
    tree = ast.parse(path.read_text(), filename=str(path))
    offenders = [
        type(node.op).__name__
        for node in ast.walk(tree)
        if isinstance(node, ast.BinOp) and isinstance(node.op, _ARITHMETIC_OPS)
    ]
    assert offenders == [], f"{path.name}: {offenders}"


@pytest.mark.parametrize("path", _source_files(), ids=lambda p: p.name)
def test_module_contains_no_ordering_comparison(path: pathlib.Path) -> None:
    """No `<`/`>`/`<=`/`>=` anywhere: a threshold comparison would be a
    classification decision, which belongs to the planning layer."""
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            assert all(
                isinstance(
                    op, (ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.Eq, ast.NotEq)
                )
                for op in node.ops
            ), f"{path.name}: ordering comparison found"


def _called_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
    return names


@pytest.mark.parametrize("path", _source_files(), ids=lambda p: p.name)
def test_module_never_sorts(path: pathlib.Path) -> None:
    """Ordering is the planning layer's own; re-sorting here could
    disagree with the plan an operator already read."""
    called = _called_names(ast.parse(path.read_text(), filename=str(path)))
    assert "sorted" not in called, path.name
    assert "sort" not in called, path.name


@pytest.mark.parametrize("path", _source_files(), ids=lambda p: p.name)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    """`generated_at` is always supplied by the caller -- a clock read
    here would make output non-reproducible."""
    called = _called_names(ast.parse(path.read_text(), filename=str(path)))
    assert called.isdisjoint({"now", "utcnow", "today", "time", "monotonic"}), path.name


@pytest.mark.parametrize("path", _source_files(), ids=lambda p: p.name)
def test_module_uses_no_randomness_or_generated_ids(path: pathlib.Path) -> None:
    """Identifiers are derived, never minted (`audit.py` docstring), so
    neither `uuid` nor `common.identifiers.new_id` may appear."""
    tree = ast.parse(path.read_text(), filename=str(path))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert imported.isdisjoint({"random", "uuid", "secrets"}), path.name
    assert "new_id" not in _called_names(tree), path.name


@pytest.mark.parametrize("path", _source_files(), ids=lambda p: p.name)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """docs/02 P-03 -- `Decimal` is rendered via `str`, never coerced."""
    assert "float" not in _called_names(
        ast.parse(path.read_text(), filename=str(path))
    ), path.name


# --- immutability ------------------------------------------------------------------


def test_every_public_dataclass_is_frozen() -> None:
    import dataclasses

    for name in daily_briefing.__all__:
        obj = getattr(daily_briefing, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    import dataclasses

    for name in daily_briefing.__all__:
        obj = getattr(daily_briefing, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    import dataclasses

    for name in daily_briefing.__all__:
        obj = getattr(daily_briefing, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- public interface --------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(daily_briefing.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(daily_briefing, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(daily_briefing.__all__)) == len(daily_briefing.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "build_daily_briefing",
        "generate_daily_briefing",
        "render",
        "render_all",
        "render_markdown",
        "render_text",
        "render_json",
        "DailyBriefing",
        "BriefingAudit",
        "BRIEFING_SECTION_KEYS",
        "RENDERER_VERSION",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    assert name in daily_briefing.__all__


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in daily_briefing.__all__)


# --- every value in the output traces back to the plan -----------------------------


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_section_is_unchanged_when_only_the_audit_changes(section_key: str) -> None:
    """Audit metadata never leaks into section content."""
    inputs = make_briefing_inputs()
    first = make_briefing(inputs=inputs, briefing_id="brf-one")
    second = make_briefing(inputs=inputs, briefing_id="brf-two")
    assert getattr(first, section_key) == getattr(second, section_key)


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_section_is_unchanged_when_only_generated_at_changes(section_key: str) -> None:
    from datetime import timedelta

    inputs = make_briefing_inputs()
    first = make_briefing(inputs=inputs, generated_at=NOW)
    second = make_briefing(inputs=inputs, generated_at=NOW + timedelta(days=30))
    assert getattr(first, section_key) == getattr(second, section_key)


def test_changing_the_plan_changes_the_rendered_output() -> None:
    """The complement of the tests above -- content genuinely tracks the
    plan, so the stability tests are not passing vacuously."""
    plan = make_daily_plan()
    entry = plan.watchlist.entries[0]
    from aurum_core.operator.daily_planning.watchlist import build_watchlist

    changed = replace(
        plan, watchlist=build_watchlist((replace(entry, asset="EUR/USD"),))
    )
    left = make_briefing(inputs=make_briefing_inputs(plan=plan))
    right = make_briefing(inputs=make_briefing_inputs(plan=changed))
    assert render_markdown(left) != render_markdown(right)


def test_briefing_reports_a_plan_the_executive_summary_disagrees_with() -> None:
    """The disclosed decision in `sections.py`: priority opportunities
    come from the **persisted** watchlist, so a plan whose recomputed
    executive summary has drifted still briefs what the plan recorded."""
    from aurum_core.operator.daily_planning.watchlist import build_watchlist

    plan = make_daily_plan()
    entry = replace(plan.watchlist.entries[0], priority_level="critical")
    drifted = replace(
        plan,
        watchlist=build_watchlist((entry,)),
        executive_summary=replace(
            plan.executive_summary, highest_priority_opportunities=()
        ),
    )
    briefing = make_briefing(inputs=make_briefing_inputs(plan=drifted))
    assert briefing.priority_opportunities.count == 1
    assert briefing.executive_summary.highest_priority_opportunities == ()


# --- renderers stay in step with the model -----------------------------------------


def test_every_section_key_appears_in_the_document_builders() -> None:
    """A section added to the model but not to `document._SECTION_BUILDERS`
    would raise at build time; this pins it as an explicit expectation."""
    document = build_briefing_document(make_briefing())
    assert tuple(s.key for s in document.sections) == BRIEFING_SECTION_KEYS


def test_renderers_have_matching_public_shapes() -> None:
    """All three take one briefing and return one string."""
    for renderer in (render_markdown, render_text, render_json):
        signature = inspect.signature(renderer)
        assert list(signature.parameters) == ["briefing"]
        assert signature.return_annotation is str


def test_daily_briefing_field_count_matches_the_sections_plus_metadata() -> None:
    """Ten sections plus audit, plan date, plan status, plan version."""
    assert len(DailyBriefing.__slots__) == len(BRIEFING_SECTION_KEYS) + 4


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_every_section_reaches_the_rendered_markdown(section_key: str) -> None:
    from aurum_core.operator.daily_briefing.model import BRIEFING_SECTION_TITLES

    assert BRIEFING_SECTION_TITLES[section_key] in render_markdown(make_briefing())


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_every_section_reaches_the_rendered_json(section_key: str) -> None:
    assert f'"{section_key}"' in render_json(make_briefing())


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_every_section_reaches_the_rendered_text(section_key: str) -> None:
    from aurum_core.operator.daily_briefing.model import BRIEFING_SECTION_TITLES

    assert BRIEFING_SECTION_TITLES[section_key].upper() in render_text(make_briefing())


# --- empty-plan robustness ---------------------------------------------------------


@pytest.mark.parametrize("renderer", [render_markdown, render_text, render_json])
def test_renderer_never_raises_on_a_degenerate_plan(renderer: object) -> None:
    """Every optional field absent at once -- no plan, no evidence, no
    ranking, no validation."""
    facts = make_daily_planning_facts(empty=True)
    plan = make_daily_plan(facts=facts, entries=())
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert renderer(briefing)  # type: ignore[operator]


def test_degenerate_plan_still_produces_all_ten_sections() -> None:
    facts = make_daily_planning_facts(empty=True)
    plan = make_daily_plan(facts=facts, entries=())
    document = build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(plan=plan))
    )
    assert len(document.sections) == 10
