"""Regression guards on Milestone 58's Determinism section.

The milestone prohibits randomness, UUID4, clock reads, hidden mutable
state and nondeterministic ordering. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestones 55/56/57 extended.

This package has no seeded procedures at all (unlike Milestones 56/57)
-- every discovery function is a pure computation over caller-supplied
data with no randomness anywhere, so the "no bare `random`" check below
is not a carve-out, it is the whole story.

One check unique to this milestone: `pattern_discovery.py`'s own
docstring promises no rendered `statement` contains a trading verb
("buy", "sell", "enter", "signal") -- "do not determine profitability,
only discover" enforced the same way `hypothesis_generation.patterns`
enforces "never claim causation". This is checked here by rendering
every statement-producing signal this package can produce and grepping
the text, not by reading the docstring's claim on faith.
"""

import ast
import dataclasses
import pathlib
from datetime import timedelta

import pytest

import aurum_core.research_intelligence as research_intelligence
from aurum_core.research_intelligence.anomaly_detection import detect_anomalies
from aurum_core.research_intelligence.concepts import extract_concepts
from aurum_core.research_intelligence.engine import (
    PatternDiscoveryRequest,
    ResearchIntelligenceInputs,
    discover_research,
)
from aurum_core.research_intelligence.feature_discovery import discover_feature_signals
from aurum_core.research_intelligence.pattern_discovery import discover_patterns
from aurum_core.research_intelligence.regime_discovery import discover_regime_signals
from aurum_core.research_intelligence.relationship_discovery import (
    discover_relationships,
)
from support.research_intelligence_fixtures import (
    NOW,
    D,
    make_anomaly_series,
    make_document,
    make_regime_window,
    make_series_pair,
    point_in_time_contexts,
)


def _root() -> pathlib.Path:
    assert research_intelligence.__file__ is not None
    return pathlib.Path(research_intelligence.__file__).parent


def _tree(path: pathlib.Path) -> ast.AST:
    return ast.parse(path.read_text(), filename=str(path))


def _called_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
    return names


def _imported_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


_FILES = sorted(_root().rglob("*.py"))
_IDS = [p.name for p in _FILES]

_CONTEXTS = point_in_time_contexts()
_INPUTS = ResearchIntelligenceInputs(
    generated_at=NOW,
    published_at=NOW + timedelta(hours=1),
    pattern_requests=(
        PatternDiscoveryRequest(
            instrument="EURUSD", category="momentum", contexts=_CONTEXTS
        ),
    ),
    series_pairs=(make_series_pair(),),
    regime_windows=(make_regime_window(),),
    anomaly_series=(make_anomaly_series(),),
    feature_contexts=_CONTEXTS,
    documents=(make_document(),),
)


# --- prohibited: randomness and UUID4 ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_bare_randomness(path: pathlib.Path) -> None:
    """No file imports `random`/`secrets` -- this package has no
    seeded procedures at all, so there is no sanctioned wrapper to
    carve out (unlike Milestones 56/57)."""
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads during calculations -----------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
    tree = _tree(path)
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = {t.id for t in targets if isinstance(t, ast.Name)}
        if names == {"__all__"}:
            continue
        if isinstance(node.value, (ast.List, ast.Set)):
            raise AssertionError(f"{path.name}: mutable module-level state")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_global_statement(path: pathlib.Path) -> None:
    assert not any(
        isinstance(node, (ast.Global, ast.Nonlocal)) for node in ast.walk(_tree(path))
    ), path.name


def test_every_public_dataclass_is_frozen() -> None:
    for name in research_intelligence.__all__:
        obj = getattr(research_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in research_intelligence.__all__:
        obj = getattr(research_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in research_intelligence.__all__:
        obj = getattr(research_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering -----------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """docs/02 P-03 -- `Decimal` throughout."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- prohibited: scraping -----------------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_imports_an_http_or_scraping_library(path: pathlib.Path) -> None:
    """The instruction's own explicit constraint, checked per-file here
    (the boundaries test checks the package as a whole)."""
    banned = {"requests", "httpx", "urllib", "bs4", "scrapy", "aiohttp"}
    assert _imported_roots(_tree(path)).isdisjoint(banned), path.name


# --- "only discover" -- no trading vocabulary in a rendered statement --------------


_BANNED_VOCABULARY = ("buy", "sell", "enter", "signal")


def _all_rendered_statements() -> tuple[str, ...]:
    """Every `statement` string producible by this package's five
    discovery engines, from a representative, varied fixture set --
    `pattern_discovery.py`'s own docstring promise, checked directly."""
    patterns = discover_patterns(
        point_in_time_contexts(count=30), category="momentum", instrument="EURUSD"
    )
    relationships = discover_relationships((make_series_pair(),))
    regimes = discover_regime_signals(
        (
            make_regime_window(
                series=tuple(D(100 + i) for i in range(20)), instrument="EURUSD"
            ),
        )
    )
    anomalies = detect_anomalies(make_anomaly_series())
    features = discover_feature_signals(point_in_time_contexts()[0])
    return (
        tuple(p.statement for p in patterns)
        + tuple(r.statement for r in relationships)
        + tuple(r.statement for r in regimes)
        + tuple(a.statement for a in anomalies)
        + tuple(f.statement for f in features)
    )


@pytest.mark.parametrize("banned_word", _BANNED_VOCABULARY)
def test_no_rendered_statement_contains_trading_vocabulary(banned_word: str) -> None:
    for statement in _all_rendered_statements():
        assert banned_word not in statement.lower(), (banned_word, statement)


def test_rendered_statements_are_non_empty() -> None:
    """A non-vacuous complement to the check above -- confirms the
    fixtures genuinely produce statements to grep, not an empty tuple
    that would make every parametrized case above trivially pass."""
    assert len(_all_rendered_statements()) > 0


# --- reproducibility, equality, ordering -------------------------------------------


def test_pipeline_is_reproducible() -> None:
    assert discover_research(_INPUTS) == discover_research(_INPUTS)


def test_equality_is_structural() -> None:
    first = discover_research(_INPUTS)
    second = discover_research(_INPUTS)
    assert first == second
    assert first is not second


def test_different_inputs_produce_different_results() -> None:
    """The complement -- so the equality tests are not vacuous."""
    from dataclasses import replace

    first = discover_research(_INPUTS)
    second = discover_research(
        replace(_INPUTS, documents=(make_document(title="Other"),))
    )
    assert first != second


@pytest.mark.parametrize("run", range(5))
def test_repeated_runs_are_stable(run: int) -> None:
    assert discover_research(_INPUTS) == discover_research(_INPUTS)
    assert run >= 0


def test_ordering_is_stable_across_repeats() -> None:
    first = [o.opportunity_id for o in discover_research(_INPUTS).opportunities]
    second = [o.opportunity_id for o in discover_research(_INPUTS).opportunities]
    assert first == second


def test_relationship_discovery_is_order_independent() -> None:
    """Discovering over `(A, B)` and `(B, A)` must agree -- the
    canonicalisation `relationship_discovery._canonicalise` performs."""
    swapped = make_series_pair(
        instrument_a="GBPUSD",
        instrument_b="EURUSD",
        series_a=tuple(D(i) * D("2") for i in range(1, 21)),
        series_b=tuple(D(i) for i in range(1, 21)),
    )
    original = discover_relationships((make_series_pair(),))
    from_swapped = discover_relationships((swapped,))
    assert original == from_swapped


# --- public interface --------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(research_intelligence.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(research_intelligence, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(research_intelligence.__all__)) == len(research_intelligence.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in research_intelligence.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "discover_research",
        "discover_patterns",
        "discover_relationships",
        "discover_regime_signals",
        "detect_anomalies",
        "discover_feature_signals",
        "extract_concepts",
        "rank_opportunities",
        "explain_opportunity",
        "publish_research_opportunities",
        "publish_research_opportunity",
        "to_market_observation",
        "ResearchProvider",
        "stage_index",
        "summarise",
        "average_score",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 58 core component."""
    assert name in research_intelligence.__all__


def test_extract_concepts_still_importable_for_a_sanity_check() -> None:
    """Confirms the module actually runs end to end, not just that its
    name resolves."""
    concepts = extract_concepts(make_document())
    assert len(concepts) > 0
    assert all(c.label for c in concepts)
