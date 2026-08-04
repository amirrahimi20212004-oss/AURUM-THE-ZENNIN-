"""Verification (`docs/81` §13, "Verification Layer", ADR-0065)."""

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.verification import (
    VerificationCheckResult,
    VerificationReport,
    run_verification,
    verification_check_result_sort_key,
)


def _passing(name: str):  # type: ignore[no-untyped-def]
    return lambda ctx: VerificationCheckResult(name=name, passed=True, detail="ok")


def _failing(name: str, detail: str = "bad"):  # type: ignore[no-untyped-def]
    return lambda ctx: VerificationCheckResult(name=name, passed=False, detail=detail)


def test_run_verification_with_no_checks_passes_trivially() -> None:
    report = run_verification(build_execution_context(), ())
    assert report.passed
    assert report.results == ()


def test_run_verification_all_passing() -> None:
    report = run_verification(
        build_execution_context(), (_passing("freshness"), _passing("agreement"))
    )
    assert report.passed
    assert len(report.results) == 2


def test_run_verification_one_failing_fails_the_whole_report() -> None:
    report = run_verification(
        build_execution_context(), (_passing("freshness"), _failing("agreement"))
    )
    assert not report.passed


def test_run_verification_never_short_circuits() -> None:
    """Every check runs even after an earlier one fails -- the caller
    sees every real problem in one pass."""
    report = run_verification(
        build_execution_context(),
        (_failing("freshness"), _failing("agreement"), _failing("risk_limits")),
    )
    assert len(report.results) == 3
    assert len(report.failures()) == 3


def test_failures_returns_only_the_failing_results() -> None:
    report = run_verification(
        build_execution_context(), (_passing("a"), _failing("b"), _passing("c"))
    )
    assert [r.name for r in report.failures()] == ["b"]


def test_failures_is_empty_when_all_pass() -> None:
    report = run_verification(build_execution_context(), (_passing("a"),))
    assert report.failures() == ()


def test_a_check_receives_the_real_context() -> None:
    seen = {}

    def check(context):  # type: ignore[no-untyped-def]
        seen["value"] = context.get("x")
        return VerificationCheckResult(name="check", passed=True, detail="ok")

    run_verification(build_execution_context({"x": 42}), (check,))
    assert seen["value"] == 42


def test_verification_check_result_sort_key_is_name() -> None:
    result = VerificationCheckResult(name="freshness", passed=True, detail="ok")
    assert verification_check_result_sort_key(result) == "freshness"


# --- named checks: data freshness, provider agreement, confidence thresholds, missing data,
#     contradictions, risk limits -- the milestone's own six named categories ---------------


def test_data_freshness_style_check() -> None:
    def freshness(ctx):  # type: ignore[no-untyped-def]
        age = ctx.get("data_age_seconds")
        return VerificationCheckResult(
            name="data_freshness",
            passed=age is not None and age < 3600,
            detail=f"age={age}",
        )

    report = run_verification(
        build_execution_context({"data_age_seconds": 100}), (freshness,)
    )
    assert report.passed


def test_provider_agreement_style_check() -> None:
    def agreement(ctx):  # type: ignore[no-untyped-def]
        sources = ctx.get("provider_values")
        agree = isinstance(sources, list) and len(set(sources)) <= 1
        return VerificationCheckResult(
            name="provider_agreement", passed=agree, detail="checked"
        )

    report = run_verification(
        build_execution_context({"provider_values": [1.0, 1.0]}), (agreement,)
    )
    assert report.passed
    report2 = run_verification(
        build_execution_context({"provider_values": [1.0, 2.0]}), (agreement,)
    )
    assert not report2.passed


def test_confidence_threshold_style_check() -> None:
    def threshold(ctx):  # type: ignore[no-untyped-def]
        confidence = ctx.get("confidence")
        return VerificationCheckResult(
            name="confidence_threshold",
            passed=isinstance(confidence, (int, float)) and confidence >= 0.5,
            detail="checked",
        )

    report = run_verification(
        build_execution_context({"confidence": 0.3}), (threshold,)
    )
    assert not report.passed


def test_missing_data_style_check() -> None:
    def missing_data(ctx):  # type: ignore[no-untyped-def]
        return VerificationCheckResult(
            name="missing_data", passed=ctx.has("required_field"), detail="checked"
        )

    report = run_verification(build_execution_context({}), (missing_data,))
    assert not report.passed


def test_contradiction_style_check() -> None:
    def contradictions(ctx):  # type: ignore[no-untyped-def]
        signal_a = ctx.get_or("signal_a", None)
        signal_b = ctx.get_or("signal_b", None)
        return VerificationCheckResult(
            name="contradictions",
            passed=not (signal_a == "buy" and signal_b == "sell"),
            detail="checked",
        )

    report = run_verification(
        build_execution_context({"signal_a": "buy", "signal_b": "sell"}),
        (contradictions,),
    )
    assert not report.passed


def test_risk_limit_style_check() -> None:
    def risk_limits(ctx):  # type: ignore[no-untyped-def]
        exposure = ctx.get_or("exposure", 0)
        return VerificationCheckResult(
            name="risk_limits", passed=exposure <= 1.0, detail="checked"
        )

    report = run_verification(
        build_execution_context({"exposure": 1.5}), (risk_limits,)
    )
    assert not report.passed


# --- immutability, equality ------------------------------------------------------------------


def test_verification_report_is_frozen() -> None:
    report = run_verification(build_execution_context(), ())
    import pytest

    with pytest.raises(AttributeError):
        report.results = ()  # type: ignore[misc]


def test_verification_report_is_a_verification_report_instance() -> None:
    assert isinstance(
        run_verification(build_execution_context(), ()), VerificationReport
    )
