"""Tests for the participant-derived conditions added in M104.

Rule 7's requirement is that a participant signal enters forecasting only
if it is measurable. These check the two ways that can quietly fail: a
condition that reads the future, and a condition that reports `False` where
it should report "no data".
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.forecast import (
    LOOKBACK,
    OBSERVABLE_CONDITIONS,
    ForecastInvariantError,
    OhlcBar,
    cross_market_confirmation,
    participation_collapse,
    regime_transition,
    require_observable,
    volume_shock,
)


def _bars(
    n: int, *, volume: bool = True, seed: int = 5, start: int = 0
) -> list[OhlcBar]:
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
                date=f"2020-{(start + i) // 28 + 1:02d}-{(start + i) % 28 + 1:02d}",
                open=close,
                high=Decimal(str(round(price + span, 6))),
                low=Decimal(str(round(price - span, 6))),
                close=close,
                volume=Decimal(str(round(rng.uniform(1, 100), 3))) if volume else None,
            )
        )
    return out


class TestRegistered:
    def test_every_new_condition_is_in_the_observable_register(self) -> None:
        for name in (
            "participation_collapse",
            "volume_shock",
            "regime_transition",
            "cross_market_confirmation",
        ):
            assert name in OBSERVABLE_CONDITIONS
            require_observable(name)


class TestCausality:
    def test_regime_transition_never_reads_a_later_bar(self) -> None:
        full = _bars(400)
        assert regime_transition(full[:300]) == regime_transition(full)[:300]

    def test_volume_shock_never_reads_a_later_bar(self) -> None:
        full = _bars(400)
        prefix, whole = volume_shock(full[:300]), volume_shock(full)
        assert prefix is not None and whole is not None
        assert prefix == whole[:300]

    def test_participation_collapse_never_reads_a_later_bar(self) -> None:
        full = _bars(400)
        prefix, whole = participation_collapse(full[:300]), participation_collapse(full)
        assert prefix is not None and whole is not None
        assert prefix == whole[:300]

    def test_cross_market_confirmation_never_reads_a_later_bar(self) -> None:
        full, ref = _bars(400), _bars(400, seed=9)
        assert (
            cross_market_confirmation(full[:300], ref)
            == cross_market_confirmation(full, ref)[:300]
        )


class TestVolumeAbsence:
    def test_volume_conditions_are_none_without_volume(self) -> None:
        """`None`, not all-False: FX spot has no consolidated volume, and
        'not measured' is a different fact from 'not happening'."""
        bars = _bars(200, volume=False)
        assert volume_shock(bars) is None
        assert participation_collapse(bars) is None


class TestMeaning:
    def test_volume_shock_needs_a_new_high(self) -> None:
        bars = [
            OhlcBar(
                date=f"d{i}",
                open=Decimal(100),
                high=Decimal(101),
                low=Decimal(99),
                close=Decimal(100),
                volume=Decimal(10),
            )
            for i in range(LOOKBACK + 5)
        ]
        flags = volume_shock(bars)
        assert flags is not None
        assert not any(flags), "flat volume is never a shock"

        spiked = [
            *bars[:-1],
            OhlcBar(
                date="spike",
                open=Decimal(100),
                high=Decimal(101),
                low=Decimal(99),
                close=Decimal(100),
                volume=Decimal(999),
            ),
        ]
        spiked_flags = volume_shock(spiked)
        assert spiked_flags is not None
        assert spiked_flags[-1]

    def test_regime_transition_is_rarer_than_the_regime_itself(self) -> None:
        """A transition is an event; a regime is a state. If the transition
        fires as often as the state, it is measuring the state."""
        from aurum_core.forecast import volatility_expansion

        bars = _bars(600)
        assert sum(regime_transition(bars)) < sum(volatility_expansion(bars))

    def test_cross_market_confirmation_aligns_by_date_not_index(self) -> None:
        """Two instruments trade on different calendars. Zipping them
        positionally compares Monday against Saturday."""
        base = _bars(200)
        gapped = [b for i, b in enumerate(base) if i % 3]  # reference misses days
        flags = cross_market_confirmation(base, gapped)
        assert len(flags) == len(base)
        aligned = cross_market_confirmation(base, base)
        assert sum(aligned) > sum(
            flags
        ), "a reference missing a third of its days must confirm less often"

    def test_an_instrument_confirms_itself_whenever_it_moves(self) -> None:
        bars = _bars(200)
        flags = cross_market_confirmation(bars, bars)
        assert all(flags[5:]), "a series always moves the same way as itself"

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
            regime_transition(bad)
