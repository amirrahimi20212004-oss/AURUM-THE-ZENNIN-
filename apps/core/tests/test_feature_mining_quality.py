"""`feature_mining.quality` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.feature import MarketBar
from aurum_core.feature_mining.quality import compute_feature_quality

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(index: int, *, volume: Decimal | None = Decimal("100")) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=Decimal("100"),
        high=Decimal("101"),
        low=Decimal("99"),
        close=Decimal("100.5"),
        volume=volume,
    )


def test_availability_full_when_no_optional_input_required() -> None:
    bars = tuple(_bar(i, volume=None) for i in range(5))
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="OK",
        warmup_length=5,
        required_inputs=("close",),
        reproducibility=True,
    )
    assert quality.availability == Decimal(1)


def test_availability_reflects_missing_volume() -> None:
    bars = (_bar(0), _bar(1, volume=None), _bar(2), _bar(3))
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="OK",
        warmup_length=4,
        required_inputs=("volume",),
        reproducibility=True,
    )
    assert quality.availability == Decimal("0.75")
    assert quality.missing_percentage == Decimal("25")


def test_stability_is_perfect_for_a_constant_series() -> None:
    closes = [Decimal("100")] * 10
    bars = tuple(_bar(i) for i in range(10))
    quality = compute_feature_quality(
        bars=bars,
        closes=closes,
        status="OK",
        warmup_length=10,
        required_inputs=(),
        reproducibility=True,
    )
    assert quality.stability == Decimal(1)
    assert quality.drift == Decimal(0)


def test_stability_is_lower_for_a_diverging_series() -> None:
    closes = [Decimal("100")] * 5 + [Decimal("110")] * 5
    bars = tuple(_bar(i) for i in range(10))
    quality = compute_feature_quality(
        bars=bars,
        closes=closes,
        status="OK",
        warmup_length=10,
        required_inputs=(),
        reproducibility=True,
    )
    assert quality.stability is not None
    assert quality.stability < Decimal(1)
    assert quality.drift == Decimal("10")


def test_quality_state_unavailable_for_non_ok_status() -> None:
    bars = tuple(_bar(i) for i in range(1))
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="UNAVAILABLE",
        warmup_length=5,
        required_inputs=(),
        reproducibility=True,
    )
    assert quality.quality_state == "UNAVAILABLE"


def test_quality_state_poor_for_warmup_status() -> None:
    bars = tuple(_bar(i) for i in range(2))
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="WARMUP",
        warmup_length=5,
        required_inputs=(),
        reproducibility=True,
    )
    assert quality.quality_state == "POOR"


def test_quality_state_good_when_fully_available_and_warmed_up() -> None:
    bars = tuple(_bar(i) for i in range(5))
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="OK",
        warmup_length=5,
        required_inputs=("volume",),
        reproducibility=True,
    )
    assert quality.quality_state == "GOOD"
    assert quality.warmup_percentage == Decimal(100)


def test_quality_state_degraded_when_availability_is_low() -> None:
    bars = (
        _bar(0, volume=None),
        _bar(1, volume=None),
        _bar(2, volume=None),
        _bar(3),
        _bar(4),
    )
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="OK",
        warmup_length=5,
        required_inputs=("volume",),
        reproducibility=True,
    )
    assert quality.availability == Decimal("0.4")
    assert quality.quality_state == "DEGRADED"


def test_coverage_and_warmup_percentage_are_capped_at_full() -> None:
    bars = tuple(_bar(i) for i in range(10))
    quality = compute_feature_quality(
        bars=bars,
        closes=[b.close for b in bars],
        status="OK",
        warmup_length=5,
        required_inputs=(),
        reproducibility=True,
    )
    assert quality.coverage == Decimal(1)
    assert quality.warmup_percentage == Decimal(100)
