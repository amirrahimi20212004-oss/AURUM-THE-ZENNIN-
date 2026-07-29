"""Explainability (`docs/74` §11, ADR-0058) -- the five questions
Milestone 56 requires every hypothesis to answer.

    why it was generated
    what evidence supports it
    which data sources contributed
    what assumptions exist
    what would invalidate it

`HypothesisExplanation` is that list as a structured type, so the
reasoning is machine-readable rather than a rendered string. Rendering
is deliberately absent: this engine must never perform presentation
(the milestone's Architecture section).

**Nothing is recomputed here.** Every field is copied from the
hypothesis, its score breakdown, or the finding that produced it, so an
explanation can never disagree with the analysis it explains -- the same
guarantee `operator.daily_briefing` makes one subsystem over
(ADR-0056).

"No opaque reasoning" holds literally: every evidence line terminates in
a number or a named component that appears elsewhere in the same result.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.hypothesis_generation.duplicates import DuplicateFinding
from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.ranking import RankedHypothesis
from aurum_core.hypothesis_generation.scoring import explain_breakdown


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisExplanation:
    """`docs/74` §11. The five questions, structured."""

    hypothesis_id: str
    title: str
    why_generated: str
    supporting_evidence: tuple[str, ...]
    data_sources: tuple[str, ...]
    assumptions: tuple[str, ...]
    invalidation_conditions: tuple[str, ...]
    score_explanation: tuple[str, ...]
    rank: int | None
    score: Decimal | None
    related_hypotheses: tuple[str, ...]


def explain_hypothesis(
    hypothesis: CandidateHypothesis,
    *,
    ranked: RankedHypothesis | None = None,
    findings: tuple[DuplicateFinding, ...] = (),
) -> HypothesisExplanation:
    """`docs/74` §11. `ranked` is optional so a hypothesis can be
    explained before it has been scored -- an unranked hypothesis still
    has to be able to say why it exists."""
    related = tuple(
        sorted(
            {
                other
                for finding in findings
                for this, other in (
                    (finding.left_hypothesis_id, finding.right_hypothesis_id),
                    (finding.right_hypothesis_id, finding.left_hypothesis_id),
                )
                if this == hypothesis.hypothesis_id
            }
        )
    )
    return HypothesisExplanation(
        hypothesis_id=hypothesis.hypothesis_id,
        title=hypothesis.title,
        why_generated=hypothesis.generation_reason,
        supporting_evidence=hypothesis.supporting_observations,
        data_sources=hypothesis.data_sources,
        assumptions=hypothesis.assumptions,
        invalidation_conditions=hypothesis.invalidation_conditions,
        score_explanation=(
            explain_breakdown(ranked.breakdown) if ranked is not None else ()
        ),
        rank=ranked.rank if ranked is not None else None,
        score=ranked.score if ranked is not None else None,
        related_hypotheses=related,
    )


def explain_ranked_hypotheses(
    ranked: tuple[RankedHypothesis, ...],
    *,
    findings: tuple[DuplicateFinding, ...] = (),
) -> tuple[HypothesisExplanation, ...]:
    """`docs/74` §11. Explanations in rank order, matching the queue."""
    return tuple(
        explain_hypothesis(item.hypothesis, ranked=item, findings=findings)
        for item in ranked
    )
