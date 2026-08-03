"""`ExplanationRenderer` (`docs/80` §22, ADR-0064) -- "depend only on
Protocol interfaces wherever practical" (the milestone's own words),
for turning an `Explanation` into caller-facing text. Kept as its own
Protocol, distinct from `Explanation` itself (`explanation.py`), the
same separation `knowledge_graph_engine.store.GraphStore` drew from
`graph.Graph`: rendering is a presentation concern, not part of the
value `Explanation` itself represents.
"""

from dataclasses import dataclass
from typing import Protocol

from aurum_core.causal_reasoning.explanation import Explanation


class ExplanationRenderer(Protocol):
    """What any caller wanting rendered text is allowed to depend on.
    `PlainTextExplanationRenderer` below is the only implementation
    this package ships, but nothing requires it to be the only one
    that will ever exist -- a future caller could render Markdown or
    JSON without this package changing at all."""

    def render(self, explanation: Explanation) -> str:
        """A deterministic, human-readable rendering of `explanation`
        -- the same `Explanation` value always renders to the same
        string."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PlainTextExplanationRenderer:
    """The concrete, stateless `ExplanationRenderer` this package
    ships: a narrative paragraph, the step-by-step reasoning trace,
    supporting assumptions, the causal chain, intervention history (if
    any), and the full sorted list of affected entities."""

    def render(self, explanation: Explanation) -> str:
        lines = [explanation.narrative, "", "Reasoning trace:"]
        lines.extend(f"  - {line}" for line in explanation.reasoning_trace)

        if explanation.supporting_assumptions:
            lines.append("Supporting assumptions:")
            lines.extend(
                f"  - {assumption.id}: {assumption.description}"
                for assumption in explanation.supporting_assumptions
            )

        if explanation.causal_chain:
            lines.append("Causal chain:")
            lines.extend(
                f"  - {relation.cause.label} -> {relation.effect.label} ({relation.mechanism})"
                for relation in explanation.causal_chain
            )

        if explanation.intervention_history:
            lines.append("Intervention history:")
            lines.extend(
                f"  - {intervention.id} ({intervention.kind}): {intervention.description}"
                for intervention in explanation.intervention_history
            )

        lines.append(f"Affected entities: {', '.join(explanation.affected_entities)}")
        return "\n".join(lines)


def build_plain_text_renderer() -> PlainTextExplanationRenderer:
    """`docs/80` §22. The one constructor every caller should use."""
    return PlainTextExplanationRenderer()
