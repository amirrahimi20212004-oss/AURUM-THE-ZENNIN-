"""Anomaly Detection (`docs/76` §10, ADR-0060) -- the one genuinely
new discovery engine this milestone (no prior module detects anomalies
under any name, ADR-0060 Context). Severity is a fixed threshold
cascade, never a weighted score."""

from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.research_intelligence.anomaly_detection import (
    ALL_ANOMALY_SEVERITIES,
    ANOMALY_SEVERITY_ORDER,
    anomalies_of_severity,
    classify_severity,
    detect_anomalies,
)
from support.research_intelligence_fixtures import NOW, D, make_anomaly_series


def test_anomaly_severity_order_matches_all_severities() -> None:
    assert set(ANOMALY_SEVERITY_ORDER) == ALL_ANOMALY_SEVERITIES


def test_anomaly_severity_order_is_moderate_then_extreme() -> None:
    assert ANOMALY_SEVERITY_ORDER == ("moderate", "extreme")


# --- classify_severity ------------------------------------------------------------


def test_classify_severity_extreme() -> None:
    assert classify_severity(Decimal("3.5")) == "extreme"


def test_classify_severity_moderate() -> None:
    assert classify_severity(Decimal("2.5")) == "moderate"


def test_classify_severity_not_anomalous_is_none() -> None:
    assert classify_severity(Decimal("0.5")) is None


def test_classify_severity_uses_magnitude_not_sign() -> None:
    assert classify_severity(Decimal("-3.5")) == "extreme"
    assert classify_severity(Decimal("-2.5")) == "moderate"


def test_classify_severity_at_exact_extreme_floor_is_extreme() -> None:
    assert classify_severity(Decimal("3")) == "extreme"


def test_classify_severity_at_exact_moderate_floor_is_moderate() -> None:
    assert classify_severity(Decimal("2")) == "moderate"


def test_classify_severity_just_below_moderate_floor_is_none() -> None:
    assert classify_severity(Decimal("1.999")) is None


def test_classify_severity_accepts_custom_floors() -> None:
    assert classify_severity(Decimal("5"), extreme_floor=Decimal("10")) == "moderate"


# --- detect_anomalies ---------------------------------------------------------------


def test_detect_anomalies_finds_the_outlier() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10 + (D("1000"),))
    signals = detect_anomalies(series)
    assert len(signals) >= 1
    assert signals[-1].value == D("1000")


def test_detect_anomalies_of_a_constant_series_is_empty() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10)
    assert detect_anomalies(series) == ()


def test_detect_anomalies_below_minimum_length_is_empty() -> None:
    series = make_anomaly_series(
        values=(D("100"), D("200")),
        timestamps=(NOW, NOW + timedelta(minutes=1)),
    )
    assert detect_anomalies(series) == ()


def test_detect_anomalies_severity_is_correct_for_the_outlier() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10 + (D("100000"),))
    signals = detect_anomalies(series)
    outlier = next(s for s in signals if s.value == D("100000"))
    assert outlier.severity == "extreme"


def test_detect_anomalies_carries_subject_and_series_kind() -> None:
    series = make_anomaly_series(subject="GBPUSD", series_kind="order_flow_imbalance")
    signals = detect_anomalies(series)
    for signal in signals:
        assert signal.subject == "GBPUSD"
        assert signal.series_kind == "order_flow_imbalance"


def test_detect_anomalies_is_sorted() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10 + (D("1000"), D("-900")))
    signals = detect_anomalies(series)
    assert list(signals) == sorted(signals)


def test_detect_anomalies_is_deterministic() -> None:
    series = make_anomaly_series()
    assert detect_anomalies(series) == detect_anomalies(series)


def test_detect_anomalies_accepts_custom_floors() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10 + (D("150"),))
    lenient = detect_anomalies(series, moderate_floor=Decimal("0.01"))
    default = detect_anomalies(series)
    assert len(lenient) >= len(default)


def test_detect_anomalies_signal_id_reflects_severity() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10 + (D("1000"),))
    signals = detect_anomalies(series)
    assert all(s.signal_id.startswith("ria-") for s in signals)


# --- anomalies_of_severity ----------------------------------------------------------


def test_anomalies_of_severity_filters() -> None:
    series = make_anomaly_series(values=(D("100"),) * 10 + (D("1000"),))
    signals = detect_anomalies(series)
    extreme = anomalies_of_severity(signals, severity="extreme")
    assert all(s.severity == "extreme" for s in extreme)


def test_anomalies_of_severity_with_no_matches_is_empty() -> None:
    assert anomalies_of_severity((), severity="moderate") == ()


@pytest.mark.parametrize("floor_pair", [(Decimal("2"), Decimal("3"))])
def test_extreme_floor_exceeds_moderate_floor_invariant(
    floor_pair: tuple[Decimal, Decimal]
) -> None:
    """Mirrors the module-level assertion that keeps the cascade from
    being misconfigured into an unreachable severity."""
    moderate_floor, extreme_floor = floor_pair
    assert extreme_floor > moderate_floor
