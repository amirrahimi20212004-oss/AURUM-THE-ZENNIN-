"""Shared observation constructors for `hypothesis_generation` unit
tests.

The whole package is pure -- every input is a caller-supplied frozen
dataclass and nothing reads a database or a clock -- so every test in
this milestone runs without Postgres, which is what the instruction's
"All tests should remain pure" requires.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.hypothesis_generation.hypotheses import (
    CandidateHypothesis,
    generate_hypotheses,
)
from aurum_core.hypothesis_generation.observations import (
    MarketObservation,
    ObservationDirection,
    ObservationDomain,
)
from aurum_core.hypothesis_generation.patterns import discover_patterns
from aurum_core.hypothesis_generation.relationships import (
    CandidateRelationship,
    discover_relationships,
)

D = Decimal
NOW = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)

__all__ = [
    "NOW",
    "D",
    "make_diverging_observations",
    "make_hypotheses",
    "make_observation",
    "make_relationships",
    "make_repeated",
]


def make_observation(
    *,
    domain: ObservationDomain = "feature",
    subject: str = "feature_a",
    direction: ObservationDirection = "unknown",
    offset_hours: int = 0,
    asset: str | None = "BTC/USD",
    regime: str | None = None,
    source: str = "feature_store",
    magnitude: Decimal | None = None,
    confidence: Decimal | None = None,
    detail: str = "",
) -> MarketObservation:
    return MarketObservation(
        domain=domain,
        subject=subject,
        observed_at=NOW + timedelta(hours=offset_hours),
        direction=direction,
        magnitude=magnitude,
        confidence=confidence,
        asset=asset,
        regime=regime,
        source=source,
        detail=detail,
    )


def make_repeated(
    *,
    count: int = 2,
    domain: ObservationDomain = "feature",
    subject: str = "feature_a",
    direction: ObservationDirection = "strengthening",
    **kwargs: object,
) -> tuple[MarketObservation, ...]:
    """`count` observations of one subject -- the shape every pattern
    kind needs, since `MIN_SUPPORT` is 2."""
    return tuple(
        make_observation(
            domain=domain,
            subject=subject,
            direction=direction,
            offset_hours=index,
            **kwargs,  # type: ignore[arg-type]
        )
        for index in range(count)
    )


def make_diverging_observations(
    *,
    domain: ObservationDomain = "feature",
    strong_subject: str = "feature_a",
    weak_subject: str = "feature_b",
    count: int = 2,
) -> tuple[MarketObservation, ...]:
    """The milestone's own worked example: A strengthening while B
    weakens."""
    return make_repeated(
        count=count, domain=domain, subject=strong_subject, direction="strengthening"
    ) + make_repeated(
        count=count, domain=domain, subject=weak_subject, direction="weakening"
    )


def make_relationships(
    observations: tuple[MarketObservation, ...] | None = None,
) -> tuple[CandidateRelationship, ...]:
    resolved = (
        observations if observations is not None else make_diverging_observations()
    )
    return discover_relationships(discover_patterns(resolved), observations=resolved)


def make_hypotheses(
    observations: tuple[MarketObservation, ...] | None = None,
) -> tuple[CandidateHypothesis, ...]:
    resolved = (
        observations if observations is not None else make_diverging_observations()
    )
    return generate_hypotheses(make_relationships(resolved), observations=resolved)
