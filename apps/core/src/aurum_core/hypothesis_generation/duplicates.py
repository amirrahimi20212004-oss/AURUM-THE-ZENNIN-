"""Duplicate Detection (`docs/74` §9, ADR-0058).

**Nothing here removes a hypothesis.** Milestone 56 is explicit --
"Never silently discard hypotheses" -- so every function in this module
returns *findings and recommendations*, and the hypothesis set it was
given is returned unchanged. `recommend_merges` produces
`MergeRecommendation`s for a human or a later milestone to act on; it
does not merge.

The reasoning is the same one that keeps decay detection evidence-only
in Milestone 55 (ADR-0057): a false positive here destroys a distinct
idea, and "these two look similar" is a much weaker signal than it
appears. Two hypotheses over the same asset pair can differ in exactly
the way that matters. Recommending a merge costs a review; performing
one silently loses the idea.

Three relations are detected, exactly the three the milestone names:

* **identical** -- same content address. Because `hypothesis_id` is a
  SHA-256 over `(title, direction, assets)`, genuine duplicates are
  detectable by equality before any similarity measure runs.
* **overlapping** -- sharing assets or supporting observations without
  being identical.
* **contradictory** -- overlapping subject matter with opposing
  expected directions. These are the most valuable finding in the
  module and are *never* proposed for merging.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.scoring import ratio

DuplicateRelation = Literal["identical", "overlapping", "contradictory"]
ALL_DUPLICATE_RELATIONS: frozenset[str] = frozenset(get_args(DuplicateRelation))

RELATION_ORDER: tuple[DuplicateRelation, ...] = (
    "identical",
    "overlapping",
    "contradictory",
)

MIN_OVERLAP = Decimal("0.5")
"""Jaccard similarity at or above which two hypotheses are reported as
overlapping. Named and exported so a reviewer can disagree with it
without reading the function."""

_OPPOSING_DIRECTIONS: frozenset[tuple[str, str]] = frozenset(
    {("long", "short"), ("short", "long")}
)


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class DuplicateFinding:
    """One detected relation between two hypotheses.

    `order=True` sorts by `(relation, left_hypothesis_id,
    right_hypothesis_id)`. The pair is always stored with the lower id
    first, so a relation is reported once, never twice with the operands
    swapped.
    """

    relation: DuplicateRelation
    left_hypothesis_id: str
    right_hypothesis_id: str
    similarity: Decimal
    shared_assets: tuple[str, ...]
    shared_observations: tuple[str, ...]
    evidence: str


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class MergeRecommendation:
    """A proposal, never an action (module docstring)."""

    keep_hypothesis_id: str
    merge_hypothesis_id: str
    rationale: str


def _similarity(
    left: CandidateHypothesis, right: CandidateHypothesis
) -> tuple[Decimal, tuple[str, ...], tuple[str, ...]]:
    """Jaccard similarity over the union of assets and supporting
    observations, plus the shared members themselves so the finding can
    cite them."""
    left_members = set(left.affected_assets) | set(left.supporting_observations)
    right_members = set(right.affected_assets) | set(right.supporting_observations)
    union = left_members | right_members
    intersection = left_members & right_members
    similarity = ratio(len(intersection), len(union)) if union else Decimal("0")
    shared_assets = tuple(
        sorted(set(left.affected_assets) & set(right.affected_assets))
    )
    shared_observations = tuple(
        sorted(set(left.supporting_observations) & set(right.supporting_observations))
    )
    return similarity, shared_assets, shared_observations


def _is_contradictory(left: CandidateHypothesis, right: CandidateHypothesis) -> bool:
    return (
        left.expected_direction,
        right.expected_direction,
    ) in _OPPOSING_DIRECTIONS


def compare_hypotheses(
    left: CandidateHypothesis, right: CandidateHypothesis
) -> DuplicateFinding | None:
    """`docs/74` §9. `None` when the two are unrelated -- an absence of
    relation is not itself a finding."""
    first, second = sorted((left, right), key=lambda h: h.hypothesis_id)
    similarity, shared_assets, shared_observations = _similarity(first, second)

    relation: DuplicateRelation
    if first.hypothesis_id == second.hypothesis_id:
        relation = "identical"
        evidence = "Identical content address; the two describe the same hypothesis."
    elif _is_contradictory(first, second) and (shared_assets or shared_observations):
        relation = "contradictory"
        evidence = (
            f"Opposing expected directions ({first.expected_direction} versus "
            f"{second.expected_direction}) over shared subject matter."
        )
    elif similarity >= MIN_OVERLAP:
        relation = "overlapping"
        evidence = (
            f"Jaccard similarity {similarity} at or above the {MIN_OVERLAP} "
            f"overlap threshold."
        )
    else:
        return None

    return DuplicateFinding(
        relation=relation,
        left_hypothesis_id=first.hypothesis_id,
        right_hypothesis_id=second.hypothesis_id,
        similarity=similarity,
        shared_assets=shared_assets,
        shared_observations=shared_observations,
        evidence=evidence,
    )


def detect_duplicates(
    hypotheses: tuple[CandidateHypothesis, ...],
) -> tuple[DuplicateFinding, ...]:
    """`docs/74` §9. Every pair compared once, results sorted.

    The input is returned unchanged by construction -- this function has
    no way to modify it.
    """
    findings: list[DuplicateFinding] = []
    ordered = sorted(hypotheses, key=lambda h: h.hypothesis_id)
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            finding = compare_hypotheses(left, right)
            if finding is not None:
                findings.append(finding)
    return tuple(sorted(findings))


def recommend_merges(
    findings: tuple[DuplicateFinding, ...],
    *,
    hypotheses: tuple[CandidateHypothesis, ...],
) -> tuple[MergeRecommendation, ...]:
    """`docs/74` §9. Proposals only.

    **Contradictory findings never produce a merge recommendation.** Two
    hypotheses that disagree are the most informative pair this module
    can surface; merging them would destroy exactly the disagreement
    worth investigating.

    Of an identical or overlapping pair, the one with more supporting
    observations is kept -- and where those are equal, the lower
    `hypothesis_id`, so the choice is deterministic rather than
    input-order dependent.
    """
    by_id = {h.hypothesis_id: h for h in hypotheses}
    recommendations: list[MergeRecommendation] = []
    for finding in findings:
        if finding.relation == "contradictory":
            continue
        left = by_id.get(finding.left_hypothesis_id)
        right = by_id.get(finding.right_hypothesis_id)
        if left is None or right is None:
            continue
        keep, merge = sorted(
            (left, right),
            key=lambda h: (-len(h.supporting_observations), h.hypothesis_id),
        )
        recommendations.append(
            MergeRecommendation(
                keep_hypothesis_id=keep.hypothesis_id,
                merge_hypothesis_id=merge.hypothesis_id,
                rationale=(
                    f"{finding.relation}: {finding.evidence} Keeping the "
                    f"hypothesis with {len(keep.supporting_observations)} "
                    f"supporting observation(s) over the one with "
                    f"{len(merge.supporting_observations)}."
                ),
            )
        )
    return tuple(sorted(recommendations))


def findings_of_relation(
    findings: tuple[DuplicateFinding, ...], *, relation: DuplicateRelation
) -> tuple[DuplicateFinding, ...]:
    """`docs/74` §9."""
    return tuple(f for f in findings if f.relation == relation)


def contradictions(
    findings: tuple[DuplicateFinding, ...],
) -> tuple[DuplicateFinding, ...]:
    """`docs/74` §9. Surfaced by its own accessor because a
    contradiction is a research finding in its own right, not a
    housekeeping detail."""
    return findings_of_relation(findings, relation="contradictory")
