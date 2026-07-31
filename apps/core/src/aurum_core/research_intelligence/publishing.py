"""Publishing (`docs/76` §14, ADR-0060) -- immutable research
opportunity artefacts, and an adapter into Hypothesis Generation.

**"Research Intelligence must never mutate downstream systems"** is
read the same way `validation_intelligence.publishing` already read
"publish evidence to the Edge Intelligence Engine": `hypothesis_
generation`, `knowledge_graph` and "Research Factory UI" are named as
*consumers*, and none of them is modified by this milestone. Publishing
here means constructing an immutable `PublishedResearchOpportunity` --
there is nothing to write into any of the three.

**`to_market_observation` is a one-directional adapter, not an
integration.** `hypothesis_generation.observations.MarketObservation`
is exactly the shape the pipeline diagram's "Research Opportunities are
inputs to Hypothesis Generation" implies a consumer would need, and it
already accepts arbitrary caller-supplied facts (`source: str =
"caller"`). Importing it here creates no cycle: `hypothesis_generation`
does not import `research_intelligence`, and nothing requires it to --
a future milestone wiring the two together end-to-end can use this
function unchanged.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.hypothesis_generation import (
    MarketObservation,
    ObservationDomain,
    validate_observation,
)
from aurum_core.research_intelligence.identifiers import derive_publication_id
from aurum_core.research_intelligence.opportunities import (
    ResearchOpportunity,
    SourceKind,
)
from aurum_core.research_intelligence.ranking import RankedOpportunity

_DEFAULT_DOMAIN_BY_SOURCE: dict[SourceKind, ObservationDomain] = {
    "pattern": "feature",
    "relationship": "asset",
    "regime": "regime",
    "anomaly": "volatility",
    "feature": "feature",
    "external_research": "sentiment",
}
"""A fixed, disclosed best-effort mapping onto `hypothesis_generation`'s
own eight closed domains -- imperfect for `anomaly`/`external_research`
(neither maps exactly), which is why `to_market_observation` always
accepts an explicit `domain` override rather than silently trusting
this table alone."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class PublishedResearchOpportunity:
    """One immutable published artefact. `order=True` sorts by
    `(opportunity.source_kind, opportunity.title, publication_id)`."""

    opportunity: ResearchOpportunity
    publication_id: str
    published_at: datetime


def publish_research_opportunity(
    ranked: RankedOpportunity, *, published_at: datetime
) -> PublishedResearchOpportunity:
    """`docs/76` §14. `published_at` is caller-supplied, never a clock
    read (this package's own Determinism section)."""
    return PublishedResearchOpportunity(
        opportunity=ranked.opportunity,
        publication_id=derive_publication_id(
            opportunity_id=ranked.opportunity.opportunity_id,
            published_at=published_at.isoformat(),
        ),
        published_at=published_at,
    )


def publish_research_opportunities(
    ranked: tuple[RankedOpportunity, ...], *, published_at: datetime
) -> tuple[PublishedResearchOpportunity, ...]:
    """`docs/76` §14. Every ranked opportunity, published at the same
    instant, sorted."""
    return tuple(
        sorted(
            publish_research_opportunity(r, published_at=published_at) for r in ranked
        )
    )


def to_market_observation(
    opportunity: ResearchOpportunity,
    *,
    observed_at: datetime | None = None,
    domain: ObservationDomain | None = None,
) -> MarketObservation:
    """`docs/76` §14. Converts one opportunity into `hypothesis_
    generation`'s own input shape -- validated before being returned, so
    this function never hands a caller a structurally invalid
    observation (the same "never publish something broken" discipline
    `feature_mining.engine` follows for a partial feature set).

    `observed_at` defaults to `opportunity.window_end`, falling back to
    `opportunity.generated_at` when the opportunity carries no window
    (an `external_research` concept, for instance).
    """
    resolved_domain = domain or _DEFAULT_DOMAIN_BY_SOURCE[opportunity.source_kind]
    resolved_observed_at = (
        observed_at or opportunity.window_end or opportunity.generated_at
    )
    return validate_observation(
        MarketObservation(
            domain=resolved_domain,
            subject=opportunity.title,
            observed_at=resolved_observed_at,
            confidence=opportunity.confidence,
            source=f"research_intelligence:{opportunity.source_kind}",
            detail=opportunity.description,
        )
    )
