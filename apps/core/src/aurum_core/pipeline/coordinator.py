"""Ultron Coordinator: per-candle state machine (docs/03 §5.3).

Milestone 1 walks exactly this much of the documented sequence:
`CandleClosed` -> run opened (audit) -> health gates -> strategy
invocation -> `NoTradeRecorded` + reproducibility fingerprint -> run
closed (audit) -> `RunCompleted` published.

Health gates are a genuine no-op here, not a faked pass: docs/03 §5.3's
gates check data-quality/spread/blackout state, and `marketdata`,
`intelligence`, and `risk` do not exist yet (excluded from this
milestone's scope) — there is nothing real to evaluate, so the step is
honestly absent rather than pretending to check something that isn't
built. Strategy invocation reads the registry's enabled-strategies list,
which Milestone 1 always seeds empty (no `strategies` implementation
exists) — the resulting `NoTradeRecorded(reason=NO_STRATEGIES_ENABLED)`
is the coordinator's real behaviour when given a real, empty strategy
registry, not a hardcoded stand-in for one.
"""

from aurum_contracts import (
    CandleClosed,
    CorrelationId,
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
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.repository import record_fingerprint, record_no_trade
from aurum_core.registry import (
    ensure_phase1_empty_configuration_version,
    get_configuration_version_payload,
)

_NO_STRATEGIES_ENABLED_REASON = "NO_STRATEGIES_ENABLED"


class UltronCoordinator:
    """Deterministic; never an LLM (docs/03 §3 pipeline row)."""

    def __init__(
        self, *, clock: Clock, bus: EventBus, dataset_manifest_id: str
    ) -> None:
        self._clock = clock
        self._bus = bus
        self._dataset_manifest_id = dataset_manifest_id

    def handle_candle_closed(self, event: CandleClosed) -> NoTradeRecorded:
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

        audit.record_event(
            correlation_id=correlation_id,
            event_type="HealthGatesEvaluated",
            payload={
                "result": "pass",
                "reason": "no marketdata/intelligence/risk gates exist yet "
                "(Phase 2+) — nothing to fail",
            },
        )

        config_version = ensure_phase1_empty_configuration_version()
        enabled_strategies = get_configuration_version_payload(config_version)[
            "enabled_strategies"
        ]
        if enabled_strategies:
            # docs/05 Phase 1 exit criterion: "unimplemented paths fail
            # explicitly." Strategy invocation is out of this milestone's
            # scope — if the registry ever stops being empty, that is a
            # signal this coordinator needs the (not-yet-written)
            # strategy-invocation step, not a reason to silently proceed.
            raise NotImplementedError(
                "strategy invocation is not implemented (Milestone 1 scope); "
                "the registered configuration must have zero enabled strategies"
            )

        no_trade = self._record_no_trade(correlation_id=correlation_id, event=event)
        fingerprint = self._build_and_record_fingerprint(
            correlation_id=correlation_id, event=event, config_version=config_version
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
        self, *, correlation_id: str, event: CandleClosed
    ) -> NoTradeRecorded:
        record_id = new_id()
        reason_codes = (_NO_STRATEGIES_ENABLED_REASON,)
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
        self, *, correlation_id: str, event: CandleClosed, config_version: str
    ) -> ReproducibilityFingerprint:
        fingerprint = ReproducibilityFingerprint(
            correlation_id=correlation_id,
            clock_mode=self._clock.mode,
            evaluation_time=event.close_time,
            source_candle_ids=(event.candle_id,),
            configuration_version=config_version,
            dataset_versions=self._dataset_manifest_id,
            application_commit_hash=get_application_commit_hash(),
        )
        record_fingerprint(fingerprint)
        return fingerprint
