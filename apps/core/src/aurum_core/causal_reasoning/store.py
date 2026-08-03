"""`CausalStore` (`docs/80` §21, ADR-0064) -- "depend only on Protocol
interfaces wherever practical" (the milestone's own words), for the
narrow case of "give me the current `CausalModel`," independent of any
reasoning context, session, or history. `session.ReasoningSource` is
the richer sibling Protocol for callers that need a full
`ReasoningSession` instead -- kept separate rather than folded into
one Protocol so a caller that only ever needs a bare model (e.g. an
adapter, or a one-off algorithm invocation) is never forced to depend
on session/context machinery it does not use.
"""

from dataclasses import dataclass
from typing import Protocol

from aurum_core.causal_reasoning.model import CausalModel


class CausalStore(Protocol):
    """What any consumer of causal-model storage is allowed to depend
    on: the current `CausalModel`. `CausalModelStore` below is the
    only implementation this package ships, but nothing requires it to
    be the only one that will ever exist."""

    def current_model(self) -> CausalModel:
        """The model currently held."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CausalModelStore:
    """The concrete, immutable `CausalStore` -- wraps one
    `CausalModel`. `with_model` returns a *new* `CausalModelStore`,
    `self` untouched, the same immutability discipline every other
    mutator in this package follows."""

    model: CausalModel

    def current_model(self) -> CausalModel:
        return self.model

    def with_model(self, model: CausalModel) -> "CausalModelStore":
        """`docs/80` §21. A new `CausalModelStore` holding `model` --
        `self` is untouched."""
        return CausalModelStore(model=model)


def build_causal_model_store(model: CausalModel) -> CausalModelStore:
    """`docs/80` §21. The one constructor every caller should use."""
    return CausalModelStore(model=model)
