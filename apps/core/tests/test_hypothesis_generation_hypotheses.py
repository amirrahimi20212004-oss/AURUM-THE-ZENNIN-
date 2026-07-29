"""The Hypothesis Generator (`docs/74` §7, ADR-0058) -- every field the
milestone names, and the proof a hypothesis is a proposal rather than an
accepted claim."""

from decimal import Decimal

import pytest

from aurum_core.hypothesis_generation.hypotheses import (
    ALL_EXPECTED_DIRECTIONS,
    ALL_HOLDING_PERIODS,
    CandidateHypothesis,
    compute_confidence,
    generate_hypotheses,
    generate_hypothesis,
)
from aurum_core.hypothesis_generation.identifiers import derive_hypothesis_id
from support.hypothesis_generation_fixtures import (
    D,
    make_diverging_observations,
    make_hypotheses,
    make_relationships,
    make_repeated,
)

_REQUIRED_FIELDS = [
    "hypothesis_id",
    "title",
    "description",
    "supporting_observations",
    "originating_features",
    "affected_assets",
    "expected_direction",
    "expected_holding_period",
    "confidence",
    "generation_reason",
]


def _hypothesis() -> CandidateHypothesis:
    return make_hypotheses()[0]


# --- every field the milestone names -----------------------------------------------


@pytest.mark.parametrize("field", _REQUIRED_FIELDS)
def test_hypothesis_carries_required_field(field: str) -> None:
    assert hasattr(_hypothesis(), field)


@pytest.mark.parametrize("field", _REQUIRED_FIELDS)
def test_required_field_is_populated(field: str) -> None:
    """A field present but empty would satisfy the letter of the
    requirement and none of its intent."""
    value = getattr(_hypothesis(), field)
    assert value != "" and value is not None


def test_generation_reason_is_mandatory() -> None:
    """A hypothesis that cannot say why it was generated is not
    auditable."""
    assert _hypothesis().generation_reason


def test_generation_reason_quotes_its_support() -> None:
    hypothesis = _hypothesis()
    assert "observation(s)" in hypothesis.generation_reason
    assert "domain(s)" in hypothesis.generation_reason


def test_description_is_the_relationship_statement() -> None:
    relationship = make_relationships()[0]
    hypothesis = generate_hypothesis(
        relationship, observations=make_diverging_observations()
    )
    assert hypothesis.description == relationship.statement


# --- vocabularies ------------------------------------------------------------------


def test_expected_directions() -> None:
    assert {"long", "short", "neutral", "undetermined"} == ALL_EXPECTED_DIRECTIONS


def test_holding_periods() -> None:
    assert {"intraday", "swing", "position", "undetermined"} == ALL_HOLDING_PERIODS


def test_hypothesis_direction_is_from_the_vocabulary() -> None:
    assert all(
        h.expected_direction in ALL_EXPECTED_DIRECTIONS for h in make_hypotheses()
    )


def test_hypothesis_holding_period_is_from_the_vocabulary() -> None:
    assert all(
        h.expected_holding_period in ALL_HOLDING_PERIODS for h in make_hypotheses()
    )


def test_divergence_proposes_a_direction() -> None:
    """A relative trade: long the strengthening leg."""
    hypothesis = _hypothesis()
    assert hypothesis.expected_direction == "long"


def test_co_movement_proposes_no_direction() -> None:
    """Two things moving together says nothing about which way."""
    observations = make_repeated(
        count=2, subject="a", direction="strengthening"
    ) + make_repeated(count=2, subject="b", direction="strengthening")
    hypotheses = make_hypotheses(observations)
    assert all(h.expected_direction == "neutral" for h in hypotheses)


# --- confidence --------------------------------------------------------------------


@pytest.mark.parametrize("support", [0, 1, 5, 10, 50])
def test_confidence_is_bounded(support: int) -> None:
    value = compute_confidence(support_count=support, domain_count=3)
    assert D("0") <= value <= D("1")


def test_confidence_increases_with_support() -> None:
    low = compute_confidence(support_count=2, domain_count=1)
    high = compute_confidence(support_count=8, domain_count=1)
    assert high > low


def test_confidence_increases_with_breadth() -> None:
    narrow = compute_confidence(support_count=5, domain_count=1)
    broad = compute_confidence(support_count=5, domain_count=3)
    assert broad > narrow


def test_confidence_saturates_on_support() -> None:
    """Beyond the cap, more observations measure how much data the
    caller supplied rather than how good the idea is."""
    at_cap = compute_confidence(support_count=10, domain_count=1)
    beyond = compute_confidence(support_count=1000, domain_count=1)
    assert at_cap == beyond


def test_confidence_saturates_on_breadth() -> None:
    at_cap = compute_confidence(support_count=5, domain_count=3)
    beyond = compute_confidence(support_count=5, domain_count=8)
    assert at_cap == beyond


def test_confidence_of_no_support_is_zero() -> None:
    assert compute_confidence(support_count=0, domain_count=0) == D("0")


def test_confidence_is_decimal() -> None:
    assert isinstance(compute_confidence(support_count=5, domain_count=2), Decimal)


def test_confidence_is_deterministic() -> None:
    assert compute_confidence(support_count=7, domain_count=2) == compute_confidence(
        support_count=7, domain_count=2
    )


# --- explainability fields ---------------------------------------------------------


def test_hypothesis_states_assumptions() -> None:
    """So a reviewer can reject it on an assumption rather than having
    to reconstruct one."""
    assert len(_hypothesis().assumptions) >= 3


def test_assumptions_disclaim_causation() -> None:
    joined = " ".join(_hypothesis().assumptions).lower()
    assert "not assumed to be causal" in joined


def test_assumptions_name_selection_bias() -> None:
    joined = " ".join(_hypothesis().assumptions).lower()
    assert "bias" in joined


def test_hypothesis_states_invalidation_conditions() -> None:
    assert len(_hypothesis().invalidation_conditions) >= 3


def test_hypothesis_records_its_data_sources() -> None:
    assert _hypothesis().data_sources == ("feature_store",)


def test_hypothesis_links_its_source_relationship() -> None:
    relationship = make_relationships()[0]
    hypothesis = generate_hypothesis(
        relationship, observations=make_diverging_observations()
    )
    assert hypothesis.source_relationship_id == relationship.relationship_id


# --- subject matching is exact -----------------------------------------------------


def test_supporting_observations_match_subjects_exactly() -> None:
    """Matching against rendered prose by substring would over-match --
    a subject `a` would match an antecedent `aapl strengthening`."""
    observations = make_diverging_observations(
        strong_subject="a", weak_subject="aapl_momentum"
    )
    hypotheses = make_hypotheses(observations)
    for hypothesis in hypotheses:
        for reference in hypothesis.supporting_observations:
            subject = reference.split(":", 1)[1].split("@", 1)[0]
            assert subject in ("a", "aapl_momentum")


def test_unrelated_observations_are_not_cited() -> None:
    observations = make_diverging_observations() + make_repeated(
        count=2, subject="unrelated", direction="stable"
    )
    hypothesis = make_hypotheses(observations)[0]
    assert all(
        "unrelated" not in reference for reference in hypothesis.supporting_observations
    )


# --- identity ----------------------------------------------------------------------


def test_hypothesis_id_is_derived() -> None:
    hypothesis = _hypothesis()
    assert hypothesis.hypothesis_id == derive_hypothesis_id(
        title=hypothesis.title,
        expected_direction=hypothesis.expected_direction,
        assets=hypothesis.affected_assets,
    )


def test_hypothesis_id_is_deterministic() -> None:
    assert _hypothesis().hypothesis_id == _hypothesis().hypothesis_id


def test_hypothesis_id_is_asset_order_independent() -> None:
    """Without sorting, duplicate detection would miss genuine
    duplicates."""
    assert derive_hypothesis_id(
        title="t", expected_direction="long", assets=("a", "b")
    ) == derive_hypothesis_id(title="t", expected_direction="long", assets=("b", "a"))


def test_hypothesis_ids_are_unique_within_a_run() -> None:
    ids = [h.hypothesis_id for h in make_hypotheses()]
    assert len(set(ids)) == len(ids)


# --- generation --------------------------------------------------------------------


def test_generate_hypotheses_is_sorted() -> None:
    hypotheses = make_hypotheses()
    assert list(hypotheses) == sorted(hypotheses)


def test_generate_hypotheses_never_filters() -> None:
    """One hypothesis per relationship -- a weak one is ranked low, never
    silently dropped."""
    relationships = make_relationships()
    hypotheses = generate_hypotheses(
        relationships, observations=make_diverging_observations()
    )
    assert len(hypotheses) == len(relationships)


def test_generate_hypotheses_handles_empty() -> None:
    assert generate_hypotheses((), observations=()) == ()


def test_generate_hypotheses_is_deterministic() -> None:
    assert make_hypotheses() == make_hypotheses()


def test_hypothesis_is_frozen() -> None:
    hypothesis = _hypothesis()
    with pytest.raises(AttributeError):
        hypothesis.title = "other"  # type: ignore[misc]


def test_hypothesis_with_no_matching_observations() -> None:
    """A relationship whose subjects are absent still yields a
    hypothesis -- with empty support, which ranks last."""
    relationship = make_relationships()[0]
    hypothesis = generate_hypothesis(relationship, observations=())
    assert hypothesis.supporting_observations == ()
    assert hypothesis.confidence >= D("0")


@pytest.mark.parametrize("count", [2, 3, 5])
def test_support_scales_with_observations(count: int) -> None:
    observations = make_diverging_observations(count=count)
    hypothesis = make_hypotheses(observations)[0]
    assert len(hypothesis.supporting_observations) == count * 2
