"""Ultron Coordinator: per-candle state machine (docs/03 §5.3).

Milestone 5 makes this the **multi-strategy Opportunity Engine**:
`CandleClosed` -> run opened (audit) -> data-availability gate ->
Strategy Eligibility Engine (`pipeline.eligibility`, one decision per
*registered* strategy, always with reason codes) -> strategy invocation
(every eligible strategy evaluates independently — no "first wins"
short-circuit) -> Candidate Validation (`pipeline.validation`, every
candidate persisted regardless of outcome) -> Opportunity Ranking
Engine (`pipeline.ranking`, at most one winner) -> risk evaluation on
the winner only -> `NoTradeRecorded` / `CandidateVetoed` / trade_sink ->
reproducibility fingerprint -> run closed (audit) -> `RunCompleted`.

This is still the *one* code path live and backtest processing share
(P-03) — `research.backtest` drives this exact class over
`HistoricalReplayer` + `SimulatedClock`; nothing here branches on
`clock.mode` to change a decision, except the one place the Eligibility
Engine is *designed* to: `clock.mode == "real"` is what makes a
research-only `activation_state` (Trend Pullback's, permanently) fail
closed, never a branch in this file.

AI advisory review (docs/03 §5.3's `AG` step) is not implemented:
`ai_gateway` does not exist and is unreachable from this module by
import rule (P-04/P-09) regardless — its absence is honest, not a faked
pass, exactly like Milestone 1's original health-gates comment.
"""

from collections.abc import Mapping
from datetime import timedelta
from typing import Any, cast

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
    CURRENT_FEATURE_VERSIONS,
    FEATURE_VECTOR_SCHEMA_VERSION,
    FeatureEngine,
    FeatureView,
    RegimeEngine,
    build_feature_view,
    classify_session,
    evaluate_news_context,
    get_latest_regime_record,
    persist_regime_record,
)
from aurum_core.marketdata import TIMEFRAME_SECONDS, build_market_view
from aurum_core.pipeline.candidates import (
    EvaluatedSetupCandidate,
    evaluate_candidate_reference,
)
from aurum_core.pipeline.eligibility import (
    EligibilityContext,
    EligibilityResult,
    evaluate_eligibility,
)
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.ranking import RankingCandidateInput, rank_opportunities
from aurum_core.pipeline.repository import (
    list_setup_candidates_for_strategy,
    record_eligibility_result,
    record_fingerprint,
    record_no_trade,
    record_ranking_result,
    record_risk_decision_ref,
    record_setup_candidate,
    record_validation_result,
)
from aurum_core.pipeline.trade_sink import TradeSink
from aurum_core.pipeline.validation import ValidationContext, validate_candidate
from aurum_core.registry import (
    ensure_phase1_empty_configuration_version,
    get_configuration_version_payload,
    get_latest_strategy_state,
    get_strategy,
)
from aurum_core.risk import RiskApproval, RiskEvaluator, RiskVeto, persist_risk_decision
from aurum_core.strategies.framework import NoTrade, StrategyContext, StrategyInterface

_NO_STRATEGIES_ENABLED_REASON = "NO_STRATEGIES_ENABLED"
_DATA_UNAVAILABLE_REASON = "DATA_UNAVAILABLE"
_STRATEGY_NO_TRADE_REASON = "STRATEGY_NO_TRADE"
_UNKNOWN_FEATURE_STATUS = "UNKNOWN_FEATURE"
"""A strategy declared a `required_features` entry the Feature Engine does
not define. Distinct from `"UNAVAILABLE"` (a feature the engine *does*
define but has not computed at or before this instant) because the two
have different causes and different fixes: this one is a registration
error, not a data condition. Both are non-`"OK"`, so either way the
strategy is ineligible — fail-closed (P-08)."""


def _resolve_feature_status(
    feature_view: FeatureView, *, feature_id: str, instrument: str
) -> str:
    """One `required_features` entry's status at this evaluation instant.

    The version is read from `intelligence.CURRENT_FEATURE_VERSIONS`, the
    engine's own derived `(feature_id -> version)` map, never a literal.
    This previously hard-coded `"v1"`, which silently and permanently
    made any strategy requiring a non-`v1` feature ineligible: `ema_
    close_1h` went `v1` -> `v2`, no `v1` row has ever existed for it, and
    `FeatureView.feature` matches `definition_version` exactly — so the
    lookup could never resolve on any corpus, at any warm-up depth. The
    strategy simply produced nothing, which is exactly the "silently
    broken" failure `docs/14` §21 names as a thing to watch for.

    An unrecognised `feature_id` returns `_UNKNOWN_FEATURE_STATUS` rather
    than guessing a version or falling back to a default: the engine is
    the only authority on what version a feature is at, and a strategy
    requiring a feature the engine does not define must never be treated
    as satisfiable.
    """
    version = CURRENT_FEATURE_VERSIONS.get(feature_id)
    if version is None:
        return _UNKNOWN_FEATURE_STATUS
    served = feature_view.feature(
        feature_id=feature_id, version=version, instrument=instrument
    )
    return served.entry.status if served is not None else "UNAVAILABLE"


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
        configuration_version: str | None = None,
    ) -> None:
        self._clock = clock
        self._bus = bus
        self._dataset_manifest_id = dataset_manifest_id
        self._instrument = instrument
        self._strategy_registry = strategy_registry
        self._risk_evaluator = risk_evaluator
        self._trade_sink = trade_sink
        self._strategy_parameters = strategy_parameters or {}
        self._configuration_version = configuration_version
        """Which registered configuration version this coordinator runs, i.e.
        which strategies are enabled (`registry.register_configuration_
        version`). `None` keeps the Milestone-1 walking-skeleton default —
        `phase1-empty-config-v1`, zero strategies enabled — which is what this
        class hard-coded before the parameter existed, so every existing caller
        behaves byte-identically. A caller that actually wants a strategy to run
        must name a version; there is deliberately no implicit 'latest'."""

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

        config_version = (
            self._configuration_version
            if self._configuration_version is not None
            else ensure_phase1_empty_configuration_version()
        )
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

        session_id = classify_session(event.close_time)
        # `calendar=None` -> `calendar_status="unavailable"` (docs/12 §7):
        # no calendar vendor is configured yet (B-10 Phase 2), and passing
        # `EMPTY_CALENDAR` here would assert a "verified clear" window
        # Aurum cannot demonstrate.
        news_context = evaluate_news_context(evaluation_time=event.close_time)
        regime_id = regime_record.regime

        eligible_candidates: list[EvaluatedSetupCandidate] = []
        ranking_inputs: list[RankingCandidateInput] = []
        no_trade_reason_codes: list[str] = []
        last_strategy_ref = ""
        known_setup_ids_this_run: set[str] = set()

        for strategy_id in enabled_strategy_ids:
            if strategy_id not in self._strategy_registry:
                raise KeyError(
                    f"strategy_id {strategy_id!r} is enabled in configuration "
                    f"{config_version!r} but not present in the injected strategy_registry"
                )
            strategy = self._strategy_registry[strategy_id]
            last_strategy_ref = f"{strategy.strategy_id}:{strategy.strategy_version}"

            registration: Mapping[str, Any] | None
            state: Mapping[str, Any] | None
            try:
                registration = get_strategy(
                    strategy_id=strategy.strategy_id, version=strategy.strategy_version
                )
            except LookupError:
                registration = None
                state = None
                eligibility = EligibilityResult(
                    strategy_id=strategy.strategy_id,
                    strategy_version=strategy.strategy_version,
                    status="unavailable",
                    reason_codes=("NOT_REGISTERED",),
                )
            else:
                state = get_latest_strategy_state(
                    strategy_id=strategy.strategy_id, version=strategy.strategy_version
                )
                feature_statuses = {
                    feature_id: _resolve_feature_status(
                        feature_view,
                        feature_id=feature_id,
                        instrument=self._instrument,
                    )
                    for feature_id in registration["required_features"]
                }
                eligibility = evaluate_eligibility(
                    registration=registration,
                    state=state,
                    clock_mode=self._clock.mode,
                    context=EligibilityContext(
                        regime=regime_id,
                        session=session_id,
                        feature_statuses=feature_statuses,
                        data_quality_ok=True,
                        news_context=news_context,
                    ),
                )

            record_eligibility_result(
                correlation_id=correlation_id,
                strategy_id=eligibility.strategy_id,
                strategy_version=eligibility.strategy_version,
                status=eligibility.status,
                reason_codes=eligibility.reason_codes,
            )
            audit.record_event(
                correlation_id=correlation_id,
                event_type="EligibilityEvaluated",
                payload={
                    "strategy_id": eligibility.strategy_id,
                    "status": eligibility.status,
                    "reason_codes": list(eligibility.reason_codes),
                },
            )
            if eligibility.status != "eligible":
                no_trade_reason_codes.extend(eligibility.reason_codes)
                continue
            assert (
                registration is not None and state is not None
            )  # guaranteed by "eligible"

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
                no_trade_reason_codes.extend(output.reason_codes)
                continue

            candidate = output
            evaluated = evaluate_candidate_reference(
                candidate=candidate, correlation_id=correlation_id
            )

            # DOC-14 C-08/OD-6's "one attempt per leg" is a *cross-cycle*
            # check (has this leg ever produced a candidate before?) — the
            # strategy itself is stateless (DOC-14 §6 P-01), so this
            # history is its only memory. Exact-hash duplicates
            # (`known_setup_ids`), by contrast, are only checked *within
            # this run* (candidates proposed by earlier strategies in
            # this same cycle) — an identical price setup recurring in a
            # later, independent cycle is a new opportunity, not a
            # duplicate of one from the past.
            prior_leg_refs = [
                cast("tuple[str, ...]", row["source_candle_ids"])
                for row in list_setup_candidates_for_strategy(strategy.strategy_id)
            ]
            known_leg_keys = frozenset(
                (strategy.strategy_id, leg_refs[0], leg_refs[1])
                for leg_refs in prior_leg_refs
                if len(leg_refs) >= 2
            )
            record_setup_candidate(correlation_id=correlation_id, candidate=candidate)

            validation = validate_candidate(
                candidate=evaluated,
                registration=registration,
                context=ValidationContext(
                    current_time=event.close_time,
                    regime=regime_id,
                    session=session_id,
                    feature_statuses=feature_statuses,
                    data_quality_ok=True,
                    news_context=news_context,
                    account_restricted=False,
                    risk_profile_version=self._risk_evaluator.risk_profile_version,
                    known_setup_ids=frozenset(known_setup_ids_this_run),
                    known_leg_keys=known_leg_keys,
                ),
            )
            known_setup_ids_this_run.add(evaluated.setup_id)
            record_validation_result(
                correlation_id=correlation_id,
                setup_id=validation.setup_id,
                strategy_id=validation.strategy_id,
                strategy_version=validation.strategy_version,
                status=validation.status,
                reason_codes=validation.reason_codes,
            )
            if validation.status != "accepted":
                no_trade_reason_codes.extend(validation.reason_codes)
                continue

            eligible_candidates.append(evaluated)
            ranking_inputs.append(
                RankingCandidateInput(
                    evaluated=evaluated,
                    validation_status=state["validation_status"],
                    health_state=state["health_state"],
                    news_in_blackout=news_context.in_blackout,
                )
            )

        ranking_result = rank_opportunities(
            candidates=ranking_inputs, evaluation_time=event.close_time
        )
        for ranked in ranking_result.ranked_candidates:
            record_ranking_result(
                correlation_id=correlation_id,
                setup_id=ranked.setup_id,
                strategy_id=ranked.strategy_id,
                strategy_version=ranked.strategy_version,
                status=ranked.status,
                rank=ranked.rank,
                reason_codes=ranked.reason_codes,
                ranking_policy_version=ranking_result.ranking_policy_version,
            )
        audit.record_event(
            correlation_id=correlation_id,
            event_type="OpportunityRanked",
            payload={
                "winner_setup_id": (
                    ranking_result.winner.setup_id if ranking_result.winner else None
                ),
                "candidates_considered": len(ranking_result.ranked_candidates),
            },
        )

        if ranking_result.winner is None:
            return self._finish_no_trade(
                correlation_id=correlation_id,
                event=event,
                reason_codes=(
                    _STRATEGY_NO_TRADE_REASON,
                    *no_trade_reason_codes,
                    *ranking_result.no_trade_reason_codes,
                ),
                config_version=config_version,
                strategy_version=last_strategy_ref,
            )

        winner_evaluated = next(
            c
            for c in eligible_candidates
            if c.setup_id == ranking_result.winner.setup_id
        )
        candidate = winner_evaluated.raw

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
                strategy_version=candidate.strategy_id
                + ":"
                + candidate.strategy_version,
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
            strategy_version=candidate.strategy_id + ":" + candidate.strategy_version,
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
