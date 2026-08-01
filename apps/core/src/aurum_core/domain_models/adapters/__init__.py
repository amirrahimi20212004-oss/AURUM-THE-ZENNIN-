"""One-directional bridges from upstream packages into
`aurum_core.domain_models`'s own input shape (`docs/77` §13,
ADR-0061). Each adapter module names exactly one upstream package;
none of them is imported back by the package it bridges from.
"""

from aurum_core.domain_models.adapters.research_intelligence import (
    UnboundResearchOpportunityError,
    evaluate_domain_model_from_research,
    opportunities_to_inputs,
)

__all__ = [
    "UnboundResearchOpportunityError",
    "evaluate_domain_model_from_research",
    "opportunities_to_inputs",
]
