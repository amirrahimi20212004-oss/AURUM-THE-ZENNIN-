"""The Operator Explanation Layer (`docs/70` §8, ADR-0054). Every
recommendation supports four fixed questions -- Why? Why not? What
changed? What would invalidate this? -- each answered by a deterministic
Python f-string template over already-computed `OperatorFacts`, never a
language model. `evidence_ids` always names the concrete rows
(`allocation_id`, `opportunity_ranking_id`, `validation_study_id`,
`risk_review_id`, `decision_id`) the explanation is built from -- every
claim traces back to a real, reproducible provenance record, per the
instruction's own "Evidence before explanation" trust requirement.
"""

from dataclasses import dataclass

from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.portfolio.capital_allocation import (
    list_allocation_history_for_opportunity as _list_allocation_history_for_opportunity,
)
from aurum_core.portfolio.decision_authorization import (
    list_decision_history_for_allocation_set as _list_decision_history_for_allocation_set,
)

KNOWN_OPERATOR_EXPLANATION_TARGET_TYPES: frozenset[str] = frozenset(
    {"opportunity", "allocation_set", "risk_review", "decision"}
)


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorExplanation:
    target_type: str
    target_id: str
    why: str
    why_not: str | None
    what_changed: str
    what_would_invalidate: str
    evidence_ids: tuple[str, ...]


def explain_opportunity(
    facts: OperatorFacts, *, opportunity_id: str
) -> OperatorExplanation:
    """`docs/70` §8. Raises `LookupError` if `opportunity_id` is not
    among `facts.opportunities`."""
    if opportunity_id not in facts.opportunities:
        raise LookupError(f"no opportunity {opportunity_id!r} in these facts")

    allocation = next(
        (a for a in facts.allocations if a.opportunity_id == opportunity_id), None
    )
    ranking = facts.opportunity_rankings.get(opportunity_id)
    validation = facts.opportunity_validations.get(opportunity_id)

    if allocation is None:
        return OperatorExplanation(
            target_type="opportunity",
            target_id=opportunity_id,
            why=f"Opportunity {opportunity_id} is not part of the current allocation.",
            why_not=(
                "No allocation row exists for this opportunity in the current "
                "allocation set -- it was either never considered, or excluded by "
                "the allocation engine's own constraints."
            ),
            what_changed="Not applicable -- no allocation to compare against.",
            what_would_invalidate=(
                "A future allocation cycle would need to include this opportunity "
                "with a nonzero weight."
            ),
            evidence_ids=(),
        )

    evidence_ids = [allocation.allocation_id]
    why_parts = [
        f"Allocated at rank {allocation.rank} with normalized weight "
        f"{allocation.normalized_weight} (allocation score {allocation.allocation_score})."
    ]
    if ranking is not None:
        why_parts.append(
            f"Opportunity ranking {ranking.opportunity_ranking_id} scored "
            f"{ranking.overall_score} with confidence {ranking.confidence}."
        )
        evidence_ids.append(ranking.opportunity_ranking_id)
    if validation is not None:
        why_parts.append(
            f"Validation study {validation.validation_study_id} outcome: "
            f"{validation.outcome} -- {validation.reasoning}"
        )
        evidence_ids.append(validation.validation_study_id)
    why = " ".join(why_parts)

    why_not: str | None = None
    if validation is None:
        why_not = "No validation study exists for this opportunity."
    elif validation.outcome != "validated":
        why_not = (
            f"Validation outcome is {validation.outcome}, not fully validated: "
            f"{validation.reasoning}"
        )

    history = _list_allocation_history_for_opportunity(opportunity_id)
    if history:
        latest = history[-1]
        what_changed = (
            f"Weight moved from {latest.previous_weight} to {latest.new_weight} "
            f"(rank {latest.previous_rank} to {latest.new_rank}) as of allocation "
            f"set version {latest.new_allocation_set_version}."
        )
        evidence_ids.append(latest.allocation_history_id)
    else:
        what_changed = (
            "No prior allocation cycle recorded a weight for this opportunity yet."
        )

    what_would_invalidate = (
        "This recommendation would be invalidated if: the validation study is "
        "superseded by a rejected re-validation; the current risk review is "
        "superseded by a rejection or a new critical violation; or the current "
        "allocation set is superseded without this opportunity being re-included."
    )

    return OperatorExplanation(
        target_type="opportunity",
        target_id=opportunity_id,
        why=why,
        why_not=why_not,
        what_changed=what_changed,
        what_would_invalidate=what_would_invalidate,
        evidence_ids=tuple(evidence_ids),
    )


def explain_decision(facts: OperatorFacts) -> OperatorExplanation:
    """`docs/70` §8. `target_id` is the current allocation set's own id
    -- a Decision always targets exactly one `AllocationSet`."""
    if facts.allocation_set is None:
        return OperatorExplanation(
            target_type="decision",
            target_id="",
            why="No allocation set exists, so no decision could have been authorized.",
            why_not="There is nothing to authorize yet.",
            what_changed="Not applicable.",
            what_would_invalidate="A future allocation cycle would need to complete first.",
            evidence_ids=(),
        )

    target_id = facts.allocation_set.allocation_set_id
    if facts.decision is None:
        return OperatorExplanation(
            target_type="decision",
            target_id=target_id,
            why=f"No decision has been authorized for allocation set {target_id}.",
            why_not="Decision authorization has not yet run for this allocation set.",
            what_changed="Not applicable -- no decision history to compare.",
            what_would_invalidate="A decision would need to be registered and published.",
            evidence_ids=(),
        )

    evidence_ids = [facts.decision.decision_id]
    why = (
        f"Decision {facts.decision.decision_id} outcome: {facts.decision.outcome} -- "
        f"{facts.decision.reasoning}"
    )
    why_not = facts.decision.reasoning if facts.decision.outcome == "rejected" else None

    history = _list_decision_history_for_allocation_set(target_id)
    if history:
        latest = history[-1]
        what_changed = (
            f"Overall decision score moved from {latest.previous_score} to "
            f"{latest.new_score} (outcome {latest.previous_outcome} to "
            f"{latest.new_outcome}) as of version {latest.new_version}."
        )
        evidence_ids.append(latest.decision_history_id)
    else:
        what_changed = "No prior decision recorded for this allocation set yet."

    what_would_invalidate = (
        "This decision would be invalidated if: the referenced risk review is "
        "superseded by a rejection; a new critical risk violation is recorded "
        "against the same allocation set; or this decision is itself superseded "
        "by a later registration."
    )

    return OperatorExplanation(
        target_type="decision",
        target_id=target_id,
        why=why,
        why_not=why_not,
        what_changed=what_changed,
        what_would_invalidate=what_would_invalidate,
        evidence_ids=tuple(evidence_ids),
    )
