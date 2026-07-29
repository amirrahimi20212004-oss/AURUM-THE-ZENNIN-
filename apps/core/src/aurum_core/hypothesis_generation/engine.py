"""The generation pipeline (`docs/74` §12, ADR-0058) -- one pure pass
from observations to a prioritised research queue.

**This module composes; it does not compute.** Every stage lives in its
own module and is independently callable, and `engine.py` only wires
them together in order. That is the architectural property that lets
this package grow into a broader research-intelligence subsystem: a
future Anomaly Detection or Feature Discovery capability plugs in as a
sibling stage without touching hypothesis generation, because nothing
downstream reaches back up.

The layering, enforced by a structural test:

    observations  (shared substrate -- imports nothing in this package)
        v
    patterns      (Pattern Discovery)
        v
    relationships (Relationship Discovery)
        v
    hypotheses    (Hypothesis Generation)
        v
    ranking       (built on the generic `scoring` primitive)
        v
    duplicates -> queue -> explanation
        v
    engine        (composition only)

`analyse` is pure: no clock, no database, no writes, no randomness.
Calling it twice with the same observations returns two equal results,
including every derived identifier.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.hypothesis_generation.duplicates import (
    DuplicateFinding,
    MergeRecommendation,
    contradictions,
    detect_duplicates,
    recommend_merges,
)
from aurum_core.hypothesis_generation.explanation import (
    HypothesisExplanation,
    explain_ranked_hypotheses,
)
from aurum_core.hypothesis_generation.hypotheses import (
    CandidateHypothesis,
    generate_hypotheses,
)
from aurum_core.hypothesis_generation.observations import (
    MarketObservation,
    validate_observations,
)
from aurum_core.hypothesis_generation.patterns import Pattern, discover_patterns
from aurum_core.hypothesis_generation.queue import ResearchQueue, build_research_queue
from aurum_core.hypothesis_generation.ranking import (
    RankedHypothesis,
    rank_hypotheses,
)
from aurum_core.hypothesis_generation.relationships import (
    CandidateRelationship,
    discover_relationships,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class GenerationResult:
    """`docs/74` §12. Every stage's output, retained.

    Intermediate results are kept rather than discarded so a reviewer
    can inspect the chain from observation to queue entry -- which is
    what makes the milestone's "explain every hypothesis
    deterministically" criterion checkable end to end.
    """

    observations: tuple[MarketObservation, ...]
    patterns: tuple[Pattern, ...]
    relationships: tuple[CandidateRelationship, ...]
    hypotheses: tuple[CandidateHypothesis, ...]
    ranked: tuple[RankedHypothesis, ...]
    findings: tuple[DuplicateFinding, ...]
    merge_recommendations: tuple[MergeRecommendation, ...]
    queue: ResearchQueue
    explanations: tuple[HypothesisExplanation, ...]


def analyse(observations: tuple[MarketObservation, ...]) -> GenerationResult:
    """`docs/74` §12. The full pipeline.

    Raises `UnknownObservationDomainError`/`InvalidObservationError` for
    a malformed observation -- validation happens once, at the entry
    point, so no later stage has to defend against bad input.
    """
    validated = validate_observations(observations)
    patterns = discover_patterns(validated)
    relationships = discover_relationships(patterns, observations=validated)
    hypotheses = generate_hypotheses(relationships, observations=validated)
    ranked = rank_hypotheses(hypotheses, observations=validated)
    findings = detect_duplicates(hypotheses)
    merges = recommend_merges(findings, hypotheses=hypotheses)
    queue = build_research_queue(
        ranked,
        merge_recommendations=merges,
        contradiction_count=len(contradictions(findings)),
    )
    return GenerationResult(
        observations=validated,
        patterns=patterns,
        relationships=relationships,
        hypotheses=hypotheses,
        ranked=ranked,
        findings=findings,
        merge_recommendations=merges,
        queue=queue,
        explanations=explain_ranked_hypotheses(ranked, findings=findings),
    )


def summarise(result: GenerationResult) -> dict[str, int]:
    """`docs/74` §12. Stage counts, in a fixed key order."""
    return {
        "observations": len(result.observations),
        "patterns": len(result.patterns),
        "relationships": len(result.relationships),
        "hypotheses": len(result.hypotheses),
        "findings": len(result.findings),
        "merge_recommendations": len(result.merge_recommendations),
        "contradictions": result.queue.contradiction_count,
        "queue_entries": result.queue.total_count,
    }


def average_score(result: GenerationResult) -> Decimal | None:
    """`docs/74` §12. `None` for an empty run -- never a fabricated
    zero."""
    if not result.ranked:
        return None
    total = sum((item.score for item in result.ranked), Decimal("0"))
    return total / Decimal(len(result.ranked))
