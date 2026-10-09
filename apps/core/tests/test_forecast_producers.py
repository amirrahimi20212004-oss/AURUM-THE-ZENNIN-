"""Tests for the ternary baseline battery.

The producers exist so that every conditional claim has something to beat.
These tests concentrate on the ways a baseline can flatter itself: fudging
the flat band, forecasting from too little history, emitting a claim when
its condition does not currently hold, and — the one that matters most for
this battery — **seeing the future through a precomputed series**.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.forecast import (
    CLIMATOLOGY_ID,
    DOWN,
    FLAT,
    FLAT_BAND_BPS,
    MIN_HISTORY,
    OUTCOME_ORDER,
    RANDOM_WALK_ID,
    UP,
    Bar,
    ForecastInvariantError,
    classify_move,
    direction_state,
    forecast_climatology,
    forecast_mean_reversion,
    forecast_momentum,
    forecast_persistence,
    forecast_random_walk,
    forecast_regime_conditional,
    median_side_state,
    realised_outcomes,
    trailing_return_state,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
HORIZON = 5


def _walk(n: int, *, seed: int = 20260914) -> list[Bar]:
    """A deterministic random walk. Fixed seed, so the whole suite replays
    identically."""
    rng = random.Random(seed)
    price = 100.0
    out = []
    for i in range(n):
        price *= 1 + rng.gauss(0, 0.01)
        out.append(
            Bar(date=f"2020-01-{i + 1:04d}", close=Decimal(str(round(price, 6))))
        )
    return out


def _rising(n: int) -> list[Bar]:
    return [Bar(date=f"d{i}", close=Decimal(100 + i)) for i in range(n)]


class TestClassifyMove:
    def test_a_move_inside_the_band_is_flat(self) -> None:
        entry = Decimal(100)
        assert classify_move(entry, Decimal("100.05"), band_bps=Decimal(10)) == FLAT
        assert classify_move(entry, Decimal("99.95"), band_bps=Decimal(10)) == FLAT

    def test_a_move_beyond_the_band_takes_its_direction(self) -> None:
        entry = Decimal(100)
        assert classify_move(entry, Decimal("100.2"), band_bps=Decimal(10)) == UP
        assert classify_move(entry, Decimal("99.8"), band_bps=Decimal(10)) == DOWN

    def test_the_band_edge_itself_is_flat(self) -> None:
        """Strictly greater than the band, so the boundary does not count as
        a tradable move."""
        assert (
            classify_move(Decimal(100), Decimal("100.1"), band_bps=Decimal(10)) == FLAT
        )

    def test_the_band_is_relative_so_it_works_at_any_price(self) -> None:
        cheap = classify_move(Decimal("1.03"), Decimal("1.0332"), band_bps=Decimal(10))
        dear = classify_move(Decimal(94_000), Decimal(94_300), band_bps=Decimal(10))
        assert cheap == dear == UP

    def test_a_zero_band_still_makes_an_exact_flat_flat(self) -> None:
        assert classify_move(Decimal(100), Decimal(100), band_bps=Decimal(0)) == FLAT

    def test_a_non_positive_entry_raises(self) -> None:
        with pytest.raises(ForecastInvariantError, match="positive"):
            classify_move(Decimal(0), Decimal(1))

    def test_a_negative_band_raises(self) -> None:
        with pytest.raises(ForecastInvariantError, match="negative"):
            classify_move(Decimal(100), Decimal(101), band_bps=Decimal(-1))


class TestRandomWalk:
    def test_random_walk_is_uniform_over_three_outcomes(self) -> None:
        fc = forecast_random_walk(
            instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        assert set(fc.probabilities) == set(OUTCOME_ORDER)
        assert len(set(fc.probabilities.values())) == 1

    def test_random_walk_is_its_own_baseline(self) -> None:
        fc = forecast_random_walk(
            instrument="EUR/USD", horizon_days=HORIZON, created_at=NOW
        )
        assert fc.producer == fc.baseline_id == RANDOM_WALK_ID

    def test_random_walk_takes_no_history_so_cannot_leak(self) -> None:
        """A producer with no history parameter cannot receive the future.
        Structural, asserted so it is not quietly given up."""
        import inspect

        assert "bars" not in inspect.signature(forecast_random_walk).parameters


class TestClimatology:
    def test_refuses_below_minimum_history(self) -> None:
        assert (
            forecast_climatology(
                _rising(MIN_HISTORY),
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_a_monotonic_rise_is_certainty_of_up(self) -> None:
        fc = forecast_climatology(
            _rising(MIN_HISTORY + HORIZON + 5),
            instrument="X",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert fc.probabilities[UP] == Decimal(1)
        assert fc.probabilities[FLAT] == fc.probabilities[DOWN] == Decimal(0)

    def test_every_outcome_is_named_even_at_zero_count(self) -> None:
        """A distribution that omitted a zero-count outcome would fail to
        cover what happened the first time it finally happened."""
        fc = forecast_climatology(
            _rising(MIN_HISTORY + HORIZON + 5),
            instrument="X",
            horizon_days=HORIZON,
            created_at=NOW,
        )
        assert fc is not None
        assert set(fc.probabilities) == set(OUTCOME_ORDER)

    def test_probabilities_sum_to_one(self) -> None:
        fc = forecast_climatology(
            _walk(400), instrument="X", horizon_days=HORIZON, created_at=NOW
        )
        assert fc is not None
        assert sum(fc.probabilities.values()) == Decimal(1)

    def test_a_wider_band_moves_mass_into_flat(self) -> None:
        bars = _walk(400)
        narrow = forecast_climatology(
            bars,
            instrument="X",
            horizon_days=HORIZON,
            created_at=NOW,
            band_bps=Decimal(1),
        )
        wide = forecast_climatology(
            bars,
            instrument="X",
            horizon_days=HORIZON,
            created_at=NOW,
            band_bps=Decimal(500),
        )
        assert narrow is not None and wide is not None
        assert wide.probabilities[FLAT] > narrow.probabilities[FLAT]

    def test_climatology_carries_random_walk_as_its_baseline(self) -> None:
        fc = forecast_climatology(
            _walk(400), instrument="X", horizon_days=HORIZON, created_at=NOW
        )
        assert fc is not None
        assert fc.producer == CLIMATOLOGY_ID
        assert fc.baseline_id == RANDOM_WALK_ID


class TestConditionalProducers:
    def test_all_conditional_producers_name_climatology_as_baseline(self) -> None:
        bars = _walk(500)
        for fn in (forecast_persistence, forecast_momentum, forecast_mean_reversion):
            fc = fn(bars, instrument="X", horizon_days=HORIZON, created_at=NOW)
            assert fc is not None, fn.__name__
            assert fc.baseline_id == CLIMATOLOGY_ID, fn.__name__

    def test_regime_conditional_refuses_a_misaligned_condition(self) -> None:
        bars = _walk(300)
        with pytest.raises(ForecastInvariantError, match="misaligned"):
            forecast_regime_conditional(
                bars,
                condition_name="always",
                condition=[True] * (len(bars) - 1),
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
            )

    def test_regime_conditional_is_silent_when_the_condition_is_off_now(self) -> None:
        bars = _walk(300)
        condition = [True] * len(bars)
        condition[-1] = False
        assert (
            forecast_regime_conditional(
                bars,
                condition_name="regime",
                condition=condition,
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_regime_conditional_refuses_too_few_occurrences(self) -> None:
        bars = _walk(300)
        condition = [False] * len(bars)
        condition[-1] = True
        assert (
            forecast_regime_conditional(
                bars,
                condition_name="rare",
                condition=condition,
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
            )
            is None
        )

    def test_a_mismatched_state_series_raises(self) -> None:
        bars = _walk(300)
        with pytest.raises(ForecastInvariantError, match="state has"):
            forecast_persistence(
                bars,
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
                state=[True] * (len(bars) - 1),
            )


class TestHoistedSeriesCannotLeakTheFuture:
    """The battery precomputes `realised` and the state series once over the
    whole history and passes them at every walk-forward step. That is only
    sound if the producers give **identical** answers to the ones they give
    when handed nothing — which is what these tests check.
    """

    def test_precomputed_realised_matches_on_the_spot_at_every_step(self) -> None:
        bars = _walk(400)
        realised = realised_outcomes(bars, HORIZON, FLAT_BAND_BPS)
        for i in range(250, len(bars), 11):
            sub = bars[: i + 1]
            plain = forecast_climatology(
                sub, instrument="X", horizon_days=HORIZON, created_at=NOW
            )
            hoisted = forecast_climatology(
                sub,
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
                realised=realised,
            )
            assert plain is not None and hoisted is not None
            assert plain.forecast_id == hoisted.forecast_id
            assert plain.probabilities == hoisted.probabilities

    @pytest.mark.parametrize(
        "producer,state_fn",
        [
            (forecast_persistence, lambda b: direction_state(b)),
            (forecast_momentum, lambda b: trailing_return_state(b, HORIZON)),
            (forecast_mean_reversion, lambda b: median_side_state(b)),
        ],
    )
    def test_precomputed_state_matches_on_the_spot_at_every_step(
        self, producer, state_fn
    ) -> None:
        bars = _walk(400)
        realised = realised_outcomes(bars, HORIZON, FLAT_BAND_BPS)
        state = state_fn(bars)
        for i in range(250, len(bars), 11):
            sub = bars[: i + 1]
            plain = producer(sub, instrument="X", horizon_days=HORIZON, created_at=NOW)
            hoisted = producer(
                sub,
                instrument="X",
                horizon_days=HORIZON,
                created_at=NOW,
                realised=realised,
                state=state[: i + 1],
            )
            assert (plain is None) == (hoisted is None)
            if plain is not None and hoisted is not None:
                assert plain.probabilities == hoisted.probabilities

    def test_appending_future_bars_cannot_change_a_past_forecast(self) -> None:
        """The decisive look-ahead test: extend the history and re-ask for
        the same past step. A producer that peeked would answer differently."""
        full = _walk(500)
        cut = 300
        short_realised = realised_outcomes(full[:cut], HORIZON, FLAT_BAND_BPS)
        long_realised = realised_outcomes(full, HORIZON, FLAT_BAND_BPS)
        a = forecast_climatology(
            full[:cut],
            instrument="X",
            horizon_days=HORIZON,
            created_at=NOW,
            realised=short_realised,
        )
        b = forecast_climatology(
            full[:cut],
            instrument="X",
            horizon_days=HORIZON,
            created_at=NOW,
            realised=long_realised,
        )
        assert a is not None and b is not None
        assert a.forecast_id == b.forecast_id


class TestStateSeries:
    def test_direction_state_marks_up_bars(self) -> None:
        bars = _rising(10)
        state = direction_state(bars)
        assert state[0] is False
        assert all(state[1:])

    def test_trailing_return_state_is_false_before_it_has_history(self) -> None:
        state = trailing_return_state(_rising(10), 5)
        assert not any(state[:5])
        assert all(state[5:])

    def test_median_side_state_is_false_before_the_window_fills(self) -> None:
        state = median_side_state(_rising(80), 60)
        assert not any(state[:59])
        assert all(state[59:])
