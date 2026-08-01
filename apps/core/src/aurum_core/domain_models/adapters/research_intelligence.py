"""The Research Intelligence adapter (`docs/77` §13, ADR-0061) --
converts Research Intelligence (Milestone 58) observations into a
`DomainModel`'s own input shape, then evaluates it.

**A one-directional bridge, not an integration.** `research_
intelligence` does not import this package, and this package's only
integration point with it is this one file -- removing it would not
break `research_intelligence` in any way. Mirrors `research_
intelligence.publishing.to_market_observation`'s identical
one-directional-adapter shape into `hypothesis_generation`.

**Confidence is the one field bound, by explicit caller mapping, never
guessed.** A `ResearchOpportunity` carries no field that is
self-evidently "this domain model's variable X" -- titles are free
text, and fuzzy-matching them would be exactly the kind of silent
guess this platform's own Determinism/never-guess discipline forbids
throughout (`research_intelligence.publishing`'s own `_DEFAULT_DOMAIN_
BY_SOURCE` table is the nearest precedent, and even that is described
as "imperfect... always accepts an explicit override," never trusted
alone). `variable_bindings` therefore requires the caller to say
explicitly which `ResearchOpportunity.opportunity_id` feeds which
`Variable.identifier`; the only field extracted from the bound
opportunity is its own `confidence` (`Decimal`, `[0, 1]`) -- the one
numeric field every `ResearchOpportunity`, regardless of source kind,
is guaranteed to carry (`research_intelligence.opportunities
.ResearchOpportunity`).
"""

from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal

from aurum_core.domain_models.executor import DomainModelEvaluation, execute
from aurum_core.domain_models.model import DomainModel
from aurum_core.research_intelligence import ResearchOpportunity


class UnboundResearchOpportunityError(ValueError):
    """Raised when a `variable_bindings` entry names an
    `opportunity_id` that is not present in the supplied
    `opportunities` -- never silently skipped, since that would leave a
    domain model input unresolved for a reason invisible to the
    caller."""


def opportunities_to_inputs(
    opportunities: tuple[ResearchOpportunity, ...],
    *,
    variable_bindings: Mapping[str, str],
) -> dict[str, Decimal]:
    """`docs/77` §13. `variable_bindings` maps a `Variable.identifier`
    to the `opportunity_id` whose own `confidence` becomes that
    variable's input value."""
    opportunities_by_id = {o.opportunity_id: o for o in opportunities}
    inputs: dict[str, Decimal] = {}
    for variable_identifier, opportunity_id in variable_bindings.items():
        if opportunity_id not in opportunities_by_id:
            raise UnboundResearchOpportunityError(
                f"variable {variable_identifier!r} is bound to opportunity_id "
                f"{opportunity_id!r}, which is not present in the supplied "
                "opportunities"
            )
        inputs[variable_identifier] = opportunities_by_id[opportunity_id].confidence
    return inputs


def evaluate_domain_model_from_research(
    model: DomainModel,
    opportunities: tuple[ResearchOpportunity, ...],
    *,
    variable_bindings: Mapping[str, str],
    evaluated_at: datetime,
) -> DomainModelEvaluation:
    """`docs/77` §13. Consumes Research Intelligence observations,
    produces a `DomainModelEvaluation` -- the instruction's own
    Integration section, read literally. Composes
    `opportunities_to_inputs` and `executor.execute`; no computation is
    duplicated here."""
    inputs = opportunities_to_inputs(opportunities, variable_bindings=variable_bindings)
    return execute(model, inputs, evaluated_at=evaluated_at)
