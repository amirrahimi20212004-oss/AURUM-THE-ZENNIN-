"""EDC-01 `StateSampler`/`ForwardOutcomeLabeller` (M79).

Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import Price

from aurum_core.research_runner.state_sampler import (
    EXTENDED_HORIZONS,
    HORIZONS,
    ForwardOutcome,
    _label,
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


def test_label_start_offset_removes_the_shared_price() -> None:
    """M81's non-negotiable rule: a feature may not share any price the label
    uses. With `label_start_offset=1` the outcome is anchored on C_t+1, which no
    feature computed at t touches, so the state's own `close_price` feature and
    its label have no price in common."""
    instrument = f"XAU/USD-SAMPLER-OFFSET-{uuid4().hex[:8]}"
    start = datetime(2024, 4, 8, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=20)
    _corpus(instrument, start, end)

    contaminated = sample_states(
        instrument=instrument,
        timeframe="5m",
        start=start,
        end=end,
        holdout_start=_HOLDOUT,
        label_start_offset=0,
    )
    clean = sample_states(
        instrument=instrument,
        timeframe="5m",
        start=start,
        end=end,
        holdout_start=_HOLDOUT,
        label_start_offset=1,
    )

    assert contaminated and clean
    # Same states sampled; only the labels differ.
    assert [s.evaluation_time for s in clean] == [
        s.evaluation_time for s in contaminated
    ][: len(clean)]
    # The offset costs exactly one labelled state at the tail.
    assert len(clean) == len(contaminated) - 1
    # Exact structural identity: anchoring state i at t+1 must give the same
    # outcome as anchoring state i+1 at its own t. This holds on any corpus,
    # including a flat fixture where every return is legitimately zero, so it
    # tests the offset itself rather than the fixture's price path.
    for i in range(min(20, len(clean))):
        for horizon in HORIZONS:
            if horizon in clean[i].outcomes and horizon in contaminated[i + 1].outcomes:
                assert (
                    clean[i].outcomes[horizon].forward_return
                    == contaminated[i + 1].outcomes[horizon].forward_return
                )


def test_label_start_offset_rejects_negative_values() -> None:
    with pytest.raises(ValueError, match="label_start_offset"):
        sample_states(
            instrument="XAU/USD",
            timeframe="5m",
            start=datetime(2024, 4, 1, tzinfo=UTC),
            end=datetime(2024, 4, 2, tzinfo=UTC),
            holdout_start=_HOLDOUT,
            label_start_offset=-1,
        )


# --- M92 horizon expansion -------------------------------------------------
# These exercise the `horizons` override. Argument validation happens before
# any database access, so they run without Postgres; `_label` is pure.


def _ramp_candles(n: int, step_cents: int = 100):
    """A ramp of `n` candles whose close rises by `step_cents` each bar.

    Prices use the integer mantissa/scale contract (ADR-0003/0010), starting at
    100.00, so a `step_cents` of 100 is +1.00 per bar and the h-bar move is
    exactly `h` price units.
    """

    class _C:
        def __init__(self, i: int) -> None:
            self.close = Price(mantissa=10_000 + step_cents * i, scale=2)
            self.high = self.close
            self.low = self.close

    return [_C(i) for i in range(n)]


def test_default_horizons_are_unchanged_by_the_override_parameter() -> None:
    assert HORIZONS == (1, 3, 6, 12, 24, 72)
    assert EXTENDED_HORIZONS[: len(HORIZONS)] == HORIZONS
    assert EXTENDED_HORIZONS[len(HORIZONS) :] == (144, 288, 720)


def test_label_uses_the_default_horizon_set_when_not_overridden() -> None:
    out = _label(_ramp_candles(800), 0, None, start_offset=0)
    assert sorted(out) == sorted(HORIZONS)


def test_label_honours_an_explicit_horizon_set() -> None:
    out = _label(_ramp_candles(800), 0, None, start_offset=0, horizons=(144, 288, 720))
    assert sorted(out) == [144, 288, 720]
    # A ramp of +1 per bar starting at 100: the h-bar move is exactly h.
    for h in (144, 288, 720):
        assert out[h].forward_return == Decimal(h) / Decimal(100)


def test_label_drops_horizons_that_run_past_the_available_candles() -> None:
    out = _label(_ramp_candles(300), 0, None, start_offset=0, horizons=(144, 288, 720))
    # 288 needs index 288 (available); 720 does not exist in a 300-bar window.
    assert sorted(out) == [144, 288]


def test_sampler_rejects_an_empty_horizon_set() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        sample_states(
            instrument="XAU/USD",
            timeframe="5m",
            start=datetime(2024, 4, 1, tzinfo=UTC),
            end=datetime(2024, 4, 2, tzinfo=UTC),
            holdout_start=_HOLDOUT,
            horizons=(),
        )


def test_sampler_rejects_a_non_positive_horizon() -> None:
    with pytest.raises(ValueError, match=">= 1"):
        sample_states(
            instrument="XAU/USD",
            timeframe="5m",
            start=datetime(2024, 4, 1, tzinfo=UTC),
            end=datetime(2024, 4, 2, tzinfo=UTC),
            holdout_start=_HOLDOUT,
            horizons=(1, 0, 12),
        )


def test_sampler_rejects_duplicate_horizons() -> None:
    with pytest.raises(ValueError, match="unique"):
        sample_states(
            instrument="XAU/USD",
            timeframe="5m",
            start=datetime(2024, 4, 1, tzinfo=UTC),
            end=datetime(2024, 4, 2, tzinfo=UTC),
            holdout_start=_HOLDOUT,
            horizons=(1, 3, 3),
        )
