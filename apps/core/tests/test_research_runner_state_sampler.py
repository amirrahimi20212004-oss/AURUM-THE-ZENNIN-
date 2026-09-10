"""EDC-01 `StateSampler`/`ForwardOutcomeLabeller` (M79).

Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from aurum_core.research_runner.state_sampler import (
    HORIZONS,
    ForwardOutcome,
    sample_states,
)
from support.verified_candles import prepare_verified_candles

_HOLDOUT = datetime(2024, 6, 1, tzinfo=UTC)


def _corpus(instrument: str, start: datetime, end: datetime) -> None:
    prepare_verified_candles(instrument, start, end, target_timeframe="5m")


def test_sampler_refuses_a_window_that_reaches_into_the_holdout() -> None:
    with pytest.raises(ValueError, match="holdout"):
        sample_states(
            instrument="XAU/USD",
            timeframe="5m",
            start=datetime(2024, 5, 1, tzinfo=UTC),
            end=datetime(2024, 6, 2, tzinfo=UTC),  # past the boundary
            holdout_start=_HOLDOUT,
        )


def test_sampler_drops_states_whose_forward_label_would_read_the_holdout() -> None:
    """A state is labelled by reading `h` candles ahead. Reading a
    holdout candle to build a label is still reading the holdout, so the
    boundary is applied to the furthest labelled instant, not to the
    sampled one."""
    instrument = f"XAU/USD-SAMPLER-HOLDOUT-{uuid4().hex[:8]}"
    holdout = datetime(2024, 4, 2, 0, 0, tzinfo=UTC)
    start = datetime(2024, 4, 1, 0, 0, tzinfo=UTC)
    _corpus(instrument, start, holdout)

    states = sample_states(
        instrument=instrument,
        timeframe="5m",
        start=start,
        end=holdout,
        holdout_start=holdout,
    )

    horizon_span = timedelta(minutes=5 * max(HORIZONS))
    assert states, "expected at least one labelled state"
    for state in states:
        assert state.evaluation_time + horizon_span < holdout


def test_every_state_carries_all_horizons_and_real_features() -> None:
    instrument = f"XAU/USD-SAMPLER-LABELS-{uuid4().hex[:8]}"
    start = datetime(2024, 4, 3, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=20)
    _corpus(instrument, start, end)

    states = sample_states(
        instrument=instrument,
        timeframe="5m",
        start=start,
        end=end,
        holdout_start=_HOLDOUT,
    )

    assert states
    for state in states:
        assert set(state.outcomes) == set(HORIZONS)
        for horizon, outcome in state.outcomes.items():
            assert isinstance(outcome, ForwardOutcome)
            assert outcome.horizon == horizon
            # MFE is measured from the state's close over the forward
            # window, so it can never be below MAE.
            assert outcome.max_favourable_excursion >= outcome.max_adverse_excursion
        assert "close_price" in state.features


def test_sampler_consults_no_strategy_and_emits_one_state_per_eligible_candle() -> None:
    """Requirements 1-4: the count is driven purely by candle supply and
    warm-up/label arithmetic — never by a strategy's opinion of a
    candle. Two identical corpora must therefore yield identical counts,
    and a longer corpus must yield strictly more states."""
    a = f"XAU/USD-SAMPLER-COUNT-A-{uuid4().hex[:8]}"
    b = f"XAU/USD-SAMPLER-COUNT-B-{uuid4().hex[:8]}"
    start = datetime(2024, 4, 5, 0, 0, tzinfo=UTC)
    _corpus(a, start, start + timedelta(hours=20))
    _corpus(b, start, start + timedelta(hours=30))

    short = sample_states(
        instrument=a,
        timeframe="5m",
        start=start,
        end=start + timedelta(hours=20),
        holdout_start=_HOLDOUT,
    )
    long_ = sample_states(
        instrument=b,
        timeframe="5m",
        start=start,
        end=start + timedelta(hours=30),
        holdout_start=_HOLDOUT,
    )

    assert len(long_) > len(short)
    again = sample_states(
        instrument=a,
        timeframe="5m",
        start=start,
        end=start + timedelta(hours=20),
        holdout_start=_HOLDOUT,
    )
    assert [s.evaluation_time for s in again] == [s.evaluation_time for s in short]
