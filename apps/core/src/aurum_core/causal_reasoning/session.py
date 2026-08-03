"""`ReasoningSession` (`docs/80` §18, ADR-0064) -- ties a `CausalModel`
together with a `ReasoningContext` and the running history of
`Intervention`s actually applied to it, so that `explanation.
generate_explanation`'s own `intervention_history` field (left as a
caller-supplied argument specifically for this purpose -- a bare
`CausalModel` carries no history of its own) has a real, natural
source. Every operation returns a *new* session; the same immutable,
copy-on-write discipline every mutator in this package follows.

Also defines the `ReasoningSource` Protocol -- "depend only on Protocol
interfaces wherever practical" (the milestone's own words), for the
richer case of "give me the current `ReasoningSession`," as opposed to
`store.CausalStore`'s narrower "give me the current `CausalModel`."
Co-located with `ReasoningSession` rather than split into its own
file, the same layering choice `symbolic_reasoning.knowledge_base`
made for `KnowledgeSource` (Milestone 60): a thin, single-method
Protocol does not need a module that exists only to be imported by
everything else and imports nothing back.
"""

from dataclasses import dataclass
from typing import Protocol

from aurum_core.causal_reasoning.context import ReasoningContext
from aurum_core.causal_reasoning.explanation import Explanation, generate_explanation
from aurum_core.causal_reasoning.interventions import Intervention, apply_intervention
from aurum_core.causal_reasoning.model import CausalModel


class InvalidReasoningSessionError(ValueError):
    """Raised when a caller-supplied `ReasoningSession` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ReasoningSession:
    """One ongoing reasoning session: `model` is the current
    (possibly already-intervened-upon) `CausalModel`, `context` its
    active `ReasoningContext`, `intervention_history` every
    `Intervention` applied so far, oldest first."""

    id: str
    model: CausalModel
    context: ReasoningContext
    intervention_history: tuple[Intervention, ...] = ()

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidReasoningSessionError("ReasoningSession id must not be empty")


def build_reasoning_session(
    *, id: str, model: CausalModel, context: ReasoningContext
) -> ReasoningSession:
    """`docs/80` §18. The one constructor every caller should use --
    always starts with an empty `intervention_history`."""
    return ReasoningSession(id=id, model=model, context=context)


def apply_intervention_to_session(
    session: ReasoningSession, intervention: Intervention
) -> ReasoningSession:
    """`docs/80` §18. Applies `intervention` to `session.model` (via
    `interventions.apply_intervention`) and returns a *new* session
    with the updated model and `intervention` appended to
    `intervention_history`. `session` itself is untouched."""
    new_model = apply_intervention(session.model, intervention)
    return ReasoningSession(
        id=session.id,
        model=new_model,
        context=session.context,
        intervention_history=(*session.intervention_history, intervention),
    )


def explain_in_session(session: ReasoningSession, entity_id: str) -> Explanation:
    """`docs/80` §18. Generates the `Explanation` for `entity_id`
    against `session.model`, carrying `session.intervention_history`
    along -- so the resulting `Explanation.intervention_history`
    reflects every modification this session has actually applied so
    far, not just the current, already-modified model in isolation."""
    return generate_explanation(
        session.model, entity_id, intervention_history=session.intervention_history
    )


class ReasoningSource(Protocol):
    """What a caller wanting to run a reasoning operation is allowed
    to depend on: the current `ReasoningSession`. `SingleSessionSource`
    below is the only implementation this package ships, but nothing
    requires it to be the only one that will ever exist."""

    def current_session(self) -> ReasoningSession:
        """The session currently held."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SingleSessionSource:
    """The concrete, immutable `ReasoningSource` -- wraps one
    `ReasoningSession`. `with_session` returns a *new*
    `SingleSessionSource`, `self` untouched -- the pattern a caller
    uses to thread state forward after `engine.CausalEngine.apply`
    returns an updated session (`CausalEngine` itself holds no
    mutable state, so this is the caller's own responsibility)."""

    session: ReasoningSession

    def current_session(self) -> ReasoningSession:
        return self.session

    def with_session(self, session: ReasoningSession) -> "SingleSessionSource":
        """`docs/80` §18. A new `SingleSessionSource` holding
        `session` -- `self` is untouched."""
        return SingleSessionSource(session=session)


def build_single_session_source(session: ReasoningSession) -> SingleSessionSource:
    """`docs/80` §18. The one constructor every caller should use."""
    return SingleSessionSource(session=session)
