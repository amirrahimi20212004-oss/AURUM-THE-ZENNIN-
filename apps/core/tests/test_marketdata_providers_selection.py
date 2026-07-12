"""`marketdata.providers.selection` tests (Milestone 7): priority-based
selection, deterministic tie-breaking, and failover/recovery event
computation. Pure functions — no database required, except
`record_failover_event`'s audit write, isolated into its own test.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.marketdata.providers.health import evaluate_heartbeat
from aurum_core.marketdata.providers.selection import (
    ProviderPriority,
    ProviderSelectionCandidate,
    evaluate_failover,
    record_failover_event,
    select_active_provider,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _health(provider_id: str, *, connected: bool):  # type: ignore[no-untyped-def]
    return evaluate_heartbeat(
        provider_id=provider_id,
        last_success_at=_NOW if connected else _NOW - timedelta(hours=1),
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )


def test_selects_best_priority_among_healthy_candidates() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="secondary", rank=2),
            health=_health("secondary", connected=True),
        ),
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    assert selection.selected_provider_id == "primary"
    assert selection.evaluated_provider_ids == ("primary", "secondary")


def test_skips_unhealthy_candidates() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=False),
        ),
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="secondary", rank=2),
            health=_health("secondary", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    assert selection.selected_provider_id == "secondary"


def test_no_healthy_provider_selects_none() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=False),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    assert selection.selected_provider_id is None
    assert selection.reason_codes == ("NO_HEALTHY_PROVIDER_AVAILABLE",)


def test_tie_break_is_deterministic_by_provider_id() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="zzz", rank=1),
            health=_health("zzz", connected=True),
        ),
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="aaa", rank=1),
            health=_health("aaa", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    assert selection.selected_provider_id == "aaa"


def test_evaluate_failover_is_none_when_selection_matches_active() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    event = evaluate_failover(
        current_active_provider_id="primary", selection=selection, now=_NOW
    )
    assert event is None


def test_evaluate_failover_fires_on_primary_outage() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=False),
        ),
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="secondary", rank=2),
            health=_health("secondary", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    event = evaluate_failover(
        current_active_provider_id="primary", selection=selection, now=_NOW
    )
    assert event is not None
    assert event.from_provider_id == "primary"
    assert event.to_provider_id == "secondary"


def test_evaluate_failover_also_models_recovery_back_to_primary() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=True),
        ),
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="secondary", rank=2),
            health=_health("secondary", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    event = evaluate_failover(
        current_active_provider_id="secondary", selection=selection, now=_NOW
    )
    assert event is not None
    assert event.from_provider_id == "secondary"
    assert event.to_provider_id == "primary"


def test_record_failover_event_writes_audit_entry() -> None:
    candidates = [
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="primary", rank=1),
            health=_health("primary", connected=False),
        ),
        ProviderSelectionCandidate(
            priority=ProviderPriority(provider_id="secondary", rank=2),
            health=_health("secondary", connected=True),
        ),
    ]
    selection = select_active_provider(candidates=candidates)
    event = evaluate_failover(
        current_active_provider_id="primary", selection=selection, now=_NOW
    )
    assert event is not None
    record_failover_event(event)  # must not raise
