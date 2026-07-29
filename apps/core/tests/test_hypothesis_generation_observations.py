"""The observation vocabulary (`docs/74` §4, ADR-0058) -- the
caller-supplied substrate every hypothesis traces back to."""

from datetime import UTC, datetime

import pytest

from aurum_core.hypothesis_generation.observations import (
    ALL_OBSERVATION_DIRECTIONS,
    ALL_OBSERVATION_DOMAINS,
    DOMAIN_ORDER,
    InvalidObservationError,
    MarketObservation,
    ObservationDomain,
    UnknownObservationDomainError,
    assets_referenced,
    observations_in_domain,
    regimes_referenced,
    sources_referenced,
    subjects_in_domain,
    validate_observation,
    validate_observations,
)
from support.hypothesis_generation_fixtures import NOW, D, make_observation

_DOMAINS: list[ObservationDomain] = [
    "feature",
    "asset",
    "regime",
    "volatility",
    "macro_event",
    "sentiment",
    "on_chain",
    "options",
]


# --- vocabulary --------------------------------------------------------------------


def test_there_are_eight_domains() -> None:
    """Exactly the eight the milestone's Pattern Discovery section
    names."""
    assert len(ALL_OBSERVATION_DOMAINS) == 8


@pytest.mark.parametrize("domain", _DOMAINS)
def test_domain_is_known(domain: str) -> None:
    assert domain in ALL_OBSERVATION_DOMAINS


def test_domain_order_covers_every_domain() -> None:
    """Iterating `DOMAIN_ORDER` instead of the frozenset is what keeps
    grouped output deterministic."""
    assert set(DOMAIN_ORDER) == ALL_OBSERVATION_DOMAINS


def test_domain_order_is_a_tuple() -> None:
    assert isinstance(DOMAIN_ORDER, tuple)


def test_there_are_four_directions() -> None:
    assert {
        "strengthening",
        "weakening",
        "stable",
        "unknown",
    } == ALL_OBSERVATION_DIRECTIONS


def test_direction_defaults_to_unknown() -> None:
    """An observation with no stated direction must not be assumed
    stable."""
    assert make_observation().direction == "unknown"


# --- validation --------------------------------------------------------------------


def test_valid_observation_passes() -> None:
    observation = make_observation()
    assert validate_observation(observation) is observation


def test_unknown_domain_is_rejected() -> None:
    """Never silently coerced -- a misfiled observation would contribute
    to a pattern it has no business in."""
    observation = MarketObservation(
        domain="astrology",  # type: ignore[arg-type]
        subject="mercury",
        observed_at=NOW,
    )
    with pytest.raises(UnknownObservationDomainError):
        validate_observation(observation)


def test_unknown_domain_error_lists_known_domains() -> None:
    observation = MarketObservation(
        domain="nope",  # type: ignore[arg-type]
        subject="s",
        observed_at=NOW,
    )
    with pytest.raises(UnknownObservationDomainError, match="feature"):
        validate_observation(observation)


def test_empty_subject_is_rejected() -> None:
    with pytest.raises(InvalidObservationError):
        validate_observation(make_observation(subject=""))


@pytest.mark.parametrize("confidence", ["-0.1", "1.1", "2", "-1"])
def test_confidence_outside_unit_interval_is_rejected(confidence: str) -> None:
    with pytest.raises(InvalidObservationError):
        validate_observation(make_observation(confidence=D(confidence)))


@pytest.mark.parametrize("confidence", ["0", "0.5", "1"])
def test_confidence_inside_unit_interval_is_accepted(confidence: str) -> None:
    assert validate_observation(make_observation(confidence=D(confidence)))


def test_absent_confidence_is_accepted() -> None:
    assert validate_observation(make_observation(confidence=None))


def test_errors_are_value_errors() -> None:
    assert issubclass(UnknownObservationDomainError, ValueError)
    assert issubclass(InvalidObservationError, ValueError)


# --- sorting and determinism -------------------------------------------------------


def test_validate_observations_sorts() -> None:
    """No downstream component may depend on caller ordering."""
    unsorted = (
        make_observation(subject="z"),
        make_observation(subject="a"),
        make_observation(subject="m"),
    )
    result = validate_observations(unsorted)
    assert [o.subject for o in result] == ["a", "m", "z"]


def test_validate_observations_is_input_order_independent() -> None:
    observations = (
        make_observation(subject="a"),
        make_observation(subject="b"),
    )
    assert validate_observations(observations) == validate_observations(
        tuple(reversed(observations))
    )


def test_validate_observations_rejects_the_whole_batch() -> None:
    """One bad observation fails the batch rather than being dropped."""
    with pytest.raises(InvalidObservationError):
        validate_observations((make_observation(), make_observation(subject="")))


def test_validate_observations_handles_empty() -> None:
    assert validate_observations(()) == ()


def test_observation_sorts_by_domain_then_subject() -> None:
    first = make_observation(domain="asset", subject="z")
    second = make_observation(domain="feature", subject="a")
    assert sorted((second, first)) == [first, second]


def test_observation_is_frozen() -> None:
    observation = make_observation()
    with pytest.raises(AttributeError):
        observation.subject = "other"  # type: ignore[misc]


def test_observation_never_reads_a_clock() -> None:
    """`observed_at` is always caller-supplied."""
    at = datetime(2030, 1, 1, tzinfo=UTC)
    assert (
        MarketObservation(domain="feature", subject="s", observed_at=at).observed_at
        == at
    )


# --- accessors ---------------------------------------------------------------------


@pytest.mark.parametrize("domain", _DOMAINS)
def test_observations_in_domain_filters(domain: ObservationDomain) -> None:
    observations = tuple(make_observation(domain=d, subject=d) for d in _DOMAINS)
    result = observations_in_domain(observations, domain=domain)
    assert all(o.domain == domain for o in result)
    assert len(result) == 1


def test_observations_in_domain_is_empty_when_absent() -> None:
    observations = (make_observation(domain="feature"),)
    assert observations_in_domain(observations, domain="options") == ()


def test_subjects_in_domain_is_sorted_and_unique() -> None:
    observations = (
        make_observation(subject="z"),
        make_observation(subject="a"),
        make_observation(subject="a"),
    )
    assert subjects_in_domain(observations, domain="feature") == ("a", "z")


def test_subjects_in_domain_ignores_other_domains() -> None:
    observations = (
        make_observation(domain="feature", subject="f"),
        make_observation(domain="options", subject="o"),
    )
    assert subjects_in_domain(observations, domain="feature") == ("f",)


def test_assets_referenced_is_sorted_and_unique() -> None:
    observations = (
        make_observation(asset="ETH/USD"),
        make_observation(asset="BTC/USD"),
        make_observation(asset="BTC/USD"),
    )
    assert assets_referenced(observations) == ("BTC/USD", "ETH/USD")


def test_assets_referenced_skips_none() -> None:
    observations = (make_observation(asset=None), make_observation(asset="BTC/USD"))
    assert assets_referenced(observations) == ("BTC/USD",)


def test_assets_referenced_is_empty_when_none_present() -> None:
    assert assets_referenced((make_observation(asset=None),)) == ()


def test_regimes_referenced_is_sorted_and_unique() -> None:
    observations = (
        make_observation(regime="ranging"),
        make_observation(regime="trending"),
        make_observation(regime="trending"),
    )
    assert regimes_referenced(observations) == ("ranging", "trending")


def test_regimes_referenced_skips_none() -> None:
    assert regimes_referenced((make_observation(regime=None),)) == ()


def test_sources_referenced_is_sorted_and_unique() -> None:
    """Which data sources contributed -- one of the five questions every
    hypothesis must answer."""
    observations = (
        make_observation(source="options_chain"),
        make_observation(source="feature_store"),
        make_observation(source="feature_store"),
    )
    assert sources_referenced(observations) == ("feature_store", "options_chain")


def test_sources_referenced_defaults_to_caller() -> None:
    observation = MarketObservation(domain="feature", subject="s", observed_at=NOW)
    assert sources_referenced((observation,)) == ("caller",)


@pytest.mark.parametrize("count", [0, 1, 2, 5, 20])
def test_accessors_scale(count: int) -> None:
    observations = tuple(
        make_observation(subject=f"s{index}") for index in range(count)
    )
    assert len(subjects_in_domain(observations, domain="feature")) == count
