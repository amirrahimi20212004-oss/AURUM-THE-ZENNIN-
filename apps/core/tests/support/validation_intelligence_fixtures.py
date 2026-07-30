"""Shared observation/hypothesis constructors for
`validation_intelligence` unit tests.

Every input this package consumes is a caller-supplied frozen
dataclass -- a `CandidateHypothesis` (`hypothesis_generation`) plus the
`MarketObservation`s it rests on -- so the whole test suite runs
without a database, mirroring `hypothesis_generation`'s own "all tests
remain pure" precedent.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.observations import (
    MarketObservation,
    ObservationDirection,
    ObservationDomain,
)

D = Decimal
NOW = datetime(2026, 1, 1, tzinfo=UTC)
_DEFAULT_CONFIDENCE = D("0.6")

__all__ = [
    "NOW",
    "D",
    "make_hypothesis",
    "make_observation",
    "make_series",
]


def make_observation(
    *,
    index: int = 0,
    domain: ObservationDomain = "feature",
    subject: str = "feature_a",
    magnitude: Decimal | None,
    regime: str | None = "trending",
    asset: str | None = "BTC/USD",
    source: str = "feature_store",
) -> MarketObservation:
    direction: ObservationDirection
    if magnitude is None:
        direction = "unknown"
    elif magnitude > 0:
        direction = "strengthening"
    elif magnitude < 0:
        direction = "weakening"
    else:
        direction = "stable"
    return MarketObservation(
        domain=domain,
        subject=subject,
        observed_at=NOW + timedelta(days=index),
        direction=direction,
        magnitude=magnitude,
        regime=regime,
        asset=asset,
        source=source,
    )


def make_series(
    magnitudes: list[str | None], *, start_index: int = 0, **kwargs: object
) -> tuple[MarketObservation, ...]:
    """One observation per magnitude, chronologically ordered."""
    return tuple(
        make_observation(
            index=start_index + i,
            magnitude=D(m) if m is not None else None,
            **kwargs,  # type: ignore[arg-type]
        )
        for i, m in enumerate(magnitudes)
    )


def make_hypothesis(
    *,
    hypothesis_id: str = "hyp-test",
    expected_direction: str = "long",
    expected_holding_period: str = "swing",
    confidence: Decimal = _DEFAULT_CONFIDENCE,
    affected_assets: tuple[str, ...] = ("BTC/USD",),
    originating_features: tuple[str, ...] = ("feature_a",),
    data_sources: tuple[str, ...] = ("feature_store",),
    supporting_observations: tuple[str, ...] = (),
) -> CandidateHypothesis:
    return CandidateHypothesis(
        title=f"{hypothesis_id} title",
        expected_direction=expected_direction,  # type: ignore[arg-type]
        hypothesis_id=hypothesis_id,
        description="a test hypothesis",
        supporting_observations=supporting_observations,
        originating_features=originating_features,
        affected_assets=affected_assets,
        expected_holding_period=expected_holding_period,  # type: ignore[arg-type]
        confidence=confidence,
        generation_reason="generated for a test with observation(s) and domain(s)",
        source_relationship_id="rel-test",
        data_sources=data_sources,
        assumptions=("assumption one", "assumption two", "assumption three"),
        invalidation_conditions=(
            "invalidation one",
            "invalidation two",
            "invalidation three",
        ),
    )
