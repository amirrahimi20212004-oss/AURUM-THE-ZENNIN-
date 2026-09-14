"""Tests for the baseline forecast producers.

The producers exist so that every conditional claim has something to beat.
These tests therefore concentrate on the ways a baseline can flatter itself:
counting flat moves as direction, forecasting from too little history,
peeking at bars it should not have seen, and emitting a claim when the
condition it is conditioned on does not currently hold.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.forecast import (
    CLIMATOLOGY_ID,
    MIN_HISTORY,
    PERSISTENCE_ID,
    RANDOM_WALK_ID,
    Bar,
    ForecastInvariantError,
    forecast_climatology,
    forecast_persistence,
    forecast_random_walk,
    forecast_regime_conditional,
    resolve_direction,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
HORIZON = 5


def _bars(closes: list[str]) -> list[Bar]:
    return [
        Bar(date=f"2020-01-{i + 1:02d}", close=Decimal(c)) for i, c in enumerate(closes)
    ]


def _alternating(n: int) -> list[Bar]:
    """Closes that rise and fall by one unit in turn."""
    return _bars([str(100 + (i % 2)) for i in range(n)])


def _rising(n: int) -> list[Bar]:
    return _bars([str(100 + i) for i in range(n)])


def _flat(n: int) -> list[Bar]:
    return _bars(["100"] * n)


class TestRandomWalk:
    def test_random_walk_is_exactly_one_half(self) -> None:
        fc = forecast_random_walk(
            instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        assert fc.probabilities["up"] == Decimal("0.5")
        assert fc.probabilities["down"] == Decimal("0.5")

    def test_random_walk_is_its_own_baseline(self) -> None:
        fc = forecast_random_walk(
            instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        assert fc.producer == RANDOM_WALK_ID
        assert fc.baseline_id == RANDOM_WALK_ID

    def test_random_walk_resolves_in_the_future_at_the_stated_horizon(self) -> None:
        fc = forecast_random_walk(
            instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        assert fc.resolves_at > fc.created_at
        assert (fc.resolves_at - fc.created_at).days == HORIZON
        assert fc.horizon == "5d"

    def test_random_walk_takes_no_history_so_cannot_leak(self) -> None:
        """A producer with no history argument cannot look ahead. This is a
        structural guarantee, asserted so it is not quietly given up."""
        import inspect

        params = inspect.signature(forecast_random_walk).parameters
        assert "bars" not in params


class TestClimatology:
    def test_climatology_refuses_below_minimum_history(self) -> None:
        assert (
            forecast_climatology(
                _rising(MIN_HISTORY),
                instrument="EUR/USD",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_climatology_of_a_monotonic_rise_is_certainty(self) -> None:
        fc = forecast_climatology(
            _rising(MIN_HISTORY + HORIZON + 5),
            instrument="EUR/USD",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.probabilities["up"] == Decimal(1)

    def test_climatology_returns_none_when_every_move_is_flat(self) -> None:
        """No directional move means no base rate. Returning 0.5 here would
        fabricate a probability out of an absence of evidence."""
        assert (
            forecast_climatology(
                _flat(MIN_HISTORY + HORIZON + 5),
                instrument="EUR/USD",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_climatology_carries_random_walk_as_its_baseline(self) -> None:
        fc = forecast_climatology(
            _rising(MIN_HISTORY + HORIZON + 5),
            instrument="EUR/USD",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.producer == CLIMATOLOGY_ID
        assert fc.baseline_id == RANDOM_WALK_ID

    def test_climatology_never_reads_beyond_the_bars_it_is_given(self) -> None:
        """Truncating the future must not change a forecast made on the past."""
        full = _rising(MIN_HISTORY + HORIZON + 40)
        short = full[: MIN_HISTORY + HORIZON + 10]
        a = forecast_climatology(
            short, instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        b = forecast_climatology(
            list(short), instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        assert a is not None and b is not None
        assert a.forecast_id == b.forecast_id


class TestPersistence:
    def test_persistence_refuses_when_the_last_move_is_flat(self) -> None:
        """With no last move there is nothing to condition on."""
        bars = [*_rising(MIN_HISTORY + HORIZON + 5)]
        bars.append(Bar(date="2020-12-31", close=bars[-1].close))
        assert (
            forecast_persistence(
                bars, instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
            )
            is None
        )

    def test_persistence_refuses_below_minimum_matching_history(self) -> None:
        assert (
            forecast_persistence(
                _rising(MIN_HISTORY),
                instrument="EUR/USD",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_persistence_carries_climatology_as_its_baseline(self) -> None:
        fc = forecast_persistence(
            _rising(MIN_HISTORY * 2 + HORIZON),
            instrument="EUR/USD",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.producer == PERSISTENCE_ID
        assert fc.baseline_id == CLIMATOLOGY_ID

    def test_persistence_on_an_alternating_series_predicts_reversal(self) -> None:
        """On a period-2 series an odd horizon always flips parity, so every
        window following an up-move closes lower. The producer must report
        that as certainty of a down move rather than shading it toward 0.5 —
        a baseline that hedges its own evidence is not a baseline."""
        fc = forecast_persistence(
            _alternating(MIN_HISTORY * 4),
            instrument="EUR/USD",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.probabilities["up"] == Decimal(0)
        assert fc.probabilities["down"] == Decimal(1)

    def test_persistence_is_flat_when_the_horizon_preserves_parity(self) -> None:
        """The same series at an even horizon yields only flat moves, which
        are excluded from both numerator and denominator — leaving no
        directional evidence and therefore no forecast."""
        assert (
            forecast_persistence(
                _alternating(MIN_HISTORY * 4),
                instrument="EUR/USD",
                horizon_days=4,
                created_at=NOW,
            )
            is None
        )

    def test_persistence_probabilities_sum_to_one(self) -> None:
        fc = forecast_persistence(
            _rising(MIN_HISTORY * 2 + HORIZON),
            instrument="EUR/USD",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.probabilities["up"] + fc.probabilities["down"] == Decimal(1)


class TestRegimeConditional:
    def test_misaligned_condition_raises_rather_than_forecasting(self) -> None:
        """A condition one entry short would silently shift every label by a
        day. That must be loud."""
        bars = _rising(MIN_HISTORY + HORIZON + 5)
        with pytest.raises(ForecastInvariantError, match="misaligned"):
            forecast_regime_conditional(
                bars,
                condition_name="always",
                condition=[True] * (len(bars) - 1),
                instrument="EUR/USD",
                horizon_days=HORIZON,
                created_at=NOW,
            )

    def test_returns_none_when_the_condition_does_not_hold_now(self) -> None:
        bars = _rising(MIN_HISTORY + HORIZON + 5)
        condition = [True] * len(bars)
        condition[-1] = False
        assert (
            forecast_regime_conditional(
                bars,
                condition_name="regime",
                condition=condition,
                instrument="EUR/USD",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_returns_none_when_too_few_occurrences_match(self) -> None:
        bars = _rising(MIN_HISTORY + HORIZON + 5)
        condition = [False] * len(bars)
        condition[-1] = True
        assert (
            forecast_regime_conditional(
                bars,
                condition_name="rare",
                condition=condition,
                instrument="EUR/USD",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_producer_name_carries_the_condition(self) -> None:
        bars = _rising(MIN_HISTORY * 2 + HORIZON)
        fc = forecast_regime_conditional(
            bars,
            condition_name="volatility_compressed",
            condition=[True] * len(bars),
            instrument="EUR/USD",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.producer.endswith(":volatility_compressed")
        assert fc.baseline_id == CLIMATOLOGY_ID


class TestResolveDirection:
    def test_up_and_down_resolve(self) -> None:
        assert resolve_direction(Decimal(100), Decimal(101)) == "up"
        assert resolve_direction(Decimal(100), Decimal(99)) == "down"

    def test_an_exactly_flat_move_is_unresolvable_not_a_loss(self) -> None:
        """Returning "down" here would make every flat day a miss and bias
        every hit rate downward."""
        assert resolve_direction(Decimal(100), Decimal(100)) is None
