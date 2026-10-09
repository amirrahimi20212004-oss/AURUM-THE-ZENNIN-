"""Tests for the measurable conditioners and the unobservable register.

The register is the part that matters. A rule that says "nothing enters
forecasting unless it is measurable" is worth nothing unless it can refuse,
so these tests check that it does — by name, for every claim the platform
has been asked to make and cannot.

The conditions themselves are checked for the one property that would
silently corrupt every downstream forecast: **causality**. A condition that
reads a later bar would leak the future into a producer that has no other
way to see it.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.forecast import (
    LOOKBACK,
    OBSERVABLE_CONDITIONS,
    RUN_LENGTH,
    SHORT_WINDOW,
    UNOBSERVABLE,
    ForecastInvariantError,
    OhlcBar,
    activity_expansion,
    mean_reversion_stretch,
    momentum_continuation,
    require_observable,
    trend_exhaustion,
    trend_expansion,
    volatility_compression,
    volatility_expansion,
)

ALL_CONDITIONS = (
    volatility_expansion,
    volatility_compression,
    trend_expansion,
    trend_exhaustion,
    momentum_continuation,
    mean_reversion_stretch,
)


def _bars(n: int, *, volume: bool = False, seed: int = 11) -> list[OhlcBar]:
    import random

    rng = random.Random(seed)
    out = []
    price = 100.0
    for i in range(n):
        price *= 1 + rng.gauss(0, 0.01)
        span = abs(rng.gauss(0, 0.004)) * price
        close = Decimal(str(round(price, 6)))
        out.append(
            OhlcBar(
                date=f"d{i}",
                open=close,
                high=Decimal(str(round(price + span, 6))),
                low=Decimal(str(round(price - span, 6))),
                close=close,
                volume=Decimal(str(round(rng.uniform(1, 100), 3))) if volume else None,
            )
        )
    return out


class TestUnobservableRegister:
    @pytest.mark.parametrize(
        "name",
        [
            "aggressor_flow",
            "liquidity_vacuum",
            "liquidity_conditions",
            "retail_positioning",
            "institutional_positioning",
            "market_maker_positioning",
            "smart_money_flow",
        ],
    )
    def test_named_unobservables_are_refused(self, name: str) -> None:
        with pytest.raises(ForecastInvariantError, match="not observable"):
            require_observable(name)

    def test_the_refusal_states_a_reason(self) -> None:
        """A refusal without a reason is an obstacle; with one it is a
        finding somebody can act on or overturn with new data."""
        with pytest.raises(ForecastInvariantError, match="no trades endpoint"):
            require_observable("aggressor_flow")

    def test_observable_conditions_pass(self) -> None:
        for name in OBSERVABLE_CONDITIONS:
            require_observable(name)  # must not raise

    def test_a_condition_cannot_be_both_observable_and_not(self) -> None:
        assert not (set(OBSERVABLE_CONDITIONS) & set(UNOBSERVABLE))

    def test_every_register_entry_explains_itself(self) -> None:
        for name, reason in UNOBSERVABLE.items():
            assert len(reason) > 40, f"{name} has no real explanation"


class TestCausality:
    """The property that, if broken, silently invalidates every result."""

    @pytest.mark.parametrize("fn", ALL_CONDITIONS)
    def test_a_condition_never_changes_when_later_bars_arrive(self, fn) -> None:
        full = _bars(400)
        cut = 300
        on_prefix = fn(full[:cut])
        on_full = fn(full)[:cut]
        assert on_prefix == on_full, f"{fn.__name__} reads a later bar"

    def test_activity_expansion_is_causal_too(self) -> None:
        full = _bars(400, volume=True)
        cut = 300
        prefix = activity_expansion(full[:cut])
        whole = activity_expansion(full)
        assert prefix is not None and whole is not None
        assert prefix == whole[:cut]

    @pytest.mark.parametrize("fn", ALL_CONDITIONS)
    def test_a_condition_is_false_while_history_is_short(self, fn) -> None:
        """An unknown condition must never default to True — that would
        fire a forecast on no evidence."""
        assert not any(fn(_bars(12)))

    @pytest.mark.parametrize("fn", ALL_CONDITIONS)
    def test_a_condition_is_aligned_to_its_bars(self, fn) -> None:
        bars = _bars(200)
        assert len(fn(bars)) == len(bars)


class TestConditionMeaning:
    def test_expansion_and_compression_are_mutually_exclusive(self) -> None:
        bars = _bars(300)
        exp = volatility_expansion(bars)
        comp = volatility_compression(bars)
        assert not any(a and b for a, b in zip(exp, comp, strict=True))

    def test_compression_is_false_where_history_is_short_not_true(self) -> None:
        """The complement must not fire on bars that have too little history
        for either side — 'not expanding' and 'not measured' differ."""
        bars = _bars(SHORT_WINDOW + LOOKBACK - 5)
        assert not any(volatility_compression(bars))

    def test_momentum_continuation_needs_a_real_run(self) -> None:
        bars = [
            OhlcBar(
                date=f"d{i}",
                open=Decimal(100 + i),
                high=Decimal(101 + i),
                low=Decimal(99 + i),
                close=Decimal(100 + i),
            )
            for i in range(20)
        ]
        flags = momentum_continuation(bars)
        assert all(flags[RUN_LENGTH:]), "a monotonic rise is a run throughout"

    def test_momentum_continuation_rejects_an_alternating_series(self) -> None:
        bars = [
            OhlcBar(
                date=f"d{i}",
                open=Decimal(100),
                high=Decimal(101),
                low=Decimal(99),
                close=Decimal(100 + (i % 2)),
            )
            for i in range(20)
        ]
        assert not any(momentum_continuation(bars))

    def test_mean_reversion_stretch_fires_at_a_new_extreme(self) -> None:
        bars = [
            OhlcBar(
                date=f"d{i}",
                open=Decimal(100 + i),
                high=Decimal(100 + i),
                low=Decimal(100 + i),
                close=Decimal(100 + i),
            )
            for i in range(LOOKBACK + 10)
        ]
        flags = mean_reversion_stretch(bars)
        assert flags[-1], "every bar of a monotonic rise is its own maximum"

    def test_run_length_below_two_is_refused(self) -> None:
        with pytest.raises(ForecastInvariantError, match="run_length"):
            momentum_continuation(_bars(50), run_length=1)

    def test_malformed_bars_are_refused(self) -> None:
        bad = [
            OhlcBar(
                date="d0",
                open=Decimal(1),
                high=Decimal(1),
                low=Decimal(2),
                close=Decimal(1),
            )
        ]
        with pytest.raises(ForecastInvariantError, match="high >= low"):
            volatility_expansion(bad)


class TestVolumeAbsence:
    def test_activity_expansion_is_none_without_volume(self) -> None:
        """`None`, not all-False. 'No volume data' and 'volume was not
        expanding' are different facts and the caller must tell them apart —
        FX spot has no consolidated volume at all."""
        assert activity_expansion(_bars(200, volume=False)) is None

    def test_activity_expansion_returns_a_series_with_volume(self) -> None:
        flags = activity_expansion(_bars(200, volume=True))
        assert flags is not None
        assert len(flags) == 200
