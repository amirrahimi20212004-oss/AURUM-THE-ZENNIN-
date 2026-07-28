"""`operator.daily_planning.monitoring` tests -- DB-dependent. Requires
a real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- the one governance
chain/plan this file needs is built fresh, inline, within the one test
function that checks it immediately afterward. Every monitoring
function here calls `repository.list_all_daily_plan_versions()` at
most once per test, never in a per-item loop (`monitoring.py` Context).
"""

from datetime import UTC, datetime

from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.monitoring import (
    compute_average_research_confidence,
    compute_average_validation_confidence,
    compute_plan_status_distribution,
    compute_readiness_distribution,
)
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_monitoring_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- readiness
    distribution, average confidences, and status distribution all
    reflect the newly-generated plan's own contribution to the
    platform-wide totals."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version = result.daily_plan_version

    distribution = compute_readiness_distribution()
    assert distribution.total_count >= 1
    assert (
        distribution.ready_count
        + distribution.ready_with_warnings_count
        + distribution.limited_count
        + distribution.not_ready_count
        == distribution.total_count
    )
    assert getattr(distribution, f"{version.overall_readiness}_count") >= 1

    average_research = compute_average_research_confidence()
    assert average_research is not None

    average_validation = compute_average_validation_confidence()
    assert average_validation is not None

    status_distribution = compute_plan_status_distribution()
    assert sum(status_distribution.values()) == distribution.total_count
    assert status_distribution.get("generated", 0) >= 1
