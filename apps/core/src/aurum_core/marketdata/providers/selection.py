"""Provider priority, selection, and failover (Milestone 7 Parts B, E).

Mirrors `pipeline.ranking`'s own explicit warning: "do not invent
production weights." `ProviderPriority` is a caller-assigned ordinal
(the operator's own explicit ranking of providers — e.g. "prefer the
primary broker feed over the fallback data vendor"), never a computed
score. `select_active_provider` then applies one deterministic rule —
among currently healthy candidates, prefer the lowest (best) priority
rank, tie-broken by `provider_id` for a strict total order — the same
"tie-break chain, never a fabricated composite" style
`pipeline.ranking.rank_opportunities` already established.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from aurum_core import audit
from aurum_core.common.time import require_utc
from aurum_core.marketdata.providers.health import ProviderHealth

_NO_HEALTHY_PROVIDER = "NO_HEALTHY_PROVIDER_AVAILABLE"
_SELECTED_BEST_PRIORITY = "BEST_AVAILABLE_PRIORITY"


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderPriority:
    provider_id: str
    rank: int
    """Lower is more preferred. An explicit, operator-assigned ordinal —
    never inferred from capability count or any other "score.\""""

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderSelectionCandidate:
    priority: ProviderPriority
    health: ProviderHealth

    def __post_init__(self) -> None:
        if self.priority.provider_id != self.health.provider_id:
            raise ValueError(
                "priority.provider_id and health.provider_id must refer to the "
                f"same provider, got {self.priority.provider_id!r} and "
                f"{self.health.provider_id!r}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderSelection:
    selected_provider_id: str | None
    reason_codes: tuple[str, ...]
    evaluated_provider_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


def select_active_provider(
    *, candidates: Sequence[ProviderSelectionCandidate]
) -> ProviderSelection:
    evaluated = tuple(sorted(c.priority.provider_id for c in candidates))
    healthy = [c for c in candidates if c.health.state == "connected"]
    if not healthy:
        return ProviderSelection(
            selected_provider_id=None,
            reason_codes=(_NO_HEALTHY_PROVIDER,),
            evaluated_provider_ids=evaluated,
        )
    best = min(healthy, key=lambda c: (c.priority.rank, c.priority.provider_id))
    return ProviderSelection(
        selected_provider_id=best.priority.provider_id,
        reason_codes=(_SELECTED_BEST_PRIORITY,),
        evaluated_provider_ids=evaluated,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderFailoverEvent:
    from_provider_id: str | None
    to_provider_id: str | None
    reason_codes: tuple[str, ...]
    occurred_at: datetime

    def __post_init__(self) -> None:
        require_utc(self.occurred_at, field_name="occurred_at")
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


def evaluate_failover(
    *,
    current_active_provider_id: str | None,
    selection: ProviderSelection,
    now: datetime,
) -> ProviderFailoverEvent | None:
    """`None` iff the selection agrees with the currently active
    provider — no failover needed. A caller-facing failover (primary ->
    secondary) and a *recovery* (secondary -> primary, once the primary
    is healthy again) are both represented by the same event shape —
    Part E asks for both "provider failover" and "provider recovery,"
    and they are the same mechanism run in either direction, not two
    separate ones."""
    if selection.selected_provider_id == current_active_provider_id:
        return None
    return ProviderFailoverEvent(
        from_provider_id=current_active_provider_id,
        to_provider_id=selection.selected_provider_id,
        reason_codes=selection.reason_codes,
        occurred_at=now,
    )


def record_failover_event(event: ProviderFailoverEvent) -> None:
    """Part E: "all events must enter the audit trail" — every actual
    failover/recovery, never merely logged in memory."""
    audit.record_event(
        correlation_id=None,
        event_type="ProviderFailoverOccurred",
        payload={
            "from_provider_id": event.from_provider_id,
            "to_provider_id": event.to_provider_id,
            "reason_codes": list(event.reason_codes),
            "occurred_at": event.occurred_at.isoformat(),
        },
    )
