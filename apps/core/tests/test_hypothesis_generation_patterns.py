"""Pattern Discovery (`docs/74` §5, ADR-0058).

The load-bearing test here is `test_no_statement_uses_causal_language`:
the milestone requires that pattern discovery "never claim causation",
and a comment asserting that is unfalsifiable. Every statement this
module can emit is checked against a banned causal vocabulary."""

import pytest

from aurum_core.hypothesis_generation.identifiers import derive_pattern_id
from aurum_core.hypothesis_generation.observations import ObservationDomain
from aurum_core.hypothesis_generation.patterns import (
    ALL_PATTERN_KINDS,
    MIN_SUPPORT,
    PATTERN_KIND_ORDER,
    Pattern,
    PatternKind,
    discover_patterns,
    find_co_occurrences,
    find_concentrations,
    find_divergences,
    find_regime_associations,
    patterns_of_kind,
)
from support.hypothesis_generation_fixtures import (
    make_diverging_observations,
    make_repeated,
)

_KINDS: list[PatternKind] = [
    "co_occurrence",
    "divergence",
    "concentration",
    "regime_association",
]

_CAUSAL_VOCABULARY = [
    "causes",
    "caused",
    "causing",
    "drives",
    "driven",
    "leads to",
    "results in",
    "because",
    "due to",
    "therefore",
    "implies",
    "predicts",
    "explains",
]


def _rich_observations() -> tuple[object, ...]:
    """One set exercising every pattern kind at once."""
    return (
        *make_diverging_observations(),
        *make_repeated(count=2, subject="feature_c", direction="strengthening"),
        *make_repeated(
            count=2,
            domain="volatility",
            subject="iv",
            direction="weakening",
            regime="contracting",
        ),
    )


# --- vocabulary --------------------------------------------------------------------


def test_there_are_four_pattern_kinds() -> None:
    assert len(ALL_PATTERN_KINDS) == 4


@pytest.mark.parametrize("kind", _KINDS)
def test_kind_is_known(kind: str) -> None:
    assert kind in ALL_PATTERN_KINDS


def test_kind_order_covers_every_kind() -> None:
    assert set(PATTERN_KIND_ORDER) == ALL_PATTERN_KINDS


def test_no_kind_name_is_causal() -> None:
    """The vocabulary itself carries no causal term."""
    joined = " ".join(PATTERN_KIND_ORDER)
    assert all(term not in joined for term in _CAUSAL_VOCABULARY)


# --- never claim causation ---------------------------------------------------------


@pytest.mark.parametrize("term", _CAUSAL_VOCABULARY)
def test_no_statement_uses_causal_language(term: str) -> None:
    """Every statement the module can emit, checked against a banned
    causal vocabulary. A pattern asserts co-occurrence and nothing
    more."""
    patterns = discover_patterns(_rich_observations())  # type: ignore[arg-type]
    assert patterns, "fixture must produce patterns for this test to mean anything"
    for pattern in patterns:
        assert term not in pattern.statement.lower(), pattern.statement


def test_statements_use_observational_phrasing() -> None:
    patterns = discover_patterns(_rich_observations())  # type: ignore[arg-type]
    assert all("was observed" in p.statement for p in patterns)


# --- support threshold -------------------------------------------------------------


def test_min_support_is_two() -> None:
    """One co-occurrence is a coincidence with a name."""
    assert MIN_SUPPORT == 2


def test_single_observation_produces_no_pattern() -> None:
    observations = make_repeated(count=1, direction="strengthening")
    assert discover_patterns(observations) == ()


@pytest.mark.parametrize("count", [2, 3, 5])
def test_sufficient_observations_produce_a_concentration(count: int) -> None:
    observations = make_repeated(count=count, direction="strengthening")
    patterns = find_concentrations(observations, domain="feature")
    assert len(patterns) == 1
    assert patterns[0].support_count == count


# --- co-occurrence -----------------------------------------------------------------


def test_co_occurrence_requires_shared_direction() -> None:
    observations = make_repeated(
        count=2, subject="a", direction="strengthening"
    ) + make_repeated(count=2, subject="b", direction="strengthening")
    patterns = find_co_occurrences(observations, domain="feature")
    assert len(patterns) == 1
    assert patterns[0].subject == "a"
    assert patterns[0].related_subject == "b"


def test_opposing_directions_produce_no_co_occurrence() -> None:
    patterns = find_co_occurrences(make_diverging_observations(), domain="feature")
    assert patterns == ()


def test_co_occurrence_pairs_are_emitted_once() -> None:
    """Never twice with the operands swapped."""
    observations = make_repeated(
        count=2, subject="a", direction="strengthening"
    ) + make_repeated(count=2, subject="b", direction="strengthening")
    patterns = find_co_occurrences(observations, domain="feature")
    pairs = {(p.subject, p.related_subject) for p in patterns}
    assert ("b", "a") not in pairs


def test_co_occurrence_pairs_are_sorted() -> None:
    observations = make_repeated(
        count=2, subject="z", direction="strengthening"
    ) + make_repeated(count=2, subject="a", direction="strengthening")
    patterns = find_co_occurrences(observations, domain="feature")
    assert patterns[0].subject == "a"


# --- divergence --------------------------------------------------------------------


def test_divergence_detects_the_worked_example() -> None:
    """ "If Feature A strengthens while Feature B weakens" -- the
    milestone's own example."""
    patterns = find_divergences(make_diverging_observations(), domain="feature")
    assert len(patterns) == 1
    assert patterns[0].subject == "feature_a"
    assert patterns[0].related_subject == "feature_b"


def test_divergence_requires_both_legs() -> None:
    observations = make_repeated(count=4, subject="a", direction="strengthening")
    assert find_divergences(observations, domain="feature") == ()


def test_divergence_statement_names_both_subjects() -> None:
    pattern = find_divergences(make_diverging_observations(), domain="feature")[0]
    assert "feature_a" in pattern.statement
    assert "feature_b" in pattern.statement


# --- concentration -----------------------------------------------------------------


def test_concentration_records_the_direction() -> None:
    observations = make_repeated(count=3, direction="weakening")
    pattern = find_concentrations(observations, domain="feature")[0]
    assert pattern.related_subject == "weakening"


def test_concentration_ignores_unknown_direction() -> None:
    observations = make_repeated(count=3, direction="unknown")
    assert find_concentrations(observations, domain="feature") == ()


def test_concentration_reports_both_directions_separately() -> None:
    observations = make_repeated(
        count=2, subject="a", direction="strengthening"
    ) + make_repeated(count=2, subject="a", direction="weakening")
    patterns = find_concentrations(observations, domain="feature")
    assert {p.related_subject for p in patterns} == {"strengthening", "weakening"}


# --- regime association ------------------------------------------------------------


def test_regime_association_requires_a_regime() -> None:
    observations = make_repeated(count=3, regime=None)
    assert find_regime_associations(observations, domain="feature") == ()


def test_regime_association_records_the_regime() -> None:
    observations = make_repeated(count=3, regime="trending")
    pattern = find_regime_associations(observations, domain="feature")[0]
    assert pattern.related_subject == "trending"


def test_regime_association_says_alongside_not_because() -> None:
    """Phrasing is load-bearing: a regime association is not a claim
    that the regime produced the behaviour."""
    observations = make_repeated(count=3, regime="trending")
    pattern = find_regime_associations(observations, domain="feature")[0]
    assert "alongside" in pattern.statement


# --- identity and evidence ---------------------------------------------------------


def test_pattern_id_is_derived() -> None:
    pattern = find_divergences(make_diverging_observations(), domain="feature")[0]
    assert pattern.pattern_id == derive_pattern_id(
        domain="feature", subject="feature_a", related_subject="feature_b"
    )


def test_pattern_id_is_deterministic() -> None:
    first = discover_patterns(make_diverging_observations())
    second = discover_patterns(make_diverging_observations())
    assert [p.pattern_id for p in first] == [p.pattern_id for p in second]


def test_pattern_cites_its_supporting_observations() -> None:
    pattern = find_divergences(make_diverging_observations(), domain="feature")[0]
    assert len(pattern.supporting_observations) == pattern.support_count


def test_supporting_observations_are_sorted() -> None:
    pattern = find_divergences(make_diverging_observations(), domain="feature")[0]
    assert list(pattern.supporting_observations) == sorted(
        pattern.supporting_observations
    )


def test_pattern_is_frozen() -> None:
    pattern = find_divergences(make_diverging_observations(), domain="feature")[0]
    with pytest.raises(AttributeError):
        pattern.subject = "other"  # type: ignore[misc]


# --- discover_patterns -------------------------------------------------------------


def test_discover_patterns_is_sorted() -> None:
    patterns = discover_patterns(_rich_observations())  # type: ignore[arg-type]
    assert list(patterns) == sorted(patterns)


def test_discover_patterns_is_input_order_independent() -> None:
    observations = _rich_observations()
    forward = discover_patterns(observations)  # type: ignore[arg-type]
    backward = discover_patterns(tuple(reversed(observations)))  # type: ignore[arg-type]
    assert {p.pattern_id for p in forward} == {p.pattern_id for p in backward}


def test_discover_patterns_is_deterministic() -> None:
    observations = _rich_observations()
    assert discover_patterns(observations) == discover_patterns(observations)  # type: ignore[arg-type]


def test_discover_patterns_handles_empty() -> None:
    assert discover_patterns(()) == ()


@pytest.mark.parametrize("domain", ["feature", "volatility", "options", "on_chain"])
def test_discover_patterns_covers_every_domain(domain: ObservationDomain) -> None:
    observations = make_repeated(count=3, domain=domain, direction="strengthening")
    patterns = discover_patterns(observations)
    assert patterns
    assert all(p.domain == domain for p in patterns)


@pytest.mark.parametrize("kind", _KINDS)
def test_patterns_of_kind_filters(kind: PatternKind) -> None:
    patterns = discover_patterns(_rich_observations())  # type: ignore[arg-type]
    assert all(p.kind == kind for p in patterns_of_kind(patterns, kind=kind))


def test_patterns_of_kind_is_empty_when_absent() -> None:
    patterns = discover_patterns(make_repeated(count=3, direction="strengthening"))
    assert patterns_of_kind(patterns, kind="divergence") == ()


def test_discover_patterns_never_mutates_input() -> None:
    observations = _rich_observations()
    before = tuple(observations)
    discover_patterns(observations)  # type: ignore[arg-type]
    assert tuple(observations) == before


def test_support_count_matches_supporting_observations() -> None:
    for pattern in discover_patterns(_rich_observations()):  # type: ignore[arg-type]
        assert pattern.support_count == len(pattern.supporting_observations)


def test_pattern_kinds_present_in_a_rich_run() -> None:
    """The fixture genuinely exercises more than one kind, so the
    causal-language sweep above is not checking a single statement."""
    kinds = {p.kind for p in discover_patterns(_rich_observations())}  # type: ignore[arg-type]
    assert len(kinds) >= 3


def test_pattern_ordering_is_stable_across_repeats() -> None:
    observations = _rich_observations()
    first = [p.pattern_id for p in discover_patterns(observations)]  # type: ignore[arg-type]
    second = [p.pattern_id for p in discover_patterns(observations)]  # type: ignore[arg-type]
    assert first == second


def test_pattern_ids_are_unique_within_a_run() -> None:
    patterns = discover_patterns(_rich_observations())  # type: ignore[arg-type]
    ids = [p.pattern_id for p in patterns]
    assert len(set(ids)) == len(ids)


def _pattern_fields() -> list[str]:
    return [
        "kind",
        "domain",
        "subject",
        "related_subject",
        "support_count",
        "pattern_id",
        "statement",
        "supporting_observations",
    ]


@pytest.mark.parametrize("field", _pattern_fields())
def test_pattern_carries_field(field: str) -> None:
    pattern = find_divergences(make_diverging_observations(), domain="feature")[0]
    assert hasattr(pattern, field)


def test_pattern_type_is_exported() -> None:
    assert Pattern is not None
