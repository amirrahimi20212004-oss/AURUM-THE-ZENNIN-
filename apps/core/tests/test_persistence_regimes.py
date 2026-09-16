"""Tests for observable regimes, tier assignment and the efficiency score.

Three failure modes carry the weight here, and each is a way of getting an
answer that was decided before the data was read:

* a regime classified using bars from after the event, which lets the
  reaction label its own regime;
* a tier cut on the same window that tests it, which reports this sample's
  noise back as a tier effect;
* a threshold chosen by hand, which can be moved until the sides differ.

The last is tested by construction rather than by assertion: every cut in
the module is a quantile, so there is no number to move.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.persistence import (
    MIN_LOOKBACK_BARS,
    EfficiencyInput,
    PersistenceError,
    apply_tiers,
    assign_tiers,
    classify_events,
    first_autocorrelation,
    quantile,
    realised_volatility,
    score_efficiency,
)

START = datetime(2024, 1, 1, tzinfo=UTC)


def _series(steps: list[float], *, start: datetime = START):
    """A price series from per-bar fractional returns."""
    price = Decimal(100)
    out = [(start, price)]
    for index, step in enumerate(steps, start=1):
        price += price * Decimal(str(step))
        out.append((start + timedelta(minutes=index), price))
    return out


def test_realised_volatility_is_rms_without_mean_subtraction() -> None:
    assert realised_volatility([Decimal("0.01"), Decimal("-0.01")]) == Decimal("0.01")


def test_autocorrelation_separates_trending_from_mean_reverting() -> None:
    trending = [Decimal(str(v)) for v in [0.01, 0.01, 0.01, 0.01, -0.01, -0.01, -0.01]]
    reverting = [Decimal(str(v)) for v in [0.01, -0.01, 0.01, -0.01, 0.01, -0.01]]
    assert first_autocorrelation(trending) > 0
    assert first_autocorrelation(reverting) < 0


def test_quantile_takes_the_boundary_from_the_data() -> None:
    values = [Decimal(v) for v in range(10)]
    assert quantile(values, Decimal("0.5")) == Decimal(5)
    assert quantile(values, Decimal(0)) == Decimal(0)
    assert quantile(values, Decimal(1)) == Decimal(9)


def test_a_regime_uses_only_bars_that_preceded_the_event() -> None:
    """**The look-ahead test.**

    The series is quiet before the event and violent after it. If the
    classifier looked forward, every event would land in HIGH volatility.
    Both events sit in the quiet stretch, so the split must be decided by
    the quiet bars alone — and with identical trailing windows the median
    cut puts neither above it.
    """
    quiet = [0.0001] * 400
    loud = [0.05] * 200
    series = _series(quiet + loud)
    events = [START + timedelta(minutes=300), START + timedelta(minutes=350)]

    definition, mapping = classify_events(
        events,
        series,
        kind="VOLATILITY",
        basis="trailing RMS return",
        lookback_minutes=200,
    )
    assert definition.kind == "VOLATILITY"
    assert "median" in definition.cut_rule
    assert set(mapping.values()) <= {"HIGH", "LOW"}
    # Everything before the loud stretch has the same trailing volatility,
    # so nothing can be above the median of that distribution.
    assert all(side == "LOW" for side in mapping.values())


def test_events_without_enough_history_are_omitted_not_defaulted() -> None:
    """A default side would put every thin-data event in one bucket and call
    it a regime."""
    series = _series([0.001] * 500)
    early = START + timedelta(minutes=5)
    late = [START + timedelta(minutes=m) for m in (300, 400, 450)]
    _definition, mapping = classify_events(
        [early, *late],
        series,
        kind="VOLATILITY",
        basis="trailing RMS",
        lookback_minutes=200,
    )
    assert early not in mapping, "five bars of history is not a regime"
    assert all(when in mapping for when in late)
    assert MIN_LOOKBACK_BARS == 30


def test_a_cross_asset_regime_without_a_reference_is_refused() -> None:
    """Risk-on and risk-off are narratives. The observable is the difference
    between two instruments' trailing returns, and without the second
    instrument there is nothing to observe."""
    series = _series([0.001] * 500)
    events = [START + timedelta(minutes=400)]
    with pytest.raises(PersistenceError, match="needs a reference series"):
        classify_events(
            events,
            series,
            kind="CROSS_ASSET",
            basis="equity minus treasury",
            lookback_minutes=200,
        )


def test_a_cross_asset_regime_records_its_observable_basis() -> None:
    risky = _series([0.002] * 500)
    safe = _series([0.0001] * 500)
    events = [START + timedelta(minutes=m) for m in (300, 350, 400, 450)]
    definition, mapping = classify_events(
        events,
        risky,
        kind="CROSS_ASSET",
        basis="trailing return of the risk asset minus the safe asset",
        lookback_minutes=200,
        reference=safe,
    )
    assert definition.kind == "CROSS_ASSET"
    assert "minus" in definition.basis
    assert set(mapping.values()) <= {"ON", "OFF"}


def test_a_regime_needs_both_sides_populated() -> None:
    series = _series([0.001] * 500)
    with pytest.raises(PersistenceError, match="both sides populated"):
        classify_events(
            [START + timedelta(minutes=400)],
            series,
            kind="VOLATILITY",
            basis="trailing RMS",
            lookback_minutes=200,
        )


# ---------------------------------------------------------------- tiers ---


STRENGTHS = {
    "cpi": Decimal("4.0"),
    "payrolls": Decimal("3.8"),
    "claims": Decimal("2.1"),
    "ppi": Decimal("2.0"),
    "sentiment": Decimal("1.2"),
    "inventories": Decimal("1.05"),
}


def test_tiers_are_cut_on_a_window_that_does_not_test_them() -> None:
    assignment = assign_tiers(STRENGTHS, ranking_window="2024-07..2025-09")
    assert assignment.ranking_window == "2024-07..2025-09"
    assert assignment.tier_of("cpi") == "A"
    assert assignment.tier_of("inventories") == "C"
    assert assignment.ranked_classes == 6


def test_an_event_class_the_ranking_never_saw_is_returned_not_dropped() -> None:
    """An unassigned share large enough to matter changes what the tier
    comparison is a comparison of."""
    assignment = assign_tiers(STRENGTHS, ranking_window="w")
    buckets, unassigned = apply_tiers(
        assignment, ["cpi", "claims", "newly_added", "inventories"]
    )
    assert buckets["A"] == [0]
    assert buckets["C"] == [3]
    assert unassigned == [2]


def test_too_few_classes_to_fill_the_tiers_is_refused() -> None:
    with pytest.raises(PersistenceError, match="cannot fill"):
        assign_tiers({"only": Decimal(1), "two": Decimal(2)}, ranking_window="w")


# ----------------------------------------------------------- efficiency ---


def test_efficiency_ranks_fastest_first_and_keeps_its_components() -> None:
    scores = score_efficiency(
        [
            EfficiencyInput("fast", "FX", 1, 15, Decimal("3.0")),
            EfficiencyInput("slow", "CRYPTO", 60, 1440, Decimal("30.0")),
            EfficiencyInput("middle", "COMMODITY", 5, 240, Decimal("8.0")),
        ]
    )
    assert [s.cell for s in scores] == ["fast", "middle", "slow"]
    assert scores[0].rank_peak == 1
    assert scores[0].half_life_minutes == Decimal("3.0")
    assert scores[0].cells_ranked == 3


def test_a_cell_still_elevated_at_the_end_ranks_slowest_not_dropped() -> None:
    """`None` absorption is the slowest observed behaviour, not missing
    data. Dropping it would remove exactly the cells the score exists to
    identify."""
    scores = score_efficiency(
        [
            EfficiencyInput("absorbed", "FX", 1, 15, Decimal("3.0")),
            EfficiencyInput("still_going", "CRYPTO", 1, None, None),
        ]
    )
    assert [s.cell for s in scores] == ["absorbed", "still_going"]
    assert scores[-1].rank_absorption == 2
    assert scores[-1].absorption_minutes is None


def test_ranking_one_cell_is_refused() -> None:
    with pytest.raises(PersistenceError, match="at least two cells"):
        score_efficiency([EfficiencyInput("only", "FX", 1, 15, Decimal("3.0"))])
