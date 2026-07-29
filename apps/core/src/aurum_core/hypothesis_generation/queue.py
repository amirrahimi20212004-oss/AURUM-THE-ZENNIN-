"""The Research Queue (`docs/74` §10, ADR-0058) -- a prioritised,
deterministic list of what to examine next.

This is the point where the engine's whole output becomes actionable
*by a person*. Nothing downstream consumes the queue automatically;
producing it is the last thing this package does. That is the concrete
expression of "generates but never promotes" (`hypotheses.py` module
docstring, ADR-0058).

The queue is deliberately a **projection of the ranking**, not a second
ordering: entry order is exactly rank order, so the queue can never
disagree with the ranking that justified it. Merge recommendations are
carried alongside rather than applied, so a reviewer sees "these two may
be the same" at the moment they decide what to work on.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.hypothesis_generation.duplicates import MergeRecommendation
from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.identifiers import derive_queue_entry_id
from aurum_core.hypothesis_generation.ranking import RankedHypothesis

_DATASET_BY_DOMAIN: dict[str, str] = {
    "feature": "feature_store",
    "asset": "market_data",
    "regime": "regime_records",
    "volatility": "market_data",
    "macro_event": "macro_calendar",
    "sentiment": "sentiment_feed",
    "on_chain": "on_chain_metrics",
    "options": "options_chain",
}
"""Which dataset each observation domain implies. Stated as data so the
mapping is readable in one place, and so a domain added to
`observations.py` fails loudly here rather than silently producing a
queue entry with no dataset."""

_PLAN_REFERENCE = "v1"
"""Bumped when the validation-plan template changes, so a queue entry's
identifier changes with the plan it describes."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchQueueEntry:
    """`docs/74` §10. Every field the milestone's own Research Queue
    section names."""

    queue_entry_id: str
    priority: int
    hypothesis_id: str
    title: str
    estimated_value: Decimal
    required_datasets: tuple[str, ...]
    required_features: tuple[str, ...]
    validation_plan: tuple[str, ...]
    merge_recommendations: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchQueue:
    """The queue plus the counts a reviewer needs to size it."""

    entries: tuple[ResearchQueueEntry, ...]
    total_count: int
    contradiction_count: int


class UnknownDatasetDomainError(ValueError):
    """Raised when an observation domain has no dataset mapping -- never
    silently omitted, since a queue entry missing a required dataset
    would send someone to do work they cannot start."""


def required_datasets(hypothesis: CandidateHypothesis) -> tuple[str, ...]:
    """`docs/74` §10. Derived from the domains the supporting
    observations came from, sorted and deduplicated."""
    datasets: set[str] = set()
    for reference in hypothesis.supporting_observations:
        domain = reference.split(":", 1)[0]
        dataset = _DATASET_BY_DOMAIN.get(domain)
        if dataset is None:
            raise UnknownDatasetDomainError(
                f"no dataset mapping for observation domain {domain!r}"
            )
        datasets.add(dataset)
    return tuple(sorted(datasets))


def validation_plan(hypothesis: CandidateHypothesis) -> tuple[str, ...]:
    """`docs/74` §10. A concrete, ordered plan built from the
    hypothesis's own assumptions and invalidation conditions -- so the
    plan tests what the hypothesis actually claims rather than a generic
    checklist."""
    return (
        f"Assemble the required datasets for {', '.join(hypothesis.affected_assets) or 'the affected assets'}.",
        f"Reproduce the {len(hypothesis.supporting_observations)} supporting "
        f"observation(s) independently of the original selection.",
        "Confirm each stated assumption holds over the study window: "
        + "; ".join(hypothesis.assumptions),
        f"Test the expected {hypothesis.expected_direction} direction over a "
        f"{hypothesis.expected_holding_period} horizon on an out-of-sample window.",
        "Check each invalidation condition: "
        + "; ".join(hypothesis.invalidation_conditions),
        "Record the outcome as evidence regardless of result, including a "
        "negative one.",
    )


def build_queue_entry(
    ranked: RankedHypothesis,
    *,
    merge_recommendations: tuple[MergeRecommendation, ...] = (),
) -> ResearchQueueEntry:
    """`docs/74` §10. `priority` is the hypothesis's rank -- the queue
    never reorders (module docstring)."""
    hypothesis = ranked.hypothesis
    relevant = tuple(
        sorted(
            f"keep {r.keep_hypothesis_id}, merge {r.merge_hypothesis_id}: "
            f"{r.rationale}"
            for r in merge_recommendations
            if hypothesis.hypothesis_id in (r.keep_hypothesis_id, r.merge_hypothesis_id)
        )
    )
    return ResearchQueueEntry(
        queue_entry_id=derive_queue_entry_id(
            hypothesis_id=hypothesis.hypothesis_id, plan_reference=_PLAN_REFERENCE
        ),
        priority=ranked.rank,
        hypothesis_id=hypothesis.hypothesis_id,
        title=hypothesis.title,
        estimated_value=ranked.score,
        required_datasets=required_datasets(hypothesis),
        required_features=hypothesis.originating_features,
        validation_plan=validation_plan(hypothesis),
        merge_recommendations=relevant,
    )


def build_research_queue(
    ranked: tuple[RankedHypothesis, ...],
    *,
    merge_recommendations: tuple[MergeRecommendation, ...] = (),
    contradiction_count: int = 0,
) -> ResearchQueue:
    """`docs/74` §10. Highest-quality hypotheses first, because entry
    order is rank order."""
    entries = tuple(
        build_queue_entry(item, merge_recommendations=merge_recommendations)
        for item in ranked
    )
    return ResearchQueue(
        entries=entries,
        total_count=len(entries),
        contradiction_count=contradiction_count,
    )
