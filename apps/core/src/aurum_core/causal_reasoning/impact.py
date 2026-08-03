"""`ImpactAnalysis`/`impact_analysis` (`docs/80` §12, ADR-0064) -- the
computed summary of "what does this entity affect": forward
propagation from one entity, packaged as a report. What `Counterfactual`
evaluation reports its own structural consequences through
(`counterfactuals.py`).
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.influence import Influence, forward_influence_tracing
from aurum_core.causal_reasoning.model import CausalModel


@dataclass(frozen=True, slots=True, kw_only=True)
class ImpactAnalysis:
    """The full forward consequence of `source_id`: every entity it
    transitively affects (`affected_ids`, sorted), each backed by its
    own `Influence` (with the actual path) in `influences`."""

    source_id: str
    affected_ids: tuple[str, ...]
    influences: tuple[Influence, ...]


def impact_analysis(model: CausalModel, source_id: str) -> ImpactAnalysis:
    """`docs/80` §12. "Impact analysis": builds the `ImpactAnalysis`
    for `source_id` -- a thin wrapper over `influence.
    forward_influence_tracing`, since "what does this affect" and
    "forward influence tracing" are the same underlying computation,
    framed for two different callers (a direct query vs. a
    counterfactual's own before/after comparison)."""
    influences = forward_influence_tracing(model, source_id)
    affected_ids = tuple(sorted(influence.target.id for influence in influences))
    return ImpactAnalysis(
        source_id=source_id, affected_ids=affected_ids, influences=influences
    )
