"""`edge.observations` tests — recording, validation, retrieval,
listing, and deterministic derivation of `day_of_week`/
`time_of_day_seconds`/`outcome`. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.edge import (
    EdgeObservation,
    get_edge_observation,
    list_edge_observations,
)
from aurum_core.edge.observations import record_edge_observation

_ENTRY_TIME = datetime(2026, 1, 5, 14, 30, 15, tzinfo=UTC)  # a Monday


def _record(**overrides: object) -> EdgeObservation:
    base: dict[str, object] = {
        "source_reference": f"src-{uuid4().hex[:12]}",
        "strategy_id": "fixture-strategy",
        "setup_type": "trend_pullback",
        "direction": "long",
        "session": "london",
        "entry_time": _ENTRY_TIME,
    }
    base.update(overrides)
    return record_edge_observation(**base)  # type: ignore[arg-type]


# --- recording and round-trip ---------------------------------------------


def test_record_and_get_round_trips_every_field() -> None:
    observation = _record(
        r_multiple=Decimal("2.5"),
        market_regime="bull_trend",
        volatility_regime="expansion",
        trend_state="uptrend",
        market_structure_state="bullish_bos",
        liquidity_sweep_status="swept_low",
        orb_status="triggered",
        vwap_relationship="above",
        premium_discount="discount",
        order_block_present=True,
        fvg_present=True,
        smt_present=False,
        equal_highs_lows_present=True,
        planned_reward_risk_ratio=Decimal("2.0"),
        stop_distance=Decimal("5.00"),
        target_distance=Decimal("10.00"),
        atr=Decimal("4.25"),
        expected_probability=Decimal("0.62"),
        base_probability=Decimal("0.50"),
        holding_time_seconds=3600,
        mae=Decimal("-0.30"),
        mfe=Decimal("2.80"),
        slippage=Decimal("0.02"),
        spread=Decimal("0.03"),
        drawdown_contribution=Decimal("0.10"),
        orb_variant="orb_15m",
        orb_breakout_confirmed=True,
        orb_retest_occurred=True,
        orb_false_breakout=False,
        orb_confirmation_method="close_above_range",
        orb_retest_distance=Decimal("0.15"),
        orb_rejection_type="wick_rejection",
        orb_time_after_open_seconds=900,
    )
    fetched = get_edge_observation(observation.observation_id)
    assert fetched == observation


def test_record_with_only_required_fields_leaves_everything_else_none() -> None:
    observation = _record()
    assert observation.market_regime is None
    assert observation.r_multiple is None
    assert observation.orb_variant is None
    assert observation.outcome == "unresolved"


def test_get_edge_observation_raises_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        get_edge_observation("does-not-exist")


# --- derived fields (day_of_week / time_of_day_seconds / outcome) --------


def test_day_of_week_and_time_of_day_are_derived_from_entry_time() -> None:
    observation = _record()
    assert observation.day_of_week == _ENTRY_TIME.isoweekday()
    assert observation.time_of_day_seconds == 14 * 3600 + 30 * 60 + 15


@pytest.mark.parametrize(
    ("r_multiple", "expected_outcome"),
    [
        (Decimal("1.5"), "win"),
        (Decimal("-1.0"), "loss"),
        (Decimal("0"), "breakeven"),
        (None, "unresolved"),
    ],
)
def test_outcome_is_derived_from_r_multiple_sign(
    r_multiple: Decimal | None, expected_outcome: str
) -> None:
    observation = _record(r_multiple=r_multiple)
    assert observation.outcome == expected_outcome


def test_derivation_is_deterministic_across_repeated_calls() -> None:
    """T-REPLAY-style proof: identical `entry_time`/`r_multiple` inputs
    always derive byte-identical `day_of_week`/`time_of_day_seconds`/
    `outcome`, regardless of when or how many times this is called."""
    first = _record(r_multiple=Decimal("1.0"))
    second = _record(r_multiple=Decimal("1.0"))
    assert first.day_of_week == second.day_of_week
    assert first.time_of_day_seconds == second.time_of_day_seconds
    assert first.outcome == second.outcome


# --- validation (adversarial) ----------------------------------------------


def test_rejects_empty_strategy_id() -> None:
    with pytest.raises(ValueError, match="strategy_id"):
        _record(strategy_id="")


def test_rejects_empty_setup_type() -> None:
    with pytest.raises(ValueError, match="setup_type"):
        _record(setup_type="   ")


def test_rejects_empty_source_reference() -> None:
    with pytest.raises(ValueError, match="source_reference"):
        _record(source_reference="")


def test_rejects_empty_session() -> None:
    with pytest.raises(ValueError, match="session"):
        _record(session="")


def test_rejects_invalid_direction() -> None:
    with pytest.raises(ValueError, match="direction"):
        _record(direction="sideways")


def test_rejects_naive_entry_time() -> None:
    with pytest.raises(ValueError, match="entry_time"):
        _record(entry_time=datetime(2026, 1, 5, 14, 30))


@pytest.mark.parametrize(
    "field_name",
    ["expected_probability", "base_probability"],
)
def test_rejects_probability_outside_unit_interval(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        _record(**{field_name: Decimal("1.5")})


def test_rejects_unrecognised_orb_variant() -> None:
    with pytest.raises(ValueError, match="orb_variant"):
        _record(orb_variant="orb_60m")


def test_rejects_unrecognised_orb_rejection_type() -> None:
    with pytest.raises(ValueError, match="orb_rejection_type"):
        _record(orb_rejection_type="engulfing_rejection")


def test_rejects_negative_holding_time() -> None:
    with pytest.raises(ValueError, match="holding_time_seconds"):
        _record(holding_time_seconds=-1)


# --- listing ----------------------------------------------------------------


def test_list_edge_observations_filters_by_strategy_id() -> None:
    unique_strategy = f"strategy-{uuid4().hex[:12]}"
    _record(strategy_id=unique_strategy)
    _record(strategy_id=unique_strategy)
    _record(strategy_id="a-different-strategy")
    results = list_edge_observations(strategy_id=unique_strategy)
    assert len(results) == 2
    assert all(o.strategy_id == unique_strategy for o in results)


def test_list_edge_observations_filters_by_setup_type() -> None:
    unique_setup = f"setup-{uuid4().hex[:12]}"
    _record(setup_type=unique_setup)
    results = list_edge_observations(setup_type=unique_setup)
    assert len(results) == 1
    assert results[0].setup_type == unique_setup


def test_list_edge_observations_preserves_insertion_order() -> None:
    unique_strategy = f"order-test-{uuid4().hex[:12]}"
    first = _record(strategy_id=unique_strategy)
    second = _record(strategy_id=unique_strategy)
    third = _record(strategy_id=unique_strategy)
    results = list_edge_observations(strategy_id=unique_strategy)
    assert [o.observation_id for o in results] == [
        first.observation_id,
        second.observation_id,
        third.observation_id,
    ]
