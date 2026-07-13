"""Research Metrics (`docs/19` §3; ADR-0013 Part H). Pure daily
aggregation over a session's own `shadow_events` — never a separately
tracked counter that could drift from the decision log itself, exactly
mirroring `research.metrics`'s "computed from `TradeResult`s, not a
second bookkeeping path" discipline.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from aurum_core.shadow.events import ShadowEvent, list_shadow_events


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyShadowMetrics:
    day: date
    opportunities: int
    """Every `candidate` event — a strategy proposed something,
    regardless of what happened to it next."""
    approvals: int
    vetoes: int
    approval_rate: Decimal | None
    """`approvals / (approvals + vetoes)`. `None` when neither occurred
    (never a fabricated 0%/100% when there is nothing to divide)."""
    strategy_usage: dict[str, int]
    regime_usage: dict[str, int]
    validation_stage_usage: dict[str, int]
    risk_veto_reason_usage: dict[str, int]


def _day_of(event: ShadowEvent) -> date:
    return event.recorded_at.date()


def compute_daily_shadow_metrics(session_id: str, *, day: date) -> DailyShadowMetrics:
    events = [e for e in list_shadow_events(session_id) if _day_of(e) == day]

    opportunities = sum(1 for e in events if e.kind == "candidate")
    approvals = sum(1 for e in events if e.kind == "research_approval")
    vetoes = sum(1 for e in events if e.kind == "risk_veto")
    approval_rate = (
        Decimal(approvals) / Decimal(approvals + vetoes)
        if (approvals + vetoes) > 0
        else None
    )

    strategy_usage: Counter[str] = Counter()
    for e in events:
        if e.kind == "candidate":
            strategy_usage[str(e.payload.get("strategy_id"))] += 1

    regime_usage: Counter[str] = Counter()
    for e in events:
        if e.kind == "regime_snapshot":
            regime_usage[str(e.payload.get("regime"))] += 1

    validation_stage_usage: Counter[str] = Counter()
    for e in events:
        if e.kind == "validation_result":
            validation_stage_usage[str(e.payload.get("stage"))] += 1

    risk_veto_reason_usage: Counter[str] = Counter()
    for e in events:
        if e.kind == "risk_veto":
            for reason in e.payload.get("reason_codes", []):
                risk_veto_reason_usage[str(reason)] += 1

    return DailyShadowMetrics(
        day=day,
        opportunities=opportunities,
        approvals=approvals,
        vetoes=vetoes,
        approval_rate=approval_rate,
        strategy_usage=dict(strategy_usage),
        regime_usage=dict(regime_usage),
        validation_stage_usage=dict(validation_stage_usage),
        risk_veto_reason_usage=dict(risk_veto_reason_usage),
    )


def compute_provider_usage(session_id: str) -> dict[str, int]:
    """`docs/19` §3 "provider usage" — tallies `operational_metric`
    events whose `metric` is `provider_health`/`provider_latency` by
    `provider_id`."""
    events = list_shadow_events(session_id, kind="operational_metric")
    usage: Counter[str] = Counter()
    for e in events:
        if e.payload.get("metric") in ("provider_health", "provider_latency"):
            usage[str(e.payload.get("provider_id"))] += 1
    return dict(usage)
