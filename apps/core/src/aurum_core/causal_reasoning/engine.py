"""`CausalEngine` (`docs/80` §23, ADR-0064) -- the top-level façade
this package exposes. Depends only on `session.ReasoningSource` (never
a concrete session-storage type) -- "depend only on Protocol
interfaces wherever practical" (the milestone's own words), read
literally at the package's own outermost boundary.

`CausalEngine` itself holds no mutable state: `apply`/`evaluate_
counterfactual` each read `source.current_session()` fresh and return
a *new* value (a `ReasoningSession` or a `CounterfactualScenario`)
rather than mutating anything in place. Threading an updated session
forward (e.g. after `apply`) is the caller's own responsibility, via
`session.SingleSessionSource.with_session` or an equivalent `source`
implementation.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.counterfactuals import (
    Counterfactual,
    CounterfactualScenario,
    counterfactual_evaluation,
)
from aurum_core.causal_reasoning.explanation import Explanation
from aurum_core.causal_reasoning.impact import ImpactAnalysis, impact_analysis
from aurum_core.causal_reasoning.interventions import Intervention
from aurum_core.causal_reasoning.session import (
    ReasoningSession,
    ReasoningSource,
    apply_intervention_to_session,
    explain_in_session,
)
from aurum_core.causal_reasoning.trace import CausalTrace, causal_trace_reconstruction
from aurum_core.causal_reasoning.validation import (
    AssumptionValidationResult,
    validate_assumptions,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class CausalEngine:
    """The one entry point a caller outside this package should use.
    `source` is the only field -- a `ReasoningSource`, never a
    concrete session type."""

    source: ReasoningSource

    def explain(self, entity_id: str) -> Explanation:
        """`docs/80` §23. The full `Explanation` for `entity_id`,
        against the current session's model, carrying its
        `intervention_history` along."""
        return explain_in_session(self.source.current_session(), entity_id)

    def trace(self, source_id: str, target_id: str) -> CausalTrace | None:
        """`docs/80` §23. Point-to-point causal trace reconstruction
        between `source_id` and `target_id`, against the current
        session's model."""
        return causal_trace_reconstruction(
            self.source.current_session().model, source_id, target_id
        )

    def impact(self, entity_id: str) -> ImpactAnalysis:
        """`docs/80` §23. The full forward `ImpactAnalysis` of
        `entity_id`, against the current session's model."""
        return impact_analysis(self.source.current_session().model, entity_id)

    def apply(self, intervention: Intervention) -> ReasoningSession:
        """`docs/80` §23. Applies `intervention` to the current
        session, returning a *new* `ReasoningSession` -- `source`
        itself is not updated; the caller decides whether and how to
        make the new session the current one."""
        return apply_intervention_to_session(
            self.source.current_session(), intervention
        )

    def evaluate_counterfactual(
        self, counterfactual: Counterfactual, observe_from_id: str
    ) -> CounterfactualScenario:
        """`docs/80` §23. Read-only "what if" evaluation against the
        current session's model -- the session itself is never
        modified."""
        return counterfactual_evaluation(
            self.source.current_session().model, counterfactual, observe_from_id
        )

    def validate_assumptions(self) -> AssumptionValidationResult:
        """`docs/80` §23. Checks the current session's model against
        its own `ReasoningContext.active_assumption_ids`."""
        session = self.source.current_session()
        return validate_assumptions(
            session.model, session.context.active_assumption_ids
        )


def build_causal_engine(source: ReasoningSource) -> CausalEngine:
    """`docs/80` §23. The one constructor every caller should use."""
    return CausalEngine(source=source)
