"""The observation vocabulary (`docs/74` §4, ADR-0058) -- the inputs
every generated hypothesis is ultimately traced back to.

**Observations are caller-supplied, never fetched.** This module reaches
into no data source of its own. That is the same "explicit input, never
autonomously fetched" discipline `edge.observations`, `operator
.daily_planning.facts` and `operator.daily_briefing` already established
(ADR-0018/ADR-0055/ADR-0056), and here it carries extra weight: an
engine that both *chose* its evidence and *drew conclusions from it*
could quietly select the evidence that supported the conclusion it
reached. Separating the two means the caller's selection is auditable
independently of the reasoning applied to it.

The eight domains are exactly the eight Milestone 56's own Pattern
Discovery section names -- none invented, none omitted.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, get_args

ObservationDomain = Literal[
    "feature",
    "asset",
    "regime",
    "volatility",
    "macro_event",
    "sentiment",
    "on_chain",
    "options",
]
ALL_OBSERVATION_DOMAINS: frozenset[str] = frozenset(get_args(ObservationDomain))

ObservationDirection = Literal["strengthening", "weakening", "stable", "unknown"]
ALL_OBSERVATION_DIRECTIONS: frozenset[str] = frozenset(get_args(ObservationDirection))

DOMAIN_ORDER: tuple[ObservationDomain, ...] = (
    "feature",
    "asset",
    "regime",
    "volatility",
    "macro_event",
    "sentiment",
    "on_chain",
    "options",
)
"""The fixed order every grouped output iterates in. Iterating
`ALL_OBSERVATION_DOMAINS` (a `frozenset`) instead would be
nondeterministic, which the milestone prohibits outright."""


class UnknownObservationDomainError(ValueError):
    """Raised when an observation declares a domain outside
    `ALL_OBSERVATION_DOMAINS` -- never silently coerced, since a
    misfiled observation would then contribute to a pattern it has no
    business in."""


class InvalidObservationError(ValueError):
    """Raised when an observation is internally inconsistent -- an empty
    subject, or a confidence outside `[0, 1]`."""


_MIN_CONFIDENCE = Decimal("0")
_MAX_CONFIDENCE = Decimal("1")


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class MarketObservation:
    """One recorded fact about the market, from one domain.

    `order=True` so observations sort by `(domain, subject, observed_at)`
    without a key function -- the sort that keeps every downstream
    grouping deterministic.

    `observed_at` is the instant the *observation* refers to, supplied by
    the caller. Nothing in this package reads a clock (milestone
    Determinism section).
    """

    domain: ObservationDomain
    subject: str
    observed_at: datetime
    direction: ObservationDirection = "unknown"
    magnitude: Decimal | None = None
    confidence: Decimal | None = None
    asset: str | None = None
    regime: str | None = None
    source: str = "caller"
    detail: str = ""


def validate_observation(observation: MarketObservation) -> MarketObservation:
    """`docs/74` §4. Raises rather than repairing -- a silently coerced
    observation would corrupt every pattern built over it."""
    if observation.domain not in ALL_OBSERVATION_DOMAINS:
        raise UnknownObservationDomainError(
            f"unknown observation domain {observation.domain!r}; known domains: "
            f"{', '.join(sorted(ALL_OBSERVATION_DOMAINS))}"
        )
    if not observation.subject:
        raise InvalidObservationError("observation subject must not be empty")
    confidence = observation.confidence
    if confidence is not None and not (
        _MIN_CONFIDENCE <= confidence <= _MAX_CONFIDENCE
    ):
        raise InvalidObservationError(
            f"observation confidence {confidence} is outside [0, 1]"
        )
    return observation


def validate_observations(
    observations: tuple[MarketObservation, ...],
) -> tuple[MarketObservation, ...]:
    """`docs/74` §4. Validates every observation, then returns them
    **sorted** -- so no downstream component depends on the order the
    caller happened to supply."""
    return tuple(sorted(validate_observation(o) for o in observations))


def observations_in_domain(
    observations: tuple[MarketObservation, ...], *, domain: ObservationDomain
) -> tuple[MarketObservation, ...]:
    """`docs/74` §4. Already sorted, since the input is."""
    return tuple(o for o in observations if o.domain == domain)


def subjects_in_domain(
    observations: tuple[MarketObservation, ...], *, domain: ObservationDomain
) -> tuple[str, ...]:
    """`docs/74` §4. Distinct subjects, sorted -- a `set` is built for
    deduplication but never iterated directly."""
    return tuple(sorted({o.subject for o in observations if o.domain == domain}))


def assets_referenced(observations: tuple[MarketObservation, ...]) -> tuple[str, ...]:
    """`docs/74` §4. Every asset any observation names, sorted."""
    return tuple(sorted({o.asset for o in observations if o.asset is not None}))


def regimes_referenced(observations: tuple[MarketObservation, ...]) -> tuple[str, ...]:
    """`docs/74` §4."""
    return tuple(sorted({o.regime for o in observations if o.regime is not None}))


def sources_referenced(observations: tuple[MarketObservation, ...]) -> tuple[str, ...]:
    """`docs/74` §7. Which data sources contributed -- one of the five
    questions every hypothesis must answer."""
    return tuple(sorted({o.source for o in observations}))
