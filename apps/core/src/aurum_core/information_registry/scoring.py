"""Turning measured properties into an ex-ante queue.

Every input is a measurement — a row count, a history length, a coverage
count, a grep result. Nothing here encodes a belief about which data
contains alpha, because M105 established what such beliefs are worth: 145
candidates whose priors were all "plausible", 143 dead.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.information_registry.models import (
    InformationAssessment,
    InformationRegistryError,
    InformationSource,
    ResolutionPath,
)

REFERENCE_HISTORY_DAYS = 3650
"""[RESEARCH DEFAULT — UNVALIDATED] Ten years, the point at which history
length stops adding to the availability score. A round number, disclosed."""

REFERENCE_ROWS = 1_000_000
"""[RESEARCH DEFAULT — UNVALIDATED] Row count at which quality saturates."""

REFERENCE_COVERAGE = 100
"""[RESEARCH DEFAULT — UNVALIDATED] Instrument count at which coverage
saturates."""


def _capped(value: Decimal, ceiling: Decimal) -> Decimal:
    if ceiling <= 0:
        raise InformationRegistryError("ceiling must be positive")
    return min(value / ceiling, Decimal(1))


def assess(
    source: InformationSource,
    *,
    referenced_in_repo: bool,
    resolution: ResolutionPath | None,
    independent_of_price: bool,
    observations_per_year: int,
) -> InformationAssessment:
    """Score one source from what was measured about it.

    `independent_of_price` is the discriminating input. M105 exhausted what
    daily OHLC contains, so a source derived from that same series scores
    zero for forecast value however clean it is — it is `SYNTHETIC`, and
    the census already measured what synthetic information is worth.
    """
    if observations_per_year < 0:
        raise InformationRegistryError("observations_per_year must not be negative")

    novelty = Decimal(0) if referenced_in_repo else Decimal(1)

    availability = Decimal(0)
    if source.verified:
        availability += Decimal("0.5")
        availability += _capped(
            Decimal(source.history_days), Decimal(REFERENCE_HISTORY_DAYS)
        ) * Decimal("0.3")
        availability += _capped(
            Decimal(source.coverage), Decimal(REFERENCE_COVERAGE)
        ) * Decimal("0.2")

    quality = _capped(Decimal(source.rows), Decimal(REFERENCE_ROWS)) * Decimal(
        "0.6"
    ) + _capped(
        Decimal(source.history_days), Decimal(REFERENCE_HISTORY_DAYS)
    ) * Decimal(
        "0.4"
    )

    # A prior, and only a prior.
    forecast_value = Decimal(0)
    if resolution is not None:
        forecast_value += Decimal("0.5")
    if independent_of_price:
        forecast_value += Decimal("0.5")

    # How fast a first verdict is reachable: an annual series needs decades
    # to accumulate a testable sample; a daily one is testable now.
    effective = min(observations_per_year, 252)
    validation_speed = _capped(Decimal(effective), Decimal(252))

    cost = Decimal(0) if source.verified else Decimal(1)

    return InformationAssessment(
        source_id=source.source_id,
        novelty_score=novelty,
        availability_score=availability,
        quality_score=quality,
        forecast_value_score=forecast_value,
        implementation_cost=cost,
        validation_speed=validation_speed,
    )


def rank(assessments: list[InformationAssessment]) -> tuple[InformationAssessment, ...]:
    """Highest priority score first, ties broken by source id for replay."""
    ordered = sorted(assessments, key=lambda a: (-a.priority_score, a.source_id))
    return tuple(
        InformationAssessment(
            source_id=a.source_id,
            novelty_score=a.novelty_score,
            availability_score=a.availability_score,
            quality_score=a.quality_score,
            forecast_value_score=a.forecast_value_score,
            implementation_cost=a.implementation_cost,
            validation_speed=a.validation_speed,
            priority_rank=i + 1,
        )
        for i, a in enumerate(ordered)
    )
