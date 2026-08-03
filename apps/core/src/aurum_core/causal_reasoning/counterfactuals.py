"""`Counterfactual`/`CounterfactualScenario`/`counterfactual_evaluation`
(`docs/80` §13, ADR-0064) -- deterministic, structural "what if"
reasoning: "If X were removed...", "If Y were added...", "If
assumption A changed..." (the milestone's own examples), **without
ever assigning a probability**. The engine reports only structural
consequences: which entities become newly unreachable, newly
reachable, or stay reachable, comparing `impact.ImpactAnalysis` before
and after the hypothetical change -- never a likelihood, never a
magnitude.

Shares its own shape with `interventions.Intervention` (both validated
by `interventions.validate_modification_shape`), but a `Counterfactual`
is evaluated read-only: the model it is checked against is never
mutated, and a `Counterfactual` never becomes part of a
`ReasoningSession`'s own committed "intervention history" the way an
applied `Intervention` does.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.entities import Cause
from aurum_core.causal_reasoning.impact import ImpactAnalysis, impact_analysis
from aurum_core.causal_reasoning.interventions import (
    Intervention,
    apply_intervention,
    validate_modification_shape,
)
from aurum_core.causal_reasoning.model import CausalModel
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import CausalRelation


class InvalidCounterfactualError(ValueError):
    """Raised when a caller-supplied `Counterfactual` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Counterfactual:
    """One hypothetical modification -- see `interventions.
    Intervention`'s own docstring for the exact field shape this
    mirrors; `interventions.KNOWN_MODIFICATION_KINDS` documents the
    five recognised `kind` values."""

    id: str
    kind: str
    description: str
    target_id: str | None = None
    new_entity: Cause | None = None
    new_relation: CausalRelation | None = None

    def __post_init__(self) -> None:
        validate_modification_shape(
            type_name="Counterfactual",
            id=self.id,
            kind=self.kind,
            description=self.description,
            target_id=self.target_id,
            new_entity=self.new_entity,
            new_relation=self.new_relation,
            error_type=InvalidCounterfactualError,
        )


def counterfactual_sort_key(counterfactual: Counterfactual) -> str:
    """`docs/80` §13. The canonical order `Counterfactual` sequences
    are iterated in -- `id`, the one field always populated."""
    return counterfactual.id


def build_counterfactual(
    *,
    id: str,
    kind: str,
    description: str,
    target_id: str | None = None,
    new_entity: Cause | None = None,
    new_relation: CausalRelation | None = None,
) -> Counterfactual:
    """`docs/80` §13. The one constructor every caller should use."""
    return Counterfactual(
        id=id,
        kind=kind,
        description=description,
        target_id=target_id,
        new_entity=new_entity,
        new_relation=new_relation,
    )


def _as_intervention(counterfactual: Counterfactual) -> Intervention:
    """Internal only: reuses `interventions.apply_intervention`'s own
    logic by converting the (already-validated, identically-shaped)
    `Counterfactual` into an equivalent `Intervention` -- never
    exposed, never itself applied to any model a caller can observe."""
    return Intervention(
        id=counterfactual.id,
        kind=counterfactual.kind,
        description=counterfactual.description,
        target_id=counterfactual.target_id,
        new_entity=counterfactual.new_entity,
        new_relation=counterfactual.new_relation,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class CounterfactualScenario:
    """The evaluated answer to one `Counterfactual`, observed from
    `observe_from_id`'s own forward impact: `impact_before`/
    `impact_after` are that entity's `ImpactAnalysis` against the
    original and hypothetically-modified model respectively (an empty
    `ImpactAnalysis` if `observe_from_id` itself no longer exists after
    the change). `newly_unreachable_ids`/`newly_reachable_ids`/
    `still_reachable_ids` partition the two `affected_ids` sets --
    structural consequences only, never a probability."""

    counterfactual: Counterfactual
    observe_from_id: str
    impact_before: ImpactAnalysis
    impact_after: ImpactAnalysis
    newly_unreachable_ids: tuple[str, ...]
    newly_reachable_ids: tuple[str, ...]
    still_reachable_ids: tuple[str, ...]


def counterfactual_evaluation(
    model: CausalModel, counterfactual: Counterfactual, observe_from_id: str
) -> CounterfactualScenario:
    """`docs/80` §13. "Counterfactual evaluation": applies
    `counterfactual` to a *copy* of `model` (via `interventions.
    apply_intervention` on an equivalent `Intervention`) and compares
    `observe_from_id`'s own forward impact before and after. `model`
    itself is never mutated -- a `Counterfactual` is read-only by
    definition."""
    if not model.has_entity(observe_from_id):
        raise UnknownEntityError(f"model has no entity {observe_from_id!r}")

    modified_model = apply_intervention(model, _as_intervention(counterfactual))

    impact_before = impact_analysis(model, observe_from_id)
    if modified_model.has_entity(observe_from_id):
        impact_after = impact_analysis(modified_model, observe_from_id)
    else:
        impact_after = ImpactAnalysis(
            source_id=observe_from_id, affected_ids=(), influences=()
        )

    before_ids = set(impact_before.affected_ids)
    after_ids = set(impact_after.affected_ids)
    return CounterfactualScenario(
        counterfactual=counterfactual,
        observe_from_id=observe_from_id,
        impact_before=impact_before,
        impact_after=impact_after,
        newly_unreachable_ids=tuple(sorted(before_ids - after_ids)),
        newly_reachable_ids=tuple(sorted(after_ids - before_ids)),
        still_reachable_ids=tuple(sorted(before_ids & after_ids)),
    )
