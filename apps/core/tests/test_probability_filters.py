"""`probability.filters` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.edge import EdgeObservation
from aurum_core.probability.filters import (
    group_by_confidence_bucket,
    group_by_orb_variant,
    group_by_regime,
    group_by_risk_profile,
    group_by_session,
    group_by_setup_type,
    group_by_strategy,
    group_by_time_window,
    group_by_weekday,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(
    *,
    index: int,
    strategy_id: str = "s",
    setup_type: str = "t",
    session: str = "london",
    day_of_week: int = 1,
    market_regime: str | None = None,
    orb_variant: str | None = None,
    expected_probability: Decimal | None = None,
    time_of_day_seconds: int = 0,
) -> EdgeObservation:
    return EdgeObservation(
        observation_id=f"obs-{index}",
        source_reference=f"src-{index}",
        recorded_at=_T0 + timedelta(minutes=index),
        strategy_id=strategy_id,
        setup_type=setup_type,
        direction="long",
        session=session,
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=day_of_week,
        time_of_day_seconds=time_of_day_seconds,
        outcome="win",
        r_multiple=Decimal("1"),
        market_regime=market_regime,
        orb_variant=orb_variant,  # type: ignore[arg-type]
        expected_probability=expected_probability,
    )


# --- strategy / setup / session / weekday (always-present fields) -------------


def test_group_by_strategy() -> None:
    groups = group_by_strategy(
        [_obs(index=0, strategy_id="a"), _obs(index=1, strategy_id="b")]
    )
    assert set(groups) == {"a", "b"}


def test_group_by_setup_type() -> None:
    groups = group_by_setup_type(
        [_obs(index=0, setup_type="trend"), _obs(index=1, setup_type="reversal")]
    )
    assert set(groups) == {"trend", "reversal"}


def test_group_by_session() -> None:
    groups = group_by_session(
        [_obs(index=0, session="london"), _obs(index=1, session="new_york")]
    )
    assert set(groups) == {"london", "new_york"}


def test_group_by_weekday() -> None:
    groups = group_by_weekday(
        [_obs(index=0, day_of_week=1), _obs(index=1, day_of_week=5)]
    )
    assert set(groups) == {"1", "5"}


# --- regime / orb (unknown / not_orb fallbacks) --------------------------------


def test_group_by_regime_falls_back_to_unknown() -> None:
    groups = group_by_regime(
        [_obs(index=0, market_regime="bull_trend"), _obs(index=1, market_regime=None)]
    )
    assert set(groups) == {"bull_trend", "unknown"}


def test_group_by_orb_variant_falls_back_to_not_orb() -> None:
    groups = group_by_orb_variant(
        [_obs(index=0, orb_variant="orb_15m"), _obs(index=1, orb_variant=None)]
    )
    assert set(groups) == {"orb_15m", "not_orb"}


# --- confidence bucket ----------------------------------------------------------


def test_group_by_confidence_bucket_falls_back_to_unknown() -> None:
    groups = group_by_confidence_bucket(
        [
            _obs(index=0, expected_probability=Decimal("0.65")),
            _obs(index=1, expected_probability=None),
        ]
    )
    assert set(groups) == {"0.6", "unknown"}


def test_group_by_confidence_bucket_boundary_p_equals_one() -> None:
    groups = group_by_confidence_bucket(
        [_obs(index=0, expected_probability=Decimal("1"))], bucket_count=10
    )
    assert set(groups) == {"0.9"}


def test_group_by_confidence_bucket_rejects_non_positive_bucket_count() -> None:
    with pytest.raises(ValueError, match="bucket_count"):
        group_by_confidence_bucket([], bucket_count=0)


# --- time window (new dimension) -------------------------------------------------


def test_group_by_time_window_default_hourly_buckets() -> None:
    groups = group_by_time_window(
        [
            _obs(index=0, time_of_day_seconds=0),  # 00:00
            _obs(index=1, time_of_day_seconds=3600),  # 01:00
            _obs(index=2, time_of_day_seconds=3599),  # still hour 00
        ]
    )
    assert set(groups) == {"00", "01"}
    assert len(groups["00"]) == 2


def test_group_by_time_window_last_second_of_day_falls_in_last_bucket() -> None:
    groups = group_by_time_window([_obs(index=0, time_of_day_seconds=86399)])
    assert set(groups) == {"23"}


def test_group_by_time_window_custom_window_count_uses_plain_index_label() -> None:
    groups = group_by_time_window(
        [_obs(index=0, time_of_day_seconds=0)], window_count=4
    )
    assert set(groups) == {"0"}


def test_group_by_time_window_never_produces_unknown() -> None:
    """`time_of_day_seconds` is always present — real, always-derivable
    data, never a fallback label."""
    groups = group_by_time_window([_obs(index=0, time_of_day_seconds=43200)])
    assert "unknown" not in groups


def test_group_by_time_window_rejects_non_positive_window_count() -> None:
    with pytest.raises(ValueError, match="window_count"):
        group_by_time_window([], window_count=0)


def test_group_by_time_window_uses_integer_arithmetic_only() -> None:
    """A regression guard for the float-leak this function must never
    reintroduce (ADR-0003/ADR-0010's no-float discipline) -- every
    observation across a full day, bucketed at an odd window count that
    does not evenly divide 86400, must still resolve to a valid,
    in-range bucket index with no exception."""
    observations = [
        _obs(index=i, time_of_day_seconds=i * 1200) for i in range(72)
    ]  # every 20 minutes across the day
    groups = group_by_time_window(observations, window_count=7)
    assert set(groups).issubset({str(i) for i in range(7)})


# --- risk profile (no real data source -- resolver-based) -----------------------


def test_group_by_risk_profile_without_resolver_groups_everything_as_unknown() -> None:
    groups = group_by_risk_profile([_obs(index=0), _obs(index=1)])
    assert set(groups) == {"unknown"}
    assert len(groups["unknown"]) == 2


def test_group_by_risk_profile_with_resolver_uses_resolved_labels() -> None:
    def resolver(o: EdgeObservation) -> str | None:
        return "conservative" if o.strategy_id == "a" else "aggressive"

    groups = group_by_risk_profile(
        [_obs(index=0, strategy_id="a"), _obs(index=1, strategy_id="b")],
        risk_profile_of=resolver,
    )
    assert set(groups) == {"conservative", "aggressive"}


def test_group_by_risk_profile_resolver_returning_none_falls_back_to_unknown() -> None:
    groups = group_by_risk_profile([_obs(index=0)], risk_profile_of=lambda _o: None)
    assert set(groups) == {"unknown"}
