"""Strategy Eligibility Engine tests (Milestone 5): every outcome
(`eligible`, `unavailable`, `suspended`, `ineligible`) with deterministic
reason codes. Pure function — no database required.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.intelligence import EMPTY_CALENDAR, NewsEvent, evaluate_news_context
from aurum_core.pipeline.eligibility import EligibilityContext, evaluate_eligibility

_NEWS_CLEAR = evaluate_news_context(
    evaluation_time=datetime(2026, 1, 5, tzinfo=UTC), calendar=EMPTY_CALENDAR
)

_REGISTRATION = {
    "strategy_id": "test-strategy",
    "version": "v1",
    "implementation_status": "implemented",
    "supported_regimes": ["bull_trend", "bear_trend"],
    "prohibited_regimes": ["uncertain"],
    "supported_sessions": [],
    "required_features": ["atr"],
    "required_market_context": [],
    "required_news_context": [],
}

_HEALTHY_LIVE_STATE = {
    "validation_status": "validated",
    "research_status": "not_yet_researched",
    "health_state": "healthy",
    "activation_state": "live_eligible",
}


def _context(**overrides: object) -> EligibilityContext:
    defaults: dict[str, object] = {
        "regime": "bull_trend",
        "session": "london",
        "feature_statuses": {"atr": "OK"},
        "data_quality_ok": True,
        "news_context": _NEWS_CLEAR,
    }
    defaults.update(overrides)
    return EligibilityContext(**defaults)  # type: ignore[arg-type]


def test_not_implemented_strategy_is_unavailable() -> None:
    registration = dict(_REGISTRATION, implementation_status="not_implemented")
    result = evaluate_eligibility(
        registration=registration,
        state=None,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "unavailable"
    assert result.reason_codes == ("NOT_IMPLEMENTED",)


def test_no_recorded_state_is_unavailable() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=None,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "unavailable"
    assert result.reason_codes == ("NO_OPERATIONAL_STATE_RECORDED",)


def test_suspended_health_state_is_suspended() -> None:
    state = dict(_HEALTHY_LIVE_STATE, health_state="suspended")
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=state,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "suspended"
    assert result.reason_codes == ("HEALTH_SUSPENDED",)


def test_unavailable_activation_state_is_unavailable() -> None:
    state = dict(_HEALTHY_LIVE_STATE, activation_state="unavailable")
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=state,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "unavailable"
    assert result.reason_codes == ("ACTIVATION_UNAVAILABLE",)


def test_research_only_strategy_is_ineligible_in_real_clock_mode() -> None:
    """The exact mechanism that keeps Trend Pullback off live trading."""
    state = dict(_HEALTHY_LIVE_STATE, activation_state="research_only")
    result = evaluate_eligibility(
        registration=_REGISTRATION, state=state, clock_mode="real", context=_context()
    )
    assert result.status == "ineligible"
    assert result.reason_codes == ("NOT_LIVE_ELIGIBLE",)


def test_research_only_strategy_is_eligible_in_simulated_clock_mode() -> None:
    state = dict(_HEALTHY_LIVE_STATE, activation_state="research_only")
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=state,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "eligible"


def test_regime_not_supported_is_ineligible() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(regime="balanced_range"),
    )
    assert result.status == "ineligible"
    assert "REGIME_NOT_SUPPORTED" in result.reason_codes


def test_prohibited_regime_is_ineligible() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(regime="uncertain"),
    )
    assert result.status == "ineligible"
    assert "REGIME_PROHIBITED" in result.reason_codes


def test_regime_unavailable_is_ineligible() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(regime=None),
    )
    assert result.status == "ineligible"
    assert "REGIME_UNAVAILABLE" in result.reason_codes


def test_missing_required_feature_is_ineligible() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(feature_statuses={"atr": "WARMUP"}),
    )
    assert result.status == "ineligible"
    assert "REQUIRED_FEATURES_UNAVAILABLE" in result.reason_codes


def test_data_quality_insufficient_is_ineligible() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(data_quality_ok=False),
    )
    assert result.status == "ineligible"
    assert "DATA_QUALITY_INSUFFICIENT" in result.reason_codes


def test_news_blackout_only_gates_strategies_that_declare_news_context() -> None:
    news_blackout = evaluate_news_context(
        evaluation_time=datetime(2026, 1, 5, tzinfo=UTC),
        calendar=(
            NewsEvent(
                event_id="e1",
                event_class="NFP",
                severity="high",
                scheduled_at=datetime(2026, 1, 5, tzinfo=UTC),
                blackout_before=timedelta(minutes=5),
                blackout_after=timedelta(minutes=5),
            ),
        ),
    )
    # required_news_context empty -> blackout is not enforced
    result_indifferent = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(news_context=news_blackout),
    )
    assert result_indifferent.status == "eligible"

    news_sensitive_registration = dict(
        _REGISTRATION, required_news_context=["macro_blackout"]
    )
    result_sensitive = evaluate_eligibility(
        registration=news_sensitive_registration,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(news_context=news_blackout),
    )
    assert result_sensitive.status == "ineligible"
    assert "NEWS_BLACKOUT_ACTIVE" in result_sensitive.reason_codes


def test_degraded_health_is_ineligible() -> None:
    state = dict(_HEALTHY_LIVE_STATE, health_state="degraded")
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=state,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "ineligible"
    assert "HEALTH_DEGRADED" in result.reason_codes


def test_rejected_validation_status_is_ineligible() -> None:
    state = dict(_HEALTHY_LIVE_STATE, validation_status="rejected")
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=state,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "ineligible"
    assert "VALIDATION_REJECTED" in result.reason_codes


def test_all_checks_passed_is_eligible() -> None:
    result = evaluate_eligibility(
        registration=_REGISTRATION,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(),
    )
    assert result.status == "eligible"
    assert result.reason_codes == ("ALL_CHECKS_PASSED",)


def test_unavailable_calendar_gates_news_dependent_strategies_fail_closed() -> None:
    """`docs/12` §7.2: an unavailable calendar blocks a strategy that
    declared it depends on news context, under its own reason code —
    distinct from a known blackout, because the operator response
    differs ("configure a vendor" vs "wait for the window")."""
    calendar_unavailable = evaluate_news_context(
        evaluation_time=datetime(2026, 1, 5, tzinfo=UTC)
    )
    assert calendar_unavailable.calendar_status == "unavailable"

    news_sensitive_registration = dict(
        _REGISTRATION, required_news_context=["macro_blackout"]
    )
    result = evaluate_eligibility(
        registration=news_sensitive_registration,
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(news_context=calendar_unavailable),
    )
    assert result.status == "ineligible"
    assert "NEWS_CALENDAR_UNAVAILABLE" in result.reason_codes
    assert "NEWS_BLACKOUT_ACTIVE" not in result.reason_codes


def test_unavailable_calendar_does_not_gate_news_indifferent_strategies() -> None:
    """`docs/12` §7.3 — blast radius today is zero: every registered
    strategy declares `required_news_context=[]`, so the fail-closed
    rule changes no current decision."""
    calendar_unavailable = evaluate_news_context(
        evaluation_time=datetime(2026, 1, 5, tzinfo=UTC)
    )
    result = evaluate_eligibility(
        registration=_REGISTRATION,  # required_news_context=[]
        state=_HEALTHY_LIVE_STATE,
        clock_mode="simulated",
        context=_context(news_context=calendar_unavailable),
    )
    assert result.status == "eligible"
