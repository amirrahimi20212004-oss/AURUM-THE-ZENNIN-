"""Persistence for the `decisions` schema (pipeline's own records —
docs/03 §3). Public interface; other code imports from
`aurum_core.pipeline`, never `aurum_core.pipeline.models`/`db` directly.
"""

from datetime import UTC, datetime

from aurum_contracts import DecimalValue
from sqlalchemy import select

from aurum_core.pipeline.db import session_scope
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.models import (
    EligibilityResultRow,
    FingerprintRow,
    NoTradeRecordRow,
    RankingResultRow,
    RiskDecisionRefRow,
    SetupCandidateRow,
    ValidationResultRow,
)
from aurum_core.risk import compute_candidate_params_hash
from aurum_core.strategies.framework import SetupCandidate


def record_no_trade(
    *, record_id: str, correlation_id: str, reason_codes: tuple[str, ...]
) -> None:
    with session_scope() as session:
        session.add(
            NoTradeRecordRow(
                record_id=record_id,
                correlation_id=correlation_id,
                reason_codes=list(reason_codes),
                recorded_at=datetime.now(UTC),
            )
        )


def record_fingerprint(fingerprint: ReproducibilityFingerprint) -> None:
    with session_scope() as session:
        session.add(
            FingerprintRow(
                correlation_id=fingerprint.correlation_id,
                clock_mode=fingerprint.clock_mode,
                evaluation_time=fingerprint.evaluation_time,
                source_candle_ids=list(fingerprint.source_candle_ids),
                configuration_version=fingerprint.configuration_version,
                dataset_versions=fingerprint.dataset_versions,
                application_commit_hash=fingerprint.application_commit_hash,
                strategy_version=fingerprint.strategy_version,
                risk_profile_version=fingerprint.risk_profile_version,
                feature_definition_version=fingerprint.feature_definition_version,
                feature_engine_version=fingerprint.feature_engine_version,
                feature_schema_version=fingerprint.feature_schema_version,
                feature_vector_schema_version=fingerprint.feature_vector_schema_version,
                feature_configuration_version=fingerprint.feature_configuration_version,
                news_calendar_version=fingerprint.news_calendar_version,
                rng_seed=fingerprint.rng_seed,
                recorded_at=datetime.now(UTC),
            )
        )


def get_fingerprint(correlation_id: str) -> ReproducibilityFingerprint:
    """Read a persisted fingerprint back — used by the replay-determinism
    test (T-REPLAY) to prove two runs on the same fixture produce
    byte-identical fingerprints."""
    with session_scope() as session:
        row = session.get(FingerprintRow, correlation_id)
        if row is None:
            raise LookupError(f"no fingerprint for correlation_id {correlation_id!r}")
        return ReproducibilityFingerprint(
            correlation_id=row.correlation_id,
            clock_mode=row.clock_mode,
            evaluation_time=row.evaluation_time,
            source_candle_ids=tuple(row.source_candle_ids),
            configuration_version=row.configuration_version,
            dataset_versions=row.dataset_versions,
            application_commit_hash=row.application_commit_hash,
            strategy_version=row.strategy_version,
            risk_profile_version=row.risk_profile_version,
            feature_definition_version=row.feature_definition_version,
            feature_engine_version=row.feature_engine_version,
            feature_schema_version=row.feature_schema_version,
            feature_vector_schema_version=row.feature_vector_schema_version,
            feature_configuration_version=row.feature_configuration_version,
            news_calendar_version=row.news_calendar_version,
            rng_seed=row.rng_seed,
        )


def get_no_trade_reason_codes(record_id: str) -> tuple[str, ...]:
    with session_scope() as session:
        row = session.get(NoTradeRecordRow, record_id)
        if row is None:
            raise LookupError(f"no no_trade_record for record_id {record_id!r}")
        return tuple(row.reason_codes)


def record_setup_candidate(*, correlation_id: str, candidate: SetupCandidate) -> None:
    with session_scope() as session:
        session.add(
            SetupCandidateRow(
                correlation_id=correlation_id,
                strategy_id=candidate.strategy_id,
                strategy_version=candidate.strategy_version,
                direction=candidate.direction,
                entry_type=candidate.entry_type,
                entry_price_mantissa=candidate.entry_price.mantissa,
                entry_price_scale=candidate.entry_price.scale,
                stop_price_mantissa=candidate.stop_price.mantissa,
                stop_price_scale=candidate.stop_price.scale,
                target_price_mantissa=candidate.target_price.mantissa,
                target_price_scale=candidate.target_price.scale,
                trigger_candle_id=candidate.trigger_candle_id,
                source_candle_ids=list(candidate.source_candle_ids),
                rule_trace=list(candidate.rule_trace),
                candidate_params_hash=compute_candidate_params_hash(candidate),
                recorded_at=datetime.now(UTC),
            )
        )


def get_setup_candidate(correlation_id: str) -> dict[str, object]:
    with session_scope() as session:
        row = session.execute(
            select(SetupCandidateRow).where(
                SetupCandidateRow.correlation_id == correlation_id
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no setup_candidate for correlation_id {correlation_id!r}"
            )
        return {
            "correlation_id": row.correlation_id,
            "strategy_id": row.strategy_id,
            "strategy_version": row.strategy_version,
            "direction": row.direction,
            "entry_type": row.entry_type,
            "trigger_candle_id": row.trigger_candle_id,
            "source_candle_ids": tuple(row.source_candle_ids),
            "rule_trace": tuple(row.rule_trace),
            "candidate_params_hash": row.candidate_params_hash,
        }


def list_setup_candidates(correlation_id: str) -> list[dict[str, object]]:
    """All candidates proposed during one run (Milestone 5: many
    strategies may each propose one per cycle) — unlike
    `get_setup_candidate`, never assumes exactly one row."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(SetupCandidateRow).where(
                    SetupCandidateRow.correlation_id == correlation_id
                )
            )
            .scalars()
            .all()
        )
        return [
            {
                "correlation_id": row.correlation_id,
                "strategy_id": row.strategy_id,
                "strategy_version": row.strategy_version,
                "direction": row.direction,
                "entry_type": row.entry_type,
                "entry_price": DecimalValue(
                    mantissa=row.entry_price_mantissa, scale=row.entry_price_scale
                ).as_decimal_string(),
                "stop_price": DecimalValue(
                    mantissa=row.stop_price_mantissa, scale=row.stop_price_scale
                ).as_decimal_string(),
                "target_price": DecimalValue(
                    mantissa=row.target_price_mantissa, scale=row.target_price_scale
                ).as_decimal_string(),
                "trigger_candle_id": row.trigger_candle_id,
                "source_candle_ids": tuple(row.source_candle_ids),
                "rule_trace": tuple(row.rule_trace),
                "candidate_params_hash": row.candidate_params_hash,
            }
            for row in rows
        ]


def list_setup_candidates_for_strategy(strategy_id: str) -> list[dict[str, object]]:
    """Every candidate ever proposed by `strategy_id`, across every run —
    used to enforce DOC-14 C-08/OD-6's "one attempt per leg" at the
    pipeline layer (see `pipeline.validation`'s module docstring): the
    strategy itself is stateless (DOC-14 §6 P-01), so *this* history is
    the only place "have we already tried this leg" can be answered."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(SetupCandidateRow).where(
                    SetupCandidateRow.strategy_id == strategy_id
                )
            )
            .scalars()
            .all()
        )
        return [
            {
                "strategy_id": row.strategy_id,
                "source_candle_ids": tuple(row.source_candle_ids),
                "candidate_params_hash": row.candidate_params_hash,
            }
            for row in rows
        ]


def record_eligibility_result(
    *,
    correlation_id: str,
    strategy_id: str,
    strategy_version: str,
    status: str,
    reason_codes: tuple[str, ...],
) -> None:
    with session_scope() as session:
        session.add(
            EligibilityResultRow(
                correlation_id=correlation_id,
                strategy_id=strategy_id,
                strategy_version=strategy_version,
                status=status,
                reason_codes=list(reason_codes),
                recorded_at=datetime.now(UTC),
            )
        )


def list_eligibility_results(correlation_id: str) -> list[dict[str, object]]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(EligibilityResultRow).where(
                    EligibilityResultRow.correlation_id == correlation_id
                )
            )
            .scalars()
            .all()
        )
        return [
            {
                "strategy_id": row.strategy_id,
                "strategy_version": row.strategy_version,
                "status": row.status,
                "reason_codes": tuple(row.reason_codes),
            }
            for row in rows
        ]


def record_validation_result(
    *,
    correlation_id: str,
    setup_id: str,
    strategy_id: str,
    strategy_version: str,
    status: str,
    reason_codes: tuple[str, ...],
) -> None:
    with session_scope() as session:
        session.add(
            ValidationResultRow(
                correlation_id=correlation_id,
                setup_id=setup_id,
                strategy_id=strategy_id,
                strategy_version=strategy_version,
                status=status,
                reason_codes=list(reason_codes),
                recorded_at=datetime.now(UTC),
            )
        )


def list_validation_results(correlation_id: str) -> list[dict[str, object]]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationResultRow).where(
                    ValidationResultRow.correlation_id == correlation_id
                )
            )
            .scalars()
            .all()
        )
        return [
            {
                "setup_id": row.setup_id,
                "strategy_id": row.strategy_id,
                "strategy_version": row.strategy_version,
                "status": row.status,
                "reason_codes": tuple(row.reason_codes),
            }
            for row in rows
        ]


def record_ranking_result(
    *,
    correlation_id: str,
    setup_id: str,
    strategy_id: str,
    strategy_version: str,
    status: str,
    rank: int | None,
    reason_codes: tuple[str, ...],
    ranking_policy_version: str,
) -> None:
    with session_scope() as session:
        session.add(
            RankingResultRow(
                correlation_id=correlation_id,
                setup_id=setup_id,
                strategy_id=strategy_id,
                strategy_version=strategy_version,
                status=status,
                rank=rank,
                reason_codes=list(reason_codes),
                ranking_policy_version=ranking_policy_version,
                recorded_at=datetime.now(UTC),
            )
        )


def list_ranking_results(correlation_id: str) -> list[dict[str, object]]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(RankingResultRow).where(
                    RankingResultRow.correlation_id == correlation_id
                )
            )
            .scalars()
            .all()
        )
        return [
            {
                "setup_id": row.setup_id,
                "strategy_id": row.strategy_id,
                "strategy_version": row.strategy_version,
                "status": row.status,
                "rank": row.rank,
                "reason_codes": tuple(row.reason_codes),
                "ranking_policy_version": row.ranking_policy_version,
            }
            for row in rows
        ]


def record_risk_decision_ref(
    *,
    correlation_id: str,
    candidate_params_hash: str,
    risk_profile_version: str,
    decision: str,
) -> None:
    with session_scope() as session:
        session.add(
            RiskDecisionRefRow(
                correlation_id=correlation_id,
                candidate_params_hash=candidate_params_hash,
                risk_profile_version=risk_profile_version,
                decision=decision,
                recorded_at=datetime.now(UTC),
            )
        )


def get_risk_decision_ref(correlation_id: str) -> dict[str, object]:
    with session_scope() as session:
        row = session.execute(
            select(RiskDecisionRefRow).where(
                RiskDecisionRefRow.correlation_id == correlation_id
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no risk_decision_ref for correlation_id {correlation_id!r}"
            )
        return {
            "correlation_id": row.correlation_id,
            "candidate_params_hash": row.candidate_params_hash,
            "risk_profile_version": row.risk_profile_version,
            "decision": row.decision,
        }
