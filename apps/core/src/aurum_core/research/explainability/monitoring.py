"""Explainability monitoring queries (`docs/65` §8, ADR-0049). All
queries here read already-persisted `Explanation`/`ExplanationSection`/
`ExplanationEvidence` rows -- no new statistics, no ML, no optimisation,
purely deterministic aggregation, mirroring `edge_lifecycle.monitoring`'s
own in-Python iteration style.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.research.explainability import repository


def compute_age_in_days(*, start: datetime, at: datetime) -> Decimal:
    """Exact `Decimal` elapsed-days computation from `timedelta`'s own
    integer `.days`/`.seconds`/`.microseconds` fields -- never via
    `.total_seconds()`, which returns a `float`. Independently owned,
    mirroring `edge_lifecycle.health.compute_age_in_days`/
    `opportunity_ranking.scoring.compute_age_in_days`/
    `autonomous_orchestrator.scheduling.compute_age_in_days`'s identical
    formula."""
    delta = at - start
    total_seconds = (
        Decimal(delta.days) * Decimal(86400)
        + Decimal(delta.seconds)
        + Decimal(delta.microseconds) / Decimal(1_000_000)
    )
    return total_seconds / Decimal(86400)


def compute_explanation_count() -> int:
    """`docs/65` §8: total explanations ever generated, across every
    target type and status."""
    return len(repository.list_all_explanations())


def list_latest_explanations(limit: int) -> tuple[repository.Explanation, ...]:
    """`docs/65` §8: the `limit` most recently generated explanations,
    across all targets, `created_at` descending."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    ordered = sorted(
        repository.list_all_explanations(), key=lambda e: e.created_at, reverse=True
    )
    return tuple(ordered[:limit])


@dataclass(frozen=True, slots=True, kw_only=True)
class MostRevisedTarget:
    target_type: str
    target_id: str
    latest_version: int


def list_most_revised_explanations(limit: int) -> tuple[MostRevisedTarget, ...]:
    """`docs/65` §8: targets grouped by `(target_type, target_id)`,
    ranked by their own highest-ever `version`, descending -- the
    targets whose explanations have been regenerated the most times."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    highest: dict[tuple[str, str], int] = {}
    for explanation in repository.list_all_explanations():
        key = (explanation.target_type, explanation.target_id)
        highest[key] = max(highest.get(key, 0), explanation.version)
    ranked = sorted(highest.items(), key=lambda item: item[1], reverse=True)
    return tuple(
        MostRevisedTarget(target_type=key[0], target_id=key[1], latest_version=version)
        for key, version in ranked[:limit]
    )


def compute_average_evidence_count() -> Decimal | None:
    """`docs/65` §8: the mean count of recorded `ExplanationEvidence`
    rows across explanations that have at least one -- `None` when no
    explanation has any evidence yet."""
    counts: list[int] = []
    for explanation in repository.list_all_explanations():
        count = len(
            repository.list_evidence_for_explanation(explanation.explanation_id)
        )
        if count > 0:
            counts.append(count)
    if not counts:
        return None
    return Decimal(sum(counts)) / Decimal(len(counts))


def compute_average_explanation_size() -> Decimal | None:
    """`docs/65` §8: the mean count of `ExplanationSection` rows across
    all explanations -- `None` when no explanation has ever been
    generated. Every explanation has at least one section (`summary`),
    so this is never `0` when non-`None`."""
    explanations = repository.list_all_explanations()
    if not explanations:
        return None
    counts = [
        len(repository.list_sections_for_explanation(e.explanation_id))
        for e in explanations
    ]
    return Decimal(sum(counts)) / Decimal(len(counts))


def compute_explanation_age(explanation_id: str, at: datetime) -> Decimal:
    """`docs/65` §8: exact `Decimal` days since `created_at`. Raises
    `LookupError` if `explanation_id` does not exist."""
    explanation = repository.assemble_explanation(explanation_id)
    return compute_age_in_days(start=explanation.created_at, at=at)


def compute_publication_status_distribution() -> dict[str, int]:
    """`docs/65` §8: count of explanations per status."""
    counts: Counter[str] = Counter(e.status for e in repository.list_all_explanations())
    return dict(counts)


def compute_target_type_distribution() -> dict[str, int]:
    """`docs/65` §8: count of explanations per `target_type`."""
    counts: Counter[str] = Counter(
        e.target_type for e in repository.list_all_explanations()
    )
    return dict(counts)
