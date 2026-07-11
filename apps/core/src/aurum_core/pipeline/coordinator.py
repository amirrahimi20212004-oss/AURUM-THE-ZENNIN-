"""Ultron Coordinator: per-candle state machine (docs/03 §5.3).

Milestone 4 makes strategy invocation and risk evaluation real (Milestone
1's `NotImplementedError` guard for a nonempty strategy registry is
gone): `CandleClosed` -> run opened (audit) -> data-availability gate ->
strategy invocation (one evaluation per enabled strategy, first
`SetupCandidate` wins) -> risk evaluation -> either `NoTradeRecorded` /
`CandidateVetoed` (audit-only, no dedicated bus event — `signals` does
not exist) / `CandidateApproved` -> `trade_sink` -> reproducibility
fingerprint -> run closed (audit) -> `RunCompleted` published.

This is the *one* code path live and backtest processing share (P-03) —
`research.backtest` drives this exact class over `HistoricalReplayer`
+ `SimulatedClock`; nothing here branches on `clock.mode` to change a
decision. What legitimately differs between live and backtest is
injected: `trade_sink` (§ `pipeline.trade_sink.TradeSink`) is a Signal
Publisher live (not built — out of scope) and
`research.execution.ExecutionSimulator` in backtests.

AI advisory review (docs/03 §5.3's `AG` step) is not implemented:
`ai_gateway` does not exist and is unreachable from this module by
import rule (P-04/P-09) regardless — its absence is honest, not a faked
pass, exactly like Milestone 1's original health-gates comment.
"""

from collections.abc import Mapping
from datetime import timedelta

from aurum_contracts import (
    CandleClosed,
    CorrelationId,
    DecimalValue,
    FingerprintRef,
    NoTradeRecorded,
    RecordId,
    RunCompleted,
)

from aurum_core import audit
from aurum_core.common.build_info import get_application_commit_hash
from aurum_core.common.clock import Clock
from aurum_core.common.eventbus import EventBus
from aurum_core.common.identifiers import new_id
from aurum_core.intelligence import (
    CURRENT_FEATURE_ENGINE_VERSION,
    FEATURE_VECTOR_SCHEMA_VERSION,
    FeatureEngine,
    RegimeEngine,
    build_feature_view,
    get_latest_regime_record,
    persist_regime_record,
)
from aurum_core.marketdata import TIMEFRAME_SECONDS, build_market_view
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.repository import (
    record_fingerprint,
    record_no_trade,
    record_risk_decision_ref,
    record_setup_candidate,
)
from aurum_core.pipeline.trade_sink import TradeSink
from aurum_core.registry import (
    ensure_phase1_empty_configuration_version,
    get_configuration_version_payload,
)
from aurum_core.risk import RiskApproval, RiskEvaluator, RiskVeto, persist_risk_decision
from aurum_core.strategies.framework import NoTrade, StrategyContext, StrategyInterface

_NO_STRATEGIES_ENABLED_REASON = "NO_STRATEGIES_ENABLED"
_DATA_UNAVAILABLE_REASON = "DATA_UNAVAILABLE"
_STRATEGY_NO_TRADE_REASON = "STRATEGY_NO_TRADE"


class UltronCoordinator:
    """Deterministic; never an LLM (docs/03 §3 pipeline row)."""

    def __init__(
        self,
        *,
        clock: Clock,
        bus: EventBus,
        dataset_manifest_id: str,
        instrument: str,
        strategy_registry: Mapping[str, StrategyInterface],
        risk_evaluator: RiskEvaluator,
        trade_sink: TradeSink,
        strategy_parameters: Mapping[str, Mapping[str, DecimalValue]] | None = None,
    ) -> None:
        self._clock = clock
        self._bus = bus
        self._dataset_manifest_id = dataset_manifest_id
        self._instrument = instrument
        self._strategy_registry = strategy_registry
        self._risk_evaluator = risk_evaluator
        self._trade_sink = trade_sink
        self._strategy_parameters = strategy_parameters or {}

    def handle_candle_closed(self, event: CandleClosed) -> NoTradeRecorded | None:
        correlation_id = new_id()
        audit.record_event(
            correlation_id=correlation_id,
            event_type="RunOpened",
            payload={
                "candle_id": event.candle_id,
                "timeframe": event.timeframe,
                "close_time": event.close_time,
            },
        )

        market_view = build_market_view(evaluation_time=event.close_time)
        one_bar = TIMEFRAME_SECONDS[event.timeframe]
        current_candle = market_view.candles(
            instrument=self._instrument,
            timeframe=event.timeframe,
            start=event.close_time - timedelta(seconds=one_bar),
        )
        if len(current_candle) == 0:
            audit.record_event(
                correlation_id=correlation_id,
                event_type="HealthGatesEvaluated",
                payload={"result": "fail", "reason": _DATA_UNAVAILABLE_REASON},
            )
            return self._finish_no_trade(
                correlation_id=correlation_id,
                event=event,
                reason_codes=(_DATA_UNAVAILABLE_REASON,),
                config_version=None,
            )

        audit.record_event(
            correlation_id=correlation_id,
            event_type="HealthGatesEvaluated",
            payload={
                "result": "pass",
                "reason": "verified data present for this candle",
            },
        )

        config_version = ensure_phase1_empty_configuration_version()
        enabled_strategy_ids: list[str] = get_configuration_version_payload(
            config_version
        )["enabled_strategies"]

        if not enabled_strategy_ids:
            return self._finish_no_trade(
                correlation_id=correlation_id,
                event=event,
                reason_codes=(_NO_STRATEGIES_ENABLED_REASON,),
                config_version=config_version,
            )

        # Compute + persist this instant's FeatureVector *before* any
        # strategy runs: FeatureView only ever reads already-persisted
        # vectors (it never computes on demand, `intelligence`'s own
        # read/write separation), so the vector must exist first or every
        # `feature_view.feature(...)` call below would find nothing.
        feature_vector = FeatureEngine(
            instrument=self._instrument,
            timeframe=event.timeframe,
            evaluation_time=event.close_time,
        ).evaluate(dataset_versions=self._dataset_manifest_id)
        feature_view = build_feature_view(evaluation_time=event.close_time)

        # The regime engine classifies *this* instant fresh every cycle,
        # consuming the just-computed vector and the previous cycle's own
        # record (DOC-17 §6: "the previous regime record is itself an
        # auditable input") — never a stale record from some earlier run.
        previous_regime_record = get_latest_regime_record(
            instrument=self._instrument, evaluation_time=event.close_time
        )
        regime_record = RegimeEngine().classify(
            feature_vector=feature_vector, previous_regime_record=previous_regime_record
        )
        persist_regime_record(record=regime_record, instrument=self._instrument)

        candidate = None
        last_strategy_ref = ""
        no_trade_reason_codes: tuple[str, ...] = ()
        for strategy_id in enabled_strategy_ids:
            if strategy_id not in self._strategy_registry:
                raise KeyError(
                    f"strategy_id {strategy_id!r} is enabled in configuration "
                    f"{config_version!r} but not present in the injected strategy_registry"
                )
            strategy = self._strategy_registry[strategy_id]
            last_strategy_ref = f"{strategy.strategy_id}:{strategy.strategy_version}"
            context = StrategyContext(
                instrument=self._instrument,
                evaluation_time=event.close_time,
                market_view=market_view,
                feature_view=feature_view,
                regime_record=regime_record,
                config_version=config_version,
                parameters=self._strategy_parameters.get(strategy_id, {}),
            )
            output = strategy.evaluate(context)
            if isinstance(output, NoTrade):
                no_trade_reason_codes = output.reason_codes
                continue
            candidate = output
            break

        if candidate is None:
            return self._finish_no_trade(
                correlation_id=correlation_id,
                event=event,
                reason_codes=(_STRATEGY_NO_TRADE_REASON, *no_trade_reason_codes),
                config_version=config_version,
                strategy_version=last_strategy_ref,
            )

        record_setup_candidate(correlation_id=correlation_id, candidate=candidate)
        risk_decision = self._risk_evaluator.evaluate(
            candidate, evaluation_time=event.close_time
        )
        persist_risk_decision(risk_decision)
        record_risk_decision_ref(
            correlation_id=correlation_id,
            candidate_params_hash=risk_decision.candidate_params_hash,
            risk_profile_version=risk_decision.risk_profile_version,
            decision=(
                "approved" if isinstance(risk_decision, RiskApproval) else "vetoed"
            ),
        )

        if isinstance(risk_decision, RiskVeto):
            audit.record_event(
                correlation_id=correlation_id,
                event_type="CandidateVetoed",
                payload={"reason_codes": list(risk_decision.reason_codes)},
            )
            fingerprint = self._build_and_record_fingerprint(
                correlation_id=correlation_id,
                event=event,
                config_version=config_version,
                strategy_version=last_strategy_ref,
                risk_profile_version=risk_decision.risk_profile_version,
            )
            audit.record_event(
                correlation_id=correlation_id,
                event_type="RunClosed",
                payload={"outcome": "vetoed", "fingerprint_ref": correlation_id},
            )
            self._bus.publish(
                RunCompleted(
                    correlation_id=CorrelationId(correlation_id),
                    evaluation_time=event.close_time,
                    outcome="vetoed",
                    fingerprint_ref=FingerprintRef(fingerprint.correlation_id),
                )
            )
            return None

        audit.record_event(
            correlation_id=correlation_id,
            event_type="CandidateApproved",
            payload={"candidate_params_hash": risk_decision.candidate_params_hash},
        )
        self._trade_sink.handle_approved_candidate(
            correlation_id=correlation_id,
            candidate=candidate,
            risk_approval=risk_decision,
        )
        fingerprint = self._build_and_record_fingerprint(
            correlation_id=correlation_id,
            event=event,
            config_version=config_version,
            strategy_version=last_strategy_ref,
            risk_profile_version=risk_decision.risk_profile_version,
        )
        audit.record_event(
            correlation_id=correlation_id,
            event_type="RunClosed",
            payload={"outcome": "published", "fingerprint_ref": correlation_id},
        )
        self._bus.publish(
            RunCompleted(
                correlation_id=CorrelationId(correlation_id),
                evaluation_time=event.close_time,
                outcome="published",
                fingerprint_ref=FingerprintRef(fingerprint.correlation_id),
            )
        )
        return None

    def _finish_no_trade(
        self,
        *,
        correlation_id: str,
        event: CandleClosed,
        reason_codes: tuple[str, ...],
        config_version: str | None,
        strategy_version: str = "",
    ) -> NoTradeRecorded:
        no_trade = self._record_no_trade(
            correlation_id=correlation_id, event=event, reason_codes=reason_codes
        )
        fingerprint = self._build_and_record_fingerprint(
            correlation_id=correlation_id,
            event=event,
            config_version=config_version or "unconfigured",
            strategy_version=strategy_version,
            risk_profile_version="",
        )
        audit.record_event(
            correlation_id=correlation_id,
            event_type="RunClosed",
            payload={"outcome": "no_trade", "fingerprint_ref": correlation_id},
        )
        self._bus.publish(no_trade)
        self._bus.publish(
            RunCompleted(
                correlation_id=CorrelationId(correlation_id),
                evaluation_time=event.close_time,
                outcome="no_trade",
                fingerprint_ref=FingerprintRef(fingerprint.correlation_id),
            )
        )
        return no_trade

    def _record_no_trade(
        self, *, correlation_id: str, event: CandleClosed, reason_codes: tuple[str, ...]
    ) -> NoTradeRecorded:
        record_id = new_id()
        record_no_trade(
            record_id=record_id,
            correlation_id=correlation_id,
            reason_codes=reason_codes,
        )
        no_trade = NoTradeRecorded(
            correlation_id=CorrelationId(correlation_id),
            evaluation_time=event.close_time,
            record_id=RecordId(record_id),
            reason_codes=reason_codes,
        )
        audit.record_event(
            correlation_id=correlation_id,
            event_type="NoTradeRecorded",
            payload={"record_id": record_id, "reason_codes": list(reason_codes)},
        )
        return no_trade

    def _build_and_record_fingerprint(
        self,
        *,
        correlation_id: str,
        event: CandleClosed,
        config_version: str,
        strategy_version: str,
        risk_profile_version: str,
    ) -> ReproducibilityFingerprint:
        fingerprint = ReproducibilityFingerprint(
            correlation_id=correlation_id,
            clock_mode=self._clock.mode,
            evaluation_time=event.close_time,
            source_candle_ids=(event.candle_id,),
            configuration_version=config_version,
            dataset_versions=self._dataset_manifest_id,
            application_commit_hash=get_application_commit_hash(),
            strategy_version=strategy_version or None,
            risk_profile_version=risk_profile_version or None,
            feature_engine_version=CURRENT_FEATURE_ENGINE_VERSION,
            feature_vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
        )
        record_fingerprint(fingerprint)
        return fingerprint
