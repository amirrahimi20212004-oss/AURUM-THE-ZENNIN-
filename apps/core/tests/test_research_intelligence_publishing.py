"""Publishing (`docs/76` §14, ADR-0060) -- immutable research
opportunity artefacts, and a one-directional adapter into Hypothesis
Generation. Never mutates any downstream system."""

from datetime import timedelta

import pytest

from aurum_core.hypothesis_generation import validate_observation
from aurum_core.research_intelligence.publishing import (
    publish_research_opportunities,
    publish_research_opportunity,
    to_market_observation,
)
from aurum_core.research_intelligence.ranking import rank_opportunities
from support.research_intelligence_fixtures import NOW, make_opportunity


def test_publish_research_opportunity_carries_the_opportunity() -> None:
    ranked = rank_opportunities((make_opportunity(),))[0]
    published = publish_research_opportunity(ranked, published_at=NOW)
    assert published.opportunity == ranked.opportunity


def test_publish_research_opportunity_publication_id_has_expected_prefix() -> None:
    ranked = rank_opportunities((make_opportunity(),))[0]
    published = publish_research_opportunity(ranked, published_at=NOW)
    assert published.publication_id.startswith("rpb-")


def test_publish_research_opportunity_uses_the_supplied_instant() -> None:
    ranked = rank_opportunities((make_opportunity(),))[0]
    published = publish_research_opportunity(ranked, published_at=NOW)
    assert published.published_at == NOW


def test_publish_research_opportunity_is_deterministic() -> None:
    ranked = rank_opportunities((make_opportunity(),))[0]
    first = publish_research_opportunity(ranked, published_at=NOW)
    second = publish_research_opportunity(ranked, published_at=NOW)
    assert first == second


def test_publish_research_opportunity_different_instants_differ() -> None:
    ranked = rank_opportunities((make_opportunity(),))[0]
    first = publish_research_opportunity(ranked, published_at=NOW)
    second = publish_research_opportunity(ranked, published_at=NOW + timedelta(days=1))
    assert first.publication_id != second.publication_id


# --- publish_research_opportunities ----------------------------------------------------


def test_publish_research_opportunities_of_empty_is_empty() -> None:
    assert publish_research_opportunities((), published_at=NOW) == ()


def test_publish_research_opportunities_publishes_every_ranked_opportunity() -> None:
    opportunities = (
        make_opportunity(opportunity_id="rop-1", title="A"),
        make_opportunity(opportunity_id="rop-2", title="B"),
    )
    ranked = rank_opportunities(opportunities)
    published = publish_research_opportunities(ranked, published_at=NOW)
    assert len(published) == len(opportunities)


def test_publish_research_opportunities_is_sorted() -> None:
    opportunities = (
        make_opportunity(opportunity_id="rop-1", title="A", source_kind="regime"),
        make_opportunity(opportunity_id="rop-2", title="B", source_kind="anomaly"),
    )
    ranked = rank_opportunities(opportunities)
    published = publish_research_opportunities(ranked, published_at=NOW)
    assert list(published) == sorted(published)


def test_publish_research_opportunities_is_deterministic() -> None:
    ranked = rank_opportunities((make_opportunity(),))
    assert publish_research_opportunities(
        ranked, published_at=NOW
    ) == publish_research_opportunities(ranked, published_at=NOW)


# --- to_market_observation --------------------------------------------------------------


def test_to_market_observation_produces_a_valid_observation() -> None:
    opportunity = make_opportunity(source_kind="pattern")
    observation = to_market_observation(opportunity)
    assert validate_observation(observation) == observation


def test_to_market_observation_subject_is_the_opportunity_title() -> None:
    opportunity = make_opportunity(title="A momentum cluster")
    observation = to_market_observation(opportunity)
    assert observation.subject == "A momentum cluster"


def test_to_market_observation_confidence_is_carried_through() -> None:
    from decimal import Decimal

    opportunity = make_opportunity(confidence=Decimal("0.6"))
    observation = to_market_observation(opportunity)
    assert observation.confidence == Decimal("0.6")


def test_to_market_observation_source_names_the_source_kind() -> None:
    opportunity = make_opportunity(source_kind="anomaly")
    observation = to_market_observation(opportunity)
    assert observation.source == "research_intelligence:anomaly"


def test_to_market_observation_domain_defaults_by_source_kind() -> None:
    pattern_opportunity = make_opportunity(source_kind="pattern")
    observation = to_market_observation(pattern_opportunity)
    assert observation.domain == "feature"


def test_to_market_observation_domain_can_be_overridden() -> None:
    opportunity = make_opportunity(source_kind="pattern")
    observation = to_market_observation(opportunity, domain="asset")
    assert observation.domain == "asset"


def test_to_market_observation_observed_at_defaults_to_window_end() -> None:
    opportunity = make_opportunity(
        window_start=NOW, window_end=NOW + timedelta(hours=1)
    )
    observation = to_market_observation(opportunity)
    assert observation.observed_at == NOW + timedelta(hours=1)


def test_to_market_observation_falls_back_to_generated_at_with_no_window() -> None:
    opportunity = make_opportunity(window_start=None, window_end=None, generated_at=NOW)
    observation = to_market_observation(opportunity)
    assert observation.observed_at == NOW


def test_to_market_observation_observed_at_can_be_overridden() -> None:
    opportunity = make_opportunity()
    override = NOW + timedelta(days=5)
    observation = to_market_observation(opportunity, observed_at=override)
    assert observation.observed_at == override


@pytest.mark.parametrize(
    ("source_kind", "expected_domain"),
    [
        ("pattern", "feature"),
        ("relationship", "asset"),
        ("regime", "regime"),
        ("anomaly", "volatility"),
        ("feature", "feature"),
        ("external_research", "sentiment"),
    ],
)
def test_to_market_observation_domain_table_covers_every_source_kind(
    source_kind: str, expected_domain: str
) -> None:
    opportunity = make_opportunity(source_kind=source_kind)
    observation = to_market_observation(opportunity)
    assert observation.domain == expected_domain
