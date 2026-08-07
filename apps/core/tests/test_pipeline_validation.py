"""Candidate Validation tests (Milestone 5): every check
(feature completeness, data quality, regime/session compatibility, news
restrictions, staleness, duplicate/leg suppression, execution viability,
reward/risk geometry, account restrictions, risk preconditions) and the
"nothing disappears" contract (rejected candidates still get a
`ValidationResult`, never an exception). Pure function — no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

from aurum_core.intelligence import EMPTY_CALENDAR, evaluate_news_context
from aurum_core.pipeline.candidates import EvaluatedSetupCandidate
from aurum_core.pipeline.validation import ValidationContext, validate_candidate
from aurum_core.strategies.framework import SetupCandidate

_EVAL_TIME = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
_NEWS_CLEAR = evaluate_news_context(evaluation_time=_EVAL_TIME, calendar=EMPTY_CALENDAR)

_REGISTRATION = {
    "strategy_id": "test-strategy",
    "version": "v1",
    "supported_regimes": ["bull_trend"],
    "prohibited_regimes": ["uncertain"],
    "supported_sessions": [],
    "required_features": ["atr"],
    "required_news_context": [],
}


def _candidate(
    *,
    entry: str = "1900",
    stop: str = "1895",
    target: str = "1910",
    trigger_candle_id: str = "c-trigger",
    source_candle_ids: tuple[str, ...] = ("c-a", "c-b"),
    entry_valid_until: datetime = _EVAL_TIME + timedelta(minutes=5),
    evaluation_time: datetime = _EVAL_TIME,
) -> SetupCandidate:
    return SetupCandidate(
        strategy_id="test-strategy",
        strategy_version="v1",
        direction="long",
        entry_type="stop",
        entry_price=DecimalValue.from_decimal(Decimal(entry), scale=4),
        stop_price=DecimalValue.from_decimal(Decimal(stop), scale=4),
        target_price=DecimalValue.from_decimal(Decimal(target), scale=4),
        entry_valid_until=entry_valid_until,
        trigger_candle_id=trigger_candle_id,
        source_candle_ids=source_candle_ids,
        rule_trace=("R-01",),
        parameters_used=(),
        regime_record_ref=None,
        feature_vector_ref=None,
        evaluation_time=evaluation_time,
    )


def _context(**overrides: object) -> ValidationContext:
    defaults: dict[str, object] = {
        "current_time": _EVAL_TIME,
        "regime": "bull_trend",
        "session": "london",
        "feature_statuses": {"atr": "OK"},
        "data_quality_ok": True,
        "news_context": _NEWS_CLEAR,
        "account_restricted": False,
        "risk_profile_version": "v0-unapproved-no-sizing-model",
    }
    defaults.update(overrides)
    return ValidationContext(**defaults)  # type: ignore[arg-type]


def test_valid_candidate_is_accepted() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-1")
    result = validate_candidate(
        candidate=evaluated, registration=_REGISTRATION, context=_context()
    )
    assert result.status == "accepted"
    assert result.reason_codes == ("ALL_CHECKS_PASSED",)


def test_missing_required_feature_is_rejected() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-2")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(feature_statuses={"atr": "WARMUP"}),
    )
    assert result.status == "rejected"
    assert "FEATURE_INCOMPLETE" in result.reason_codes


def test_data_quality_insufficient_is_rejected() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-3")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(data_quality_ok=False),
    )
    assert result.status == "rejected"
    assert "DATA_QUALITY_INSUFFICIENT" in result.reason_codes


def test_regime_incompatible_is_rejected() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-4")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(regime="bear_trend"),
    )
    assert result.status == "rejected"
    assert "REGIME_INCOMPATIBLE" in result.reason_codes


def test_session_incompatible_is_rejected() -> None:
    registration = dict(_REGISTRATION, supported_sessions=["asian"])
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-5")
    result = validate_candidate(
        candidate=evaluated,
        registration=registration,
        context=_context(session="london"),
    )
    assert result.status == "rejected"
    assert "SESSION_INCOMPATIBLE" in result.reason_codes


def test_news_blackout_is_rejected_when_strategy_requires_news_context() -> None:
    registration = dict(_REGISTRATION, required_news_context=["macro_blackout"])
    from aurum_core.intelligence import NewsEvent

    blackout_news = evaluate_news_context(
        evaluation_time=_EVAL_TIME,
        calendar=(
            NewsEvent(
                event_id="e1",
                event_class="NFP",
                severity="high",
                scheduled_at=_EVAL_TIME,
                blackout_before=timedelta(minutes=5),
                blackout_after=timedelta(minutes=5),
            ),
        ),
    )
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-6")
    result = validate_candidate(
        candidate=evaluated,
        registration=registration,
        context=_context(news_context=blackout_news),
    )
    assert result.status == "rejected"
    assert "NEWS_BLACKOUT_ACTIVE" in result.reason_codes


def test_stale_setup_is_rejected_against_current_pipeline_clock() -> None:
    candidate = _candidate(entry_valid_until=_EVAL_TIME + timedelta(minutes=1))
    evaluated = EvaluatedSetupCandidate(raw=candidate, correlation_id="corr-7")
    later = _EVAL_TIME + timedelta(minutes=10)
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(current_time=later),
    )
    assert result.status == "rejected"
    assert "SETUP_STALE" in result.reason_codes


def test_duplicate_setup_id_is_rejected() -> None:
    candidate = _candidate()
    evaluated = EvaluatedSetupCandidate(raw=candidate, correlation_id="corr-8")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(known_setup_ids=frozenset({evaluated.setup_id})),
    )
    assert result.status == "rejected"
    assert "DUPLICATE_SETUP" in result.reason_codes


def test_duplicate_leg_is_rejected() -> None:
    candidate = _candidate(source_candle_ids=("leg-a", "leg-b"))
    evaluated = EvaluatedSetupCandidate(raw=candidate, correlation_id="corr-9")
    assert evaluated.leg_key == ("test-strategy", "leg-a", "leg-b")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(known_leg_keys=frozenset({evaluated.leg_key})),
    )
    assert result.status == "rejected"
    assert "DUPLICATE_LEG" in result.reason_codes


def test_market_closed_is_rejected() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-10")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(session="closed"),
    )
    assert result.status == "rejected"
    assert "MARKET_CLOSED" in result.reason_codes


def test_account_restricted_is_rejected() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-11")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(account_restricted=True),
    )
    assert result.status == "rejected"
    assert "ACCOUNT_RESTRICTED" in result.reason_codes


def test_no_risk_profile_configured_is_rejected() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-12")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(risk_profile_version=None),
    )
    assert result.status == "rejected"
    assert "NO_RISK_PROFILE_CONFIGURED" in result.reason_codes


def test_multiple_simultaneous_failures_are_all_reported() -> None:
    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-13")
    result = validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=_context(
            data_quality_ok=False, account_restricted=True, session="closed"
        ),
    )
    assert result.status == "rejected"
    assert {"DATA_QUALITY_INSUFFICIENT", "ACCOUNT_RESTRICTED", "MARKET_CLOSED"} <= set(
        result.reason_codes
    )


def test_validation_result_requires_at_least_one_reason_code() -> None:
    with pytest.raises(ValueError, match="reason_codes"):
        from aurum_core.pipeline.validation import ValidationResult

        ValidationResult(
            strategy_id="s",
            strategy_version="v1",
            setup_id="hash",
            status="accepted",
            reason_codes=(),
        )


def test_unavailable_calendar_rejects_candidate_when_strategy_requires_news() -> None:
    """`docs/12` §8: the identical fail-closed rule on the candidate
    path, so a candidate produced while a calendar was reachable cannot
    be validated after it became unavailable."""
    registration = dict(_REGISTRATION, required_news_context=["macro_blackout"])
    calendar_unavailable = evaluate_news_context(evaluation_time=_EVAL_TIME)
    assert calendar_unavailable.calendar_status == "unavailable"

    evaluated = EvaluatedSetupCandidate(raw=_candidate(), correlation_id="corr-m69")
    result = validate_candidate(
        candidate=evaluated,
        registration=registration,
        context=_context(news_context=calendar_unavailable),
    )
    assert result.status == "rejected"
    assert "NEWS_CALENDAR_UNAVAILABLE" in result.reason_codes
