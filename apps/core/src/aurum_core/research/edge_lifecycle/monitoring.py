"""`retire_edge` -- the universal escape hatch to `retired` -- plus the
Monitoring Queries this milestone's own instruction names directly
(`docs/62` §5.5/§8, ADR-0046): highest-confidence/weakest/recently
promoted/recently retired/longest-surviving edges, average edge
lifetime, health score distribution, average evidence count, and
per-edge validation frequency.

`retire_edge` mirrors `analytics.correlation.archive_correlation_analysis`/
`.cointegration.archive_cointegration_analysis`/`.lead_lag
.archive_lead_lag_analysis`/`.regime.archive_regime_analysis`'s identical
universal-terminal precedent, legal from any non-terminal status via one
operation, requiring a non-empty `reason` (`docs/62` §5.5).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.research.edge_lifecycle import events, repository
from aurum_core.research.edge_lifecycle.health import compute_age_in_days
from aurum_core.research.edge_lifecycle.lifecycle import assert_legal_edge_transition

_PROMOTION_EVENT_KINDS: frozenset[str] = frozenset(
    {"EdgeValidated", "EdgeActivated", "EdgeMonitoringStarted"}
)
"""`docs/62` §8: disclosed definition of "recently promoted" -- any of
the three forward-progress event kinds short of retirement. Excludes
`EdgeRegistered` (registration is creation, not promotion) and excludes
`EdgeWeakeningDetected`/`EdgeReviewStarted` (those are decline, not
promotion)."""


def retire_edge(*, edge_id: str, at: datetime, reason: str) -> repository.Edge:
    """`docs/62` §5.5: any non-terminal status -> `retired`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_edge(edge_id)
    assert_legal_edge_transition(current.status, "retired")
    events.record_event(
        edge_id=edge_id,
        kind="EdgeRetired",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_edge(edge_id)


def list_highest_confidence_edges(limit: int) -> tuple[repository.Edge, ...]:
    """`docs/62` §8: edges ranked by their own *latest* recorded
    `EdgeHealth.confidence`, descending. Edges with no recorded health
    are excluded (there is nothing to rank)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    scored: list[tuple[Decimal, repository.Edge]] = []
    for edge in repository.list_all_edges():
        latest = repository.get_latest_edge_health(edge.edge_id)
        if latest is None:
            continue
        scored.append((latest.confidence, edge))
    scored.sort(key=lambda item: item[0], reverse=True)
    return tuple(edge for _, edge in scored[:limit])


def list_weakest_edges(limit: int) -> tuple[repository.Edge, ...]:
    """`docs/62` §8: edges ranked by their own *latest* recorded
    `EdgeHealth.health_score`, ascending. Edges with no recorded health
    are excluded (there is nothing to rank)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    scored: list[tuple[Decimal, repository.Edge]] = []
    for edge in repository.list_all_edges():
        latest = repository.get_latest_edge_health(edge.edge_id)
        if latest is None:
            continue
        scored.append((latest.health_score, edge))
    scored.sort(key=lambda item: item[0])
    return tuple(edge for _, edge in scored[:limit])


def list_recently_promoted_edges(limit: int) -> tuple[repository.Edge, ...]:
    """`docs/62` §8: edges whose own *most recent* lifecycle event is a
    promotion (`_PROMOTION_EVENT_KINDS`), ordered by that event's own
    `recorded_at`, most recent first."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    scored: list[tuple[datetime, repository.Edge]] = []
    for edge in repository.list_all_edges():
        history = repository.list_edge_lifecycle_events(edge.edge_id)
        if not history:
            continue
        latest_event = history[-1]
        if latest_event.kind in _PROMOTION_EVENT_KINDS:
            scored.append((latest_event.recorded_at, edge))
    scored.sort(key=lambda item: item[0], reverse=True)
    return tuple(edge for _, edge in scored[:limit])


def list_recently_retired_edges(limit: int) -> tuple[repository.Edge, ...]:
    """`docs/62` §8: retired edges ordered by their own `EdgeRetired`
    event's `recorded_at`, most recent first."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    scored: list[tuple[datetime, repository.Edge]] = []
    for edge in repository.list_retired_edges():
        history = repository.list_edge_lifecycle_events(edge.edge_id)
        retired_events = [e for e in history if e.kind == "EdgeRetired"]
        if not retired_events:
            continue
        scored.append((retired_events[-1].recorded_at, edge))
    scored.sort(key=lambda item: item[0], reverse=True)
    return tuple(edge for _, edge in scored[:limit])


def list_longest_surviving_edges(
    *, at: datetime, limit: int
) -> tuple[repository.Edge, ...]:
    """`docs/62` §8: edges ranked by elapsed time since `created_at`
    (measured against caller-supplied `at`), descending."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    scored = [
        (compute_age_in_days(start=edge.created_at, at=at), edge)
        for edge in repository.list_all_edges()
    ]
    scored.sort(key=lambda item: item[0], reverse=True)
    return tuple(edge for _, edge in scored[:limit])


def compute_average_edge_lifetime() -> timedelta | None:
    """`docs/62` §8: the mean `EdgeRetired.recorded_at - created_at`
    across retired edges only -- `None` when no edge has been retired
    yet."""
    lifetimes: list[timedelta] = []
    for edge in repository.list_retired_edges():
        history = repository.list_edge_lifecycle_events(edge.edge_id)
        retired_events = [e for e in history if e.kind == "EdgeRetired"]
        if not retired_events:
            continue
        lifetimes.append(retired_events[-1].recorded_at - edge.created_at)
    if not lifetimes:
        return None
    total = sum(lifetimes, timedelta())
    return total / len(lifetimes)


@dataclass(frozen=True, slots=True, kw_only=True)
class HealthScoreDistribution:
    minimum: Decimal
    maximum: Decimal
    mean: Decimal
    stdev: Decimal
    sample_count: int


def compute_health_score_distribution() -> HealthScoreDistribution | None:
    """`docs/62` §8: min/max/mean/population-stdev of each edge's own
    *latest* recorded `health_score` -- `None` when no edge has any
    recorded health yet. Edges with no recorded health are excluded."""
    scores: list[Decimal] = []
    for edge in repository.list_all_edges():
        latest = repository.get_latest_edge_health(edge.edge_id)
        if latest is not None:
            scores.append(latest.health_score)
    if not scores:
        return None
    count = len(scores)
    mean = sum(scores, Decimal(0)) / Decimal(count)
    variance = sum(((s - mean) ** 2 for s in scores), Decimal(0)) / Decimal(count)
    return HealthScoreDistribution(
        minimum=min(scores),
        maximum=max(scores),
        mean=mean,
        stdev=variance.sqrt(),
        sample_count=count,
    )


def compute_average_evidence_count() -> Decimal | None:
    """`docs/62` §8: the mean count of recorded `EdgeEvidence` rows
    across edges that have at least one -- `None` when no edge has any
    evidence yet."""
    counts: list[int] = []
    for edge in repository.list_all_edges():
        count = len(repository.list_edge_evidence(edge.edge_id))
        if count > 0:
            counts.append(count)
    if not counts:
        return None
    return Decimal(sum(counts)) / Decimal(len(counts))


def compute_validation_frequency(edge_id: str) -> Decimal | None:
    """`docs/62` §8: the count of recorded `EdgeHealth` evaluations
    divided by elapsed days since `created_at`, measured against the
    *latest* health record's own `created_at` (never wall-clock `now()`,
    keeping this deterministic) -- `None` when no health has been
    recorded yet, or when the latest health record's own timestamp
    equals the edge's `created_at` (zero elapsed days, an undefined
    rate)."""
    history = repository.list_edge_health_history(edge_id)
    if not history:
        return None
    edge = repository.assemble_edge(edge_id)
    latest_at = history[-1].created_at
    age_days = compute_age_in_days(start=edge.created_at, at=latest_at)
    if age_days <= 0:
        return None
    return Decimal(len(history)) / age_days
