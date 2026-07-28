"""Aggregate monitoring statistics over every `DailyPlanVersion` ever
generated (`docs/71` §17, ADR-0055) -- mirrors every prior subpackage's
own `monitoring.py` shape. Every function here calls
`repository.list_all_daily_plan_versions()` **at most once**, never
inside a per-item loop (the exact discipline that keeps this module
safe against the shared, ever-growing persistent test database --
`[[aurum-test-isolation-pattern]]` Milestone 47/52 addenda).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.operator.daily_planning import repository


@dataclass(frozen=True, slots=True, kw_only=True)
class ReadinessDistribution:
    ready_count: int
    ready_with_warnings_count: int
    limited_count: int
    not_ready_count: int
    total_count: int


def compute_readiness_distribution() -> ReadinessDistribution:
    """`docs/71` §17. Distribution of `overall_readiness` across every
    plan version ever generated, platform-wide."""
    versions = repository.list_all_daily_plan_versions()
    return ReadinessDistribution(
        ready_count=sum(1 for v in versions if v.overall_readiness == "ready"),
        ready_with_warnings_count=sum(
            1 for v in versions if v.overall_readiness == "ready_with_warnings"
        ),
        limited_count=sum(1 for v in versions if v.overall_readiness == "limited"),
        not_ready_count=sum(1 for v in versions if v.overall_readiness == "not_ready"),
        total_count=len(versions),
    )


def compute_average_research_confidence() -> Decimal | None:
    """`docs/71` §17. `None` when no plan version has ever recorded a
    research confidence value -- never a fabricated zero."""
    versions = repository.list_all_daily_plan_versions()
    values = [
        v.research_confidence for v in versions if v.research_confidence is not None
    ]
    if not values:
        return None
    return sum(values, Decimal(0)) / Decimal(len(values))


def compute_average_validation_confidence() -> Decimal | None:
    """`docs/71` §17. `None` when no plan version has ever recorded a
    validation confidence value -- never a fabricated zero."""
    versions = repository.list_all_daily_plan_versions()
    values = [
        v.validation_confidence for v in versions if v.validation_confidence is not None
    ]
    if not values:
        return None
    return sum(values, Decimal(0)) / Decimal(len(values))


def compute_plan_status_distribution() -> dict[str, int]:
    """`docs/71` §17. Exhaustive over every currently-recorded `status`
    -- an out-of-vocabulary value would still appear verbatim as its own
    key (mirrors `decision_authorization.monitoring`'s own "exhaustive,
    not closed-vocabulary-assuming" discipline, `[[aurum-test-isolation
    -pattern]]` Milestone 50 addendum)."""
    versions = repository.list_all_daily_plan_versions()
    distribution: dict[str, int] = {}
    for version in versions:
        distribution[version.status] = distribution.get(version.status, 0) + 1
    return distribution
