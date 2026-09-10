"""Shadow Trading mode (`docs/19` Part A; ADR-0013). Drives the
**identical** `pipeline.UltronCoordinator` a live/backtest run would use
— no shadow-specific branch inside `pipeline` itself, matching P-03's
"one strategy/risk code path" exactly — and reconstructs the full
per-cycle decision trail from `pipeline`'s/`risk`'s/`intelligence`'s own
already-persisted records after each cycle completes. `shadow` never
modifies, wraps, or shadows the coordinator's *logic* — only observes
its *output* and the `TradeSink` hand-off, which it deliberately no-ops.

**Risk evaluator choice (explicit, honest, caller-decided)**: this
module never selects a risk evaluator itself — `build_shadow_coordinator`
requires one, exactly like `research.backtest.run_backtest`. Using
`risk.DeterministicRiskEvaluator` (with a `docs/08` synthetic research
account) lets a shadow session observe realistic sizing decisions
against live data; using `risk.AlwaysVetoRiskEvaluator` observes the
full pipeline through a permanent structural veto. **Neither choice
changes either evaluator's own readiness status** — `docs/09` §8's
"research-ready, not shadow-ready [`docs/15` §7 sense], not live-ready"
verdict for `DeterministicRiskEvaluator` is unchanged by this milestone;
this module's "shadow" is the observation-only concept `docs/19` §1
explicitly distinguishes from `docs/15` §7's Shadow validation stage.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import cast

from aurum_contracts import CandleClosed, NoTradeRecorded, RunCompleted

from aurum_core.common.clock import Clock
from aurum_core.common.eventbus import EventBus
from aurum_core.intelligence import get_latest_regime_record
from aurum_core.pipeline import UltronCoordinator
from aurum_core.pipeline.repository import (
    get_risk_decision_ref,
    list_ranking_results,
    list_setup_candidates,
    list_validation_results,
)
from aurum_core.risk import RiskApproval, RiskEvaluator, RiskVeto, get_risk_decision
from aurum_core.shadow import events as shadow_events
from aurum_core.shadow.alerts import record_alert
from aurum_core.shadow.session import get_session_status, halt_shadow_session, utc_now
from aurum_core.strategies.framework import SetupCandidate, StrategyInterface


@dataclass(slots=True)
class ShadowTradeSink:
    """`docs/19` Part A: "Never submits orders." Satisfies the
    `TradeSink` Protocol structurally so `UltronCoordinator` has
    somewhere safe to hand an approval to; does nothing execution-wise
    — no order, no simulated fill (fill simulation is `research.execution`'s
    job for backtesting, not shadow's). The real recording of an
    approval happens independently, in `ShadowRunObserver`, by reading
    back what `risk` already persisted — this sink's only structural
    guarantee is that nothing resembling an order ever leaves this
    process."""

    def handle_approved_candidate(
        self,
        *,
        correlation_id: str,
        candidate: SetupCandidate,
        risk_approval: RiskApproval,
    ) -> None:
        return None


@dataclass(slots=True)
class ShadowRunObserver:
    """Subscribes to the coordinator's own `RunCompleted`/`NoTradeRecorded`
    events and, for each cycle, reconstructs the full decision trail
    from already-persisted `pipeline`/`risk`/`intelligence` records —
    never re-deriving a decision, only recording what already happened
    (`docs/19` §3: "nothing disappears")."""

    session_id: str
    instrument: str

    def attach(self, bus: EventBus) -> None:
        bus.subscribe(RunCompleted, self._on_run_completed)
        bus.subscribe(NoTradeRecorded, self._on_no_trade)

    def _on_run_completed(self, event: RunCompleted) -> None:
        self._record_decision_trail(
            correlation_id=str(event.correlation_id),
            evaluation_time=event.evaluation_time,
        )

    def _on_no_trade(self, event: NoTradeRecorded) -> None:
        shadow_events.record_no_trade(
            session_id=self.session_id,
            correlation_id=str(event.correlation_id),
            reason_codes=event.reason_codes,
            evaluation_time=event.evaluation_time,
        )
        self._record_decision_trail(
            correlation_id=str(event.correlation_id),
            evaluation_time=event.evaluation_time,
        )

    def _record_decision_trail(
        self, *, correlation_id: str, evaluation_time: datetime
    ) -> None:
        regime = get_latest_regime_record(
            instrument=self.instrument, evaluation_time=evaluation_time
        )
        if regime is not None:
            shadow_events.record_shadow_event(
                session_id=self.session_id,
                correlation_id=correlation_id,
                kind="regime_snapshot",
                payload={
                    "regime": regime.regime,
                    "classification_ref": regime.classification_ref,
                    "config_version": regime.config_version,
                    "engine_version": regime.engine_version,
                    "condition_trace": list(regime.condition_trace),
                },
                recorded_at=evaluation_time,
            )

        for row in list_setup_candidates(correlation_id):
            shadow_events.record_candidate(
                session_id=self.session_id,
                correlation_id=correlation_id,
                setup_id=str(row["candidate_params_hash"]),
                strategy_id=str(row["strategy_id"]),
                strategy_version=str(row["strategy_version"]),
                direction=str(row["direction"]),
                entry_price=str(row["entry_price"]),
                stop_price=str(row["stop_price"]),
                target_price=str(row["target_price"]),
                regime_reference=regime.classification_ref if regime else None,
                feature_vector_reference=None,
                evaluation_time=evaluation_time,
            )

        for validation_row in list_validation_results(correlation_id):
            if validation_row["status"] != "accepted":
                shadow_events.record_rejected_candidate(
                    session_id=self.session_id,
                    correlation_id=correlation_id,
                    setup_id=str(validation_row["setup_id"]),
                    strategy_id=str(validation_row["strategy_id"]),
                    reason_codes=[
                        str(r)
                        for r in cast("tuple[str, ...]", validation_row["reason_codes"])
                    ],
                    stage="validation",
                    evaluation_time=evaluation_time,
                )

        for ranking_row in list_ranking_results(correlation_id):
            if ranking_row["status"] != "published":
                shadow_events.record_rejected_candidate(
                    session_id=self.session_id,
                    correlation_id=correlation_id,
                    setup_id=str(ranking_row["setup_id"]),
                    strategy_id=str(ranking_row["strategy_id"]),
                    reason_codes=[
                        str(r)
                        for r in cast("tuple[str, ...]", ranking_row["reason_codes"])
                    ],
                    stage="ranking",
                    evaluation_time=evaluation_time,
                )

        try:
            ref = get_risk_decision_ref(correlation_id)
        except LookupError:
            return
        decision = get_risk_decision(
            candidate_params_hash=str(ref["candidate_params_hash"]),
            risk_profile_version=str(ref["risk_profile_version"]),
        )
        if isinstance(decision, RiskVeto):
            shadow_events.record_risk_veto(
                session_id=self.session_id,
                correlation_id=correlation_id,
                candidate_params_hash=decision.candidate_params_hash,
                risk_profile_version=decision.risk_profile_version,
                reason_codes=decision.reason_codes,
                evaluation_time=evaluation_time,
            )
        else:
            assert isinstance(decision, RiskApproval)
            shadow_events.record_research_approval(
                session_id=self.session_id,
                correlation_id=correlation_id,
                candidate_params_hash=decision.candidate_params_hash,
                risk_profile_version=decision.risk_profile_version,
                approved_size=decision.approved_size.as_decimal_string(),
                approved_r_multiple=decision.approved_r_multiple.as_decimal_string(),
                calculation_fingerprint=decision.calculation_fingerprint,
                evaluation_time=evaluation_time,
            )


@dataclass(slots=True)
class ShadowCoordinatorBundle:
    coordinator: UltronCoordinator
    observer: ShadowRunObserver
    bus: EventBus


def build_shadow_coordinator(
    *,
    session_id: str,
    clock: Clock,
    instrument: str,
    dataset_manifest_id: str,
    strategy_registry: Mapping[str, StrategyInterface],
    risk_evaluator: RiskEvaluator,
    strategy_parameters: Mapping[str, Mapping[str, object]] | None = None,
    configuration_version: str | None = None,
) -> ShadowCoordinatorBundle:
    """Wires an `UltronCoordinator` identical in every respect to a
    live/backtest one, with a `ShadowTradeSink` (never submits orders)
    and a `ShadowRunObserver` (records the full decision trail) attached
    to the same `EventBus`."""
    bus = EventBus()
    observer = ShadowRunObserver(session_id=session_id, instrument=instrument)
    observer.attach(bus)
    coordinator = UltronCoordinator(
        clock=clock,
        bus=bus,
        dataset_manifest_id=dataset_manifest_id,
        instrument=instrument,
        strategy_registry=strategy_registry,
        risk_evaluator=risk_evaluator,
        trade_sink=ShadowTradeSink(),
        configuration_version=configuration_version,
        strategy_parameters=strategy_parameters,  # type: ignore[arg-type]
    )
    return ShadowCoordinatorBundle(coordinator=coordinator, observer=observer, bus=bus)


def run_shadow_cycle(
    *, session_id: str, coordinator: UltronCoordinator, event: CandleClosed
) -> None:
    """Drives exactly one `CandleClosed` through the coordinator
    (`docs/19` Part A: "identical deterministic pipeline"). Any
    exception the pipeline itself raises is caught here — never
    silently swallowed, never left to crash the whole shadow process —
    recorded as `UnexpectedPipelineException` (Sev-1, `docs/19` §4) and
    the session is halted (`docs/19` §7's runbook: Sev-1 -> halt).
    A normal `RiskVeto`/`NoTradeRecorded` outcome is not an exception —
    only a genuine failure of a pipeline stage reaches this handler."""
    if get_session_status(session_id) != "running":
        raise RuntimeError(
            f"cannot run a shadow cycle on session {session_id!r} "
            f"— session is not 'running'"
        )
    try:
        coordinator.handle_candle_closed(event)
    except Exception as exc:
        now = utc_now()
        record_alert(
            session_id=session_id,
            alert_type="UnexpectedPipelineException",
            severity="sev-1",
            reason=f"{type(exc).__name__}: {exc}",
            at=now,
        )
        halt_shadow_session(
            session_id=session_id,
            reason=f"UnexpectedPipelineException: {type(exc).__name__}: {exc}",
            at=now,
        )
        raise
